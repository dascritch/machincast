"""L'intranet servi par le nginx du poste, à la place de celui de MachinCast
(https://github.com/dascritch/machincast/issues/1183) : pour un poste qui sert déjà d'autres sites.

install.sh --service laisse dans /etc/nginx/conf.d un seul fichier, qui inclut le site de l'intranet s'il existe. Ce
module, dans l'unité machincast-nginx.service, écrit ce site dans son répertoire d'exécution, fait relire sa
configuration au nginx du poste, ce que lui permet la règle polkit, et s'assure qu'il répond ; il reste en marche tant
que l'intranet est servi, puis retire le site. Rien ne s'écrit dans /etc : choisir l'un ou l'autre nginx est un simple
redémarrage de l'unité.

Le nginx du poste n'est ni démarré, ni arrêté, ni redémarré. Un site qu'il refuse, ou un port déjà pris, est retiré
aussitôt : ses autres sites continuent.
"""

import logging
import signal
import ssl
import subprocess
import time
from pathlib import Path

from machincast import service
from machincast.configuration import Intranet
from machincast.i18n import _

log = logging.getLogger(__name__)

SITE = "site.conf"
INCLUDED = "site*.conf"
"""Avec une étoile : nginx accepte alors qu'il n'y ait aucun fichier."""
REFUSED_CODE = 3
"""Le nginx du poste ne sert pas l'intranet : systemd ne relance pas l'unité, qui le ferait relire sans cesse."""
STOPPING = (signal.SIGTERM, signal.SIGINT)
DELAY = 10
ATTEMPTS = 8
STEP = 0.4
"""Les essais, et les secondes avant chacun, puis au plus pour chacun, laissés au nginx du poste pour répondre après avoir
relu sa configuration : moins que l'interface n'attend l'unité (control.STARTUP_WINDOW), même devant un programme muet."""


RELOAD = ("reload", service.SYSTEM_NGINX_UNIT)
LATER = ("--no-block", *RELOAD)
"""Sans l'attendre : systemd ne fait relire nginx, dont cette unité dépend, qu'une fois son arrêt fini."""


def _systemctl(*request: str) -> str:
	"""Ce que dit systemctl s'il refuse, sinon vide. fail : arrêté ou redémarré au même instant, le nginx du poste garde
	cet ordre, que relire annulerait."""
	try:
		done = subprocess.run(
			["systemctl", "--job-mode=fail", *request],
			capture_output=True,
			text=True,
			timeout=DELAY,
			check=False,
		)
	except (OSError, subprocess.TimeoutExpired) as error:
		return str(error)
	if done.returncode == 0:
		return ""
	return (done.stderr.strip()) or (f"systemctl: {done.returncode}")


def _given(settings: Intranet) -> str:
	"""Le certificat que donne le port, en PEM ; vide si rien n'y répond en TLS. 0.0.0.0 et :: joignent le poste même."""
	try:
		return ssl.get_server_certificate((settings.address, settings.port), timeout=STEP)
	except OSError:
		return ""


def _serves(settings: Intranet, certificate: Path) -> bool:
	"""Le port donne le certificat de l'intranet : un autre programme peut l'avoir pris, ce que nginx ne dit qu'à son
	journal. Un certificat donné peut être suivi de ceux de son autorité, et avoir d'autres fins de ligne."""
	expected = "".join(certificate.read_text(encoding="utf-8").split())
	for _attempt in range(ATTEMPTS):
		time.sleep(STEP)
		given = "".join(_given(settings).split())
		if (given != "") and (given in expected):
			return True
	return False


def _refusal(settings: Intranet, certificate: Path) -> str:
	"""Pourquoi le nginx du poste ne sert pas l'intranet ; vide s'il le sert."""
	refused = _systemctl(*RELOAD)
	if (refused == "") and (not _serves(settings, certificate)):
		return _("port {port} does not give the certificate of the intranet; journalctl -u nginx may say why").format(
			port=settings.port
		)
	return refused


def serve(directory: Path, settings: Intranet, certificate: Path, server: str) -> int:
	"""Propose le site au nginx du poste, reste jusqu'à SIGTERM ou SIGINT, puis le retire. Le code de sortie."""
	signal.pthread_sigmask(signal.SIG_BLOCK, STOPPING)
	site = directory / SITE
	site.write_text(server, encoding="utf-8")
	refused = _refusal(settings, certificate)
	code = 0
	if refused == "":
		log.info(_("intranet served by the nginx of the computer"))
		signal.sigwait(STOPPING)
	else:
		log.error(_("the nginx of the computer does not serve the intranet: {reason}").format(reason=refused))
		code = REFUSED_CODE
	site.unlink()  # fichier de MachinCast : le site qu'il vient de proposer
	_systemctl(*LATER)
	return code

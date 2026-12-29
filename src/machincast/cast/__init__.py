"""Machin cast (https://github.com/dascritch/machincast/issues/1120) : il suit l'antenne sans en faire partie, et la
raconte aux plugins qui l'envoient ailleurs.

Il ne sait de l'antenne que ce que Machin player publie sur sa socket d'état (link), en tire ce qui commence et ce qui
finit (antenna), et le dit aux points d'extension « cast.… » (machincast.plugins.points). Machin player ne sait pas
qu'il existe : une panne d'un envoi ne peut pas l'atteindre. L'interface lui donne des ordres, qu'un plugin suit (orders).
"""

import logging
import socket
import threading
from dataclasses import replace
from pathlib import Path

from machincast.blank_cards import BlankCards
from machincast.cast import link, orders
from machincast.cast.antenna import Antenna
from machincast.cast.silence import Silence
from machincast.clock import SystemClock
from machincast.configuration import DUMMY, Backup, Configuration, Crossfades, Interface, Intranet, Silences, load
from machincast.i18n import _
from machincast.plugins import Live
from machincast.plugins.points import Points

log = logging.getLogger(__name__)

FAILURE_CODE = 1
CLOSING = 2.0
"""Secondes laissées à la surveillance de l'antenne pour fermer son écoute."""


def concerning(path: Path) -> Configuration:
	"""Les réglages du fichier, sans ceux que ni Machin cast ni ses plugins ne lisent : les entrées audio, la pré-écoute,
	l'interface, ses fiches vierges, l'intranet, les sauvegardes, et ce que Machin indexer mesure."""
	found = load(path)
	audio = replace(found.audio, preview=DUMMY, inputs=())
	return replace(
		found,
		audio=audio,
		crossfades=Crossfades(),
		silences=Silences(),
		interface=Interface(),
		intranet=Intranet(),
		backup=Backup(),
		blank_cards=BlankCards(),
	)


def follow(
	configuration: Configuration,
	points: Points,
	live: Live,
	stopping: threading.Event,
	outdated: threading.Event,
	silence: Silence,
) -> int:
	"""Suit l'antenne jusqu'à stopping ; le code de sortie. live garde le dernier état, que lisent les plugins ; None sans
	Machin player. Au retour de Machin player, qui relit alors sa configuration, un réglage changé qui le concerne arrête
	aussi Machin cast, et outdated demande de le relancer (https://github.com/dascritch/machincast/issues/1122) ; un
	autre laisse les streams ouverts (https://github.com/dascritch/machincast/issues/1254).
	silence écoute l'antenne dans son propre fil (https://github.com/dascritch/machincast/issues/1133)."""
	path = configuration.player.state_socket
	clock = SystemClock()
	antenna = Antenna(points.notify)
	settings = concerning(configuration.path)
	watch = threading.Thread(target=silence.run, args=(stopping,), name="blanc", daemon=True)
	with socket.socket(socket.AF_UNIX) as place:
		try:
			place.bind(link.address(path))
		except OSError:
			log.error(_("another Machin cast already follows this antenna"))
			return FAILURE_CODE
		with orders.desk(path, points):
			log.info(_("following the antenna on {path}, stop with Ctrl-C or SIGTERM").format(path=path))
			watch.start()
			points.notify("cast.start", {"instant": clock.now()})
			for state in link.states(path, stopping):
				live.set(state)
				silence.follow(state)
				back = (state is not None) and (antenna.left is not None)
				if (back) and (concerning(configuration.path) != settings):
					log.info(_("the configuration has changed: Machin cast starts again"))
					outdated.set()
					break
				antenna.follow(state, clock.now())
			antenna.stop(clock.now())
			points.notify("cast.stop", {"instant": clock.now()})
			stopping.set()
			watch.join(CLOSING)
	return 0

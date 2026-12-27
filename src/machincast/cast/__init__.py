"""Machin cast (https://github.com/dascritch/machincast/issues/1120) : il suit l'antenne sans en faire partie, et la
raconte aux plugins qui l'envoient ailleurs.

Il ne sait de l'antenne que ce que Machin player publie sur sa socket d'état (link), en tire ce qui commence et ce qui
finit (antenna), et le dit aux points d'extension « cast.… » (machincast.plugins.points). Machin player ne sait pas
qu'il existe : une panne d'un envoi ne peut pas l'atteindre. L'interface lui donne des ordres, qu'un plugin suit (orders).
"""

import logging
import threading

from machincast.cast import link, orders
from machincast.cast.antenna import Antenna
from machincast.cast.silence import Silence
from machincast.clock import SystemClock
from machincast.configuration import Configuration
from machincast.i18n import _
from machincast.plugins import Live
from machincast.plugins.points import Points

log = logging.getLogger(__name__)

FAILURE_CODE = 1
CLOSING = 2.0
"""Secondes laissées à la surveillance de l'antenne pour fermer son écoute."""


def follow(
	configuration: Configuration,
	points: Points,
	live: Live,
	stopping: threading.Event,
	outdated: threading.Event,
	silence: Silence,
) -> int:
	"""Suit l'antenne jusqu'à stopping ; le code de sortie. live garde le dernier état, que lisent les plugins ; None sans
	Machin player. Au retour de Machin player, qui relit alors sa configuration, un fichier de configuration changé
	arrête aussi Machin cast, et outdated demande de le relancer (https://github.com/dascritch/machincast/issues/1122).
	silence écoute l'antenne dans son propre fil (https://github.com/dascritch/machincast/issues/1133)."""
	path = configuration.player.state_socket
	place = link.claim(path)
	if place is None:
		log.error(_("another Machin cast already follows this antenna"))
		return FAILURE_CODE
	clock = SystemClock()
	antenna = Antenna(points.notify)
	settings = configuration.path.read_bytes()
	absent = False
	watch = threading.Thread(target=silence.run, args=(stopping,), name="blanc", daemon=True)
	with place, orders.desk(path, points):
		log.info(_("following the antenna on {path}, stop with Ctrl-C or SIGTERM").format(path=path))
		watch.start()
		for state in link.states(path, stopping):
			live.set(state)
			silence.follow(state)
			if state is None:
				antenna.leave(clock.now())
			else:
				if (absent) and (configuration.path.read_bytes() != settings):
					log.info(_("the configuration has changed: Machin cast starts again"))
					outdated.set()
					break
				antenna.follow(state, clock.now())
			absent = state is None
		antenna.stop(clock.now())
		stopping.set()
		watch.join(CLOSING)
	return 0

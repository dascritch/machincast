"""Machin cast (https://github.com/dascritch/machincast/issues/1120) : il suit l'antenne sans en faire partie, et la
raconte aux plugins qui l'envoient ailleurs.

Il ne sait de l'antenne que ce que Machin player publie sur sa socket d'état (link), en tire ce qui commence et ce qui
finit (antenna), et le dit aux points d'extension « cast.… » (machincast.plugins.points). Machin player ne sait pas
qu'il existe : une panne d'un envoi ne peut pas l'atteindre.
"""

import logging
import threading

from machincast.cast import link
from machincast.cast.antenna import Antenna
from machincast.clock import SystemClock
from machincast.configuration import Configuration
from machincast.i18n import _
from machincast.plugins import Live
from machincast.plugins.points import Points

log = logging.getLogger(__name__)

FAILURE_CODE = 1


def follow(configuration: Configuration, points: Points, live: Live, stopping: threading.Event) -> int:
	"""Suit l'antenne jusqu'à stopping ; le code de sortie. live garde le dernier état, que lisent les plugins ; None sans
	Machin player."""
	path = configuration.player.state_socket
	place = link.claim(path)
	if place is None:
		log.error(_("another Machin cast already follows this antenna"))
		return FAILURE_CODE
	clock = SystemClock()
	antenna = Antenna(points.notify)
	with place:
		log.info(_("following the antenna on {path}, stop with Ctrl-C or SIGTERM").format(path=path))
		for state in link.states(path, stopping):
			live.set(state)
			if state is None:
				antenna.leave(clock.now())
			else:
				antenna.follow(state, clock.now())
		antenna.stop(clock.now())
	return 0

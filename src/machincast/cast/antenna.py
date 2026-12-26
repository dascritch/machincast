"""Ce qui commence et ce qui finit à l'antenne, d'après les états que publie Machin player
(https://github.com/dascritch/machincast/issues/1120).

Machin player publie son état au moins chaque seconde, le plus souvent sans que rien n'ait changé : les plugins ne
reçoivent que les changements, avec les messages du contrat (machincast/shared/protocol/player.proto).
"""

from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

from machincast.shared.protocol import player_pb2 as contract

AIR_START = "cast.air_start"
AIR_BACK = "cast.air_back"
AIR_STOP = "cast.air_stop"
EVENT_START = "cast.event_start"
GRID_REREAD = "cast.grid_reread"
SOUND_START = "cast.sound_start"
GRACE = timedelta(seconds=30)
"""L'absence de Machin player qui fait une fin d'antenne : plus courte, c'est une relance, et rien ne se coupe."""


class Antenna:
	"""L'antenne, telle que la voit Machin cast ; tell dit un point et ses données aux plugins."""

	def __init__(self, tell: Callable[[str, Mapping[str, Any]], None]) -> None:
		self.tell = tell
		self.on_air = False
		self.left: datetime | None = None
		"""Depuis quand Machin player est absent ; None s'il est là."""
		self._told: dict[str, object] = {}
		"""Ce qui a été dit en dernier, par point."""
		self._reread = 0
		"""Quand Machin player a relu la grille, au dernier état reçu ; 0 s'il ne l'a pas relue depuis son démarrage."""

	def follow(self, state: contract.State, instant: datetime) -> None:
		"""Un état reçu à cet instant : ce qui a changé depuis le précédent se dit aux plugins."""
		if state.status == contract.STATUS_STOPPED:
			self.leave(instant)
			return
		reread = state.grid_reread_at.ToNanoseconds()
		if (self.on_air) and (self.left is not None):
			self.tell(AIR_BACK, {"instant": instant})
		self.left = None
		if not self.on_air:
			self.on_air = True
			self._reread = reread
			self.tell(AIR_START, {"instant": instant})
		if reread not in {0, self._reread}:
			self.tell(GRID_REREAD, {"instant": instant})
		self._reread = reread
		if not state.HasField("current"):
			return
		playing = state.current
		sound = playing.sound
		event = (sound.event.id, sound.event.wall_start, sound.lender.id)
		self._change(EVENT_START, event, {"instant": instant, "event": sound.event, "lender": sound.lender})
		# Un sonore rejoué aussitôt est un autre passage : son début le distingue.
		self._change(SOUND_START, (sound.id, playing.start.ToNanoseconds()), {"instant": instant, "playing": playing})

	def _change(self, point: str, new: object, data: Mapping[str, Any]) -> None:
		if self._told.get(point) != new:
			self._told[point] = new
			self.tell(point, data)

	def leave(self, instant: datetime) -> None:
		"""Machin player est arrêté, ou injoignable, à cet instant : après GRACE, l'antenne est finie."""
		if self.left is None:
			self.left = instant
		if instant - self.left >= GRACE:
			self.stop(instant)

	def stop(self, instant: datetime) -> None:
		"""L'antenne est finie, ou Machin cast s'arrête."""
		if self.on_air:
			self.on_air = False
			self._told = {}
			self.tell(AIR_STOP, {"instant": instant})

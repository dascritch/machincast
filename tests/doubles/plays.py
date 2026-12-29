"""Doublure en mémoire du port de l'onglet Airplay (machincast.interface.plays_repository), pour sa suite de contrat et les
scénarios de l'onglet (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Iterable
from datetime import datetime

from machincast.interface.plays_repository import DisplayedPlay
from machincast.player.outputs import Line
from tests.doubles.kinds import InMemoryKinds


class InMemoryPlays(InMemoryKinds):
	def __init__(self) -> None:
		super().__init__()
		self.displayed: list[DisplayedPlay] = []
		self.exported: list[Line] = []

	def displayed_plays(self, since: datetime, until: datetime | None) -> list[DisplayedPlay]:
		return self._between(self.displayed, since, until)

	def exported_plays(self, since: datetime, until: datetime | None) -> list[Line]:
		return self._between(self.exported, since, until)

	def _between[P: (DisplayedPlay, Line)](
		self, plays: Iterable[P], since: datetime, until: datetime | None
	) -> list[P]:
		self.reach()
		kept = [play for play in plays if (play.start >= since) and ((until is None) or (play.start <= until))]
		return sorted(kept, key=lambda play: play.start, reverse=True)

"""Doublure en mémoire du port du calendrier (machincast.interface.calendar_repository), pour sa suite de contrat et les
scénarios de l'écran (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from datetime import datetime

from machincast.interface.calendar_repository import Play, StoredPeriod, StoredWeek
from machincast.plugins.repository import Unreachable
from machincast.shared.public_text import fixed_name
from tests.doubles.grid import InMemoryGrid


class InMemoryCalendar:
	def __init__(self, grid: InMemoryGrid) -> None:
		self.grid = grid
		self.public_names: dict[int, str | None] = {}
		self.plays: list[Play] = []
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def period(self, since: datetime, until: datetime) -> StoredPeriod:
		self._reach()
		plays = [play for play in self.plays if since <= play.start < until]
		return StoredPeriod(
			self.grid.grid_with_deleted(), self._fixed_names(), sorted(plays, key=lambda play: play.start)
		)

	def typical_week(self) -> StoredWeek:
		self._reach()
		return StoredWeek(self.grid.own_events(), self.grid.slots(), self._fixed_names())

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

	def _fixed_names(self) -> dict[int, str | None]:
		"""Un format ne nomme pas une émission (https://github.com/dascritch/machincast/issues/170)."""
		return {event: fixed_name(name) for event, name in self.public_names.items()}

"""Doublure en mémoire du port de l'onglet Antenne (machincast.interface.on_air_repository), pour sa suite de contrat et les
scénarios de l'onglet (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from datetime import datetime

from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.plays_repository import DisplayedPlay
from machincast.plugins.repository import Unreachable


class InMemoryOnAir:
	def __init__(self) -> None:
		self.plays: list[DisplayedPlay] = []
		self.launched: datetime | None = None
		"""Le dernier lancement de Machin player."""
		self.plans: dict[tuple[int, int | None], StoredPlan] = {}
		"""Par sonore, et par banque qui le fournit."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def latest_plays(self, count: int) -> list[DisplayedPlay]:
		self._reach()
		kept = [play for play in self.plays if (self.launched is None) or (play.start >= self.launched)]
		return sorted(kept, key=lambda play: play.start, reverse=True)[:count]

	def stored_plan(self, sound: int, bank: int | None) -> StoredPlan | None:
		self._reach()
		return self.plans.get((sound, bank))

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

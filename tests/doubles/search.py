"""Doublure en mémoire du port de la recherche (machincast.interface.search_repository), pour les tests de contrat et ceux
du tableau des résultats (https://github.com/dascritch/machincast/issues/1005).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import threading
from collections.abc import Callable
from typing import Any

from machincast.interface.queries.folding import without_accents
from machincast.interface.search_repository import After, Column, Criteria, Found, FoundPage, Words
from machincast.shared.result import Err, Ok, Result

RANKS = {"event": 1, "sequence": 2, "bank": 3, "sound": 4}
IN_ANOMALY = ("corrupt", "unsupported")
MISSING_LAST = (Column.PUBLIC_NAME, Column.STATE)
"""Les colonnes dont une cellule vide reste à la fin, quel que soit le sens du tri."""
STOPPED = "recherche arrêtée"
WAITING = 5.0
"""Secondes au bout desquelles une recherche retenue abandonne, si le test ne la rend ni ne l'arrête."""


def _duration(found: Found) -> tuple[int, float]:
	if found.sound_type == "stream":
		return 2, 0.0
	if found.duration is None:
		return 1, 0.0
	return 0, found.duration.total_seconds()


def _natural(category: str | None) -> Callable[[Found], tuple[Any, ...]]:
	"""L'ordre d'avant tout clic : par genre puis par nom, ou par artiste puis par titre."""
	if category is None:
		return lambda found: (RANKS[found.category], found.name.lower(), found.identifier)
	return lambda found: (found.artist == "", found.artist, found.title == "", found.title, found.identifier)


class InMemorySearch:
	"""Adaptateur en mémoire pour SearchRepository. held, une recherche attend free ou son arrêt, comme une base occupée."""

	def __init__(self, words: Words) -> None:
		self.words = words
		self.elements: list[Found] = []
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""
		self.free = threading.Event()
		self.free.set()
		self.obedient = True
		"""Une recherche arrêtée s'arrête aussitôt ; sinon elle attend free, comme une base trop occupée pour l'entendre."""
		self.asked: list[Criteria] = []
		self.ongoing, self.most = 0, 0
		"""Les recherches en cours, et le plus qu'il y en a eu en même temps."""

	def remove(self, category: str, identifier: int) -> None:
		self.elements = [
			found for found in self.elements if (found.category, found.identifier) != (category, identifier)
		]

	def page(
		self, criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		self.asked.append(criteria)
		self.ongoing += 1
		self.most = max(self.most, self.ongoing)
		try:
			if not self._free(stop):
				return Err(STOPPED)
		finally:
			self.ongoing -= 1
		if self.error != "":
			return Err(self.error)
		return Ok(self._page(criteria, limit, after))

	def _free(self, stop: threading.Event) -> bool:
		"""Attend que la recherche soit rendue ; faux si elle est arrêtée avant."""
		for _look in range(int(WAITING * 1000)):
			if (stop.is_set()) and (self.obedient):
				return False
			if self.free.wait(0.001):
				return not stop.is_set()
		return False

	def _page(self, criteria: Criteria, limit: int | None, after: After | None) -> FoundPage:
		sought = [found for found in self.elements if criteria.category in (None, found.category)]
		found_list = self._sorted(criteria, [found for found in sought if self._matches(criteria, found)])
		start = 0
		if after is not None:
			start = after.read
			keys = [(found.category, found.identifier) for found in found_list]
			if (after.category, after.identifier) in keys:
				start = keys.index((after.category, after.identifier)) + 1
		results = found_list[start:][:limit]
		overall = 0
		if criteria.category is not None:
			overall = len(sought)
		if results == []:
			return FoundPage([], overall=overall)
		anomalies = sum(found.state in IN_ANOMALY for found in found_list)
		return FoundPage(results, len(found_list), anomalies, overall)

	def _matches(self, criteria: Criteria, found: Found) -> bool:
		texts = [found.name, found.public_name]
		if found.category == "sound":
			# Le texte se cherche dans l'artiste ou dans le titre, jamais à cheval sur les deux.
			texts = [found.artist, found.title]
		if criteria.category == "sound":
			texts += [found.address, *self.words.types[found.sound_type]]
			texts += self.words.states[(found.state, found.audit_requested)]
			if found.duration is not None:
				minutes, seconds = divmod(int(found.duration.total_seconds()), 60)
				texts.append(f"{minutes}:{seconds:02d}")
		sought = without_accents(criteria.text)
		return any(sought in without_accents(text) for text in texts)

	def _sorted(self, criteria: Criteria, found_list: list[Found]) -> list[Found]:
		ordered = sorted(found_list, key=_natural(criteria.category))
		if criteria.sort is None:
			return ordered
		key = self._keys()[criteria.sort]
		missing = [found for found in ordered if (criteria.sort in MISSING_LAST) and (key(found) == "")]
		present = [found for found in ordered if found not in missing]
		# Un tri de Python garde l'ordre des éléments égaux, même à l'envers.
		return [*sorted(present, key=key, reverse=criteria.descending), *missing]

	def _keys(self) -> dict[Column, Callable[[Found], Any]]:
		return {
			Column.CATEGORY: lambda found: RANKS[found.category],
			Column.NAME: lambda found: found.name.lower(),
			Column.PUBLIC_NAME: lambda found: found.public_name.lower(),
			Column.ANOMALY: lambda found: found.state in IN_ANOMALY,
			Column.ARTIST: lambda found: found.artist.lower(),
			Column.TITLE: lambda found: found.title.lower(),
			Column.TYPE: lambda found: self.words.types[found.sound_type][0].lower(),
			Column.STATE: lambda found: self.words.states.get((found.state, found.audit_requested), ("",))[0].lower(),
			Column.DURATION: _duration,
			Column.ADDRESS: lambda found: found.address.lower(),
		}

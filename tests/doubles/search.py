"""Doublure en mémoire du port de la recherche (machincast.interface.search_repository), pour les tests de contrat et ceux
du tableau des résultats (https://github.com/dascritch/machincast/issues/1005,
https://github.com/dascritch/machincast/issues/1009).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import threading
from collections.abc import Callable, Sequence
from dataclasses import replace
from datetime import UTC, date
from operator import gt, lt
from typing import Any

from machincast.interface.filters import Filter, Operator, Sieve
from machincast.interface.folding import without_accents
from machincast.interface.search_repository import (
	After,
	Column,
	Criteria,
	Found,
	FoundBank,
	FoundEvent,
	FoundFeed,
	FoundPage,
	FoundSound,
	Words,
)
from machincast.shared.result import Err, Ok, Result

RANKS = {"event": 1, "sequence": 2, "bank": 3, "sound": 4}
"""Les genres où cherche l'onglet Recherche, dans l'ordre de ses résultats."""
IMPORTANCE = ("breaking", "special", "show", "background_programming", "fallback")
"""Les priorités, de la plus importante à la moins importante."""
ONCE = 5
"""Un début ou une fin plus long que « 20:00 » a une date : l'événement ne revient pas."""
KEEPING_EMPTY = (Column.ARTIST, Column.TITLE, Column.ADDRESS)
"""Les colonnes où une cellule vide se trie comme un texte ; ailleurs, elle reste à la fin dans les deux sens."""
STOPPED = "recherche arrêtée"
WAITING = 5.0
"""Secondes au bout desquelles une recherche retenue abandonne, si le test ne la rend ni ne l'arrête."""


def _duration(found: Any) -> tuple[int, float]:
	if found.sound_type == "stream":
		return 2, 0.0
	if found.duration is None:
		return 1, 0.0
	return 0, found.duration.total_seconds()


def _natural(category: str | None) -> Callable[[Any], tuple[Any, ...]]:
	"""L'ordre d'avant tout clic, selon le genre cherché."""
	if category is None:
		return lambda found: (RANKS[found.category], found.name.lower(), found.identifier)
	if category == "sound":
		return lambda found: (found.artist == "", found.artist, found.title == "", found.title, found.identifier)
	if category == "event":
		return lambda found: (IMPORTANCE.index(found.priority), found.name, found.identifier)
	return lambda found: (found.name, found.identifier)


class InMemorySearch:
	"""Adaptateur en mémoire pour SearchRepository. held, une recherche attend free ou son arrêt, comme une base occupée.
	days : les jours tels que les montre une récurrence, dans l'ordre de la semaine ; now : ce que montre la prochaine
	diffusion d'un événement à l'antenne."""

	def __init__(self, words: Words, days: Sequence[str] = (), now: str = "") -> None:
		self.words = words
		self.days = list(days)
		self.now = now
		self.elements: list[Found] = []
		self.tags: dict[int, set[int]] = {}
		"""Les étiquettes de chaque sonore, par identifiant."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""
		self.free = threading.Event()
		self.free.set()
		self.obedient = True
		"""Une recherche arrêtée s'arrête aussitôt ; sinon elle attend free, comme une base trop occupée pour l'entendre."""
		self.asked: list[Criteria] = []
		self.ongoing, self.most = 0, 0
		"""Les recherches en cours, et le plus qu'il y en a eu en même temps."""

	def tag(self, sound: int, tag: int) -> None:
		self.tags.setdefault(sound, set()).add(tag)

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
		sought = [found for found in self.elements if self._offered(criteria, found)]
		matching = [found for found in sought if (self._matches(criteria, found)) and (self._answers(criteria, found))]
		found_list = self._sorted(criteria, matching)
		start = 0
		if after is not None:
			start = after.read
			keys = [(found.category, found.identifier) for found in found_list]
			if (after.category, after.identifier) in keys:
				start = keys.index((after.category, after.identifier)) + 1
		results = [self._shown(criteria, found) for found in found_list[start:][:limit]]
		overall = 0
		if criteria.category is not None:
			overall = len(sought)
		if results == []:
			return FoundPage([], overall=overall)
		return FoundPage(results, len(found_list), sum(found.problem != "" for found in found_list), overall)

	def _offered(self, criteria: Criteria, found: Found) -> bool:
		"""Cet élément est parmi ceux où chercher ; l'onglet Recherche ne cherche pas les feeds."""
		if criteria.category is None:
			return found.category in RANKS
		return (found.category == criteria.category) and (
			(criteria.among is None) or (found.identifier in criteria.among)
		)

	def _answers(self, criteria: Criteria, found: Found) -> bool:
		return all(self._answer(filter_, found) == filter_.keeps for filter_ in criteria.filters)

	def _answer(self, filter_: Filter, found: Found) -> bool:
		"""Ce qui n'est que d'un sonore n'a pas d'objet pour un autre élément."""
		if filter_.column not in OF_SOUNDS:
			value = getattr(found, FIELDS.get(filter_.column, filter_.column))
			return Sieve((replace(filter_, keeps=True),)).keeps({filter_.column: value})
		if found.category != "sound":
			return False
		if filter_.column == "tag":
			carried = {str(tag) for tag in self.tags.get(found.identifier, set())}
			return filter_.value in ((carried) or ({""}))
		return self._compared(filter_, found)

	def _compared(self, filter_: Filter, found: Found) -> bool:
		"""Ses textes, son nombre de diffusions, ou le jour de sa création, en UTC."""
		if filter_.column == "plays":
			return COMPARED[filter_.operator]((found.plays) or (0), int(filter_.value))
		if filter_.column == "created":
			days = [moment.astimezone(UTC).date() for moment in [found.created_at] if moment is not None]
			return any(COMPARED[filter_.operator](day, date.fromisoformat(filter_.value)) for day in days)
		return bool(getattr(found, filter_.column) == filter_.value)

	def _shown(self, criteria: Criteria, found: Found) -> Found:
		"""L'onglet Recherche ne reçoit d'un élément que ses noms et son état."""
		if criteria.category is not None:
			return found
		problem = ""
		if found.category == "sound":
			problem = found.problem
		return Found(
			found.category,
			found.identifier,
			found.name,
			found.public_name,
			problem,
			found.state,
			found.audit_requested,
			created_at=found.created_at,
			banks=found.banks,
			plays=found.plays,
			artist=found.artist,
			title=found.title,
		)

	def _matches(self, criteria: Criteria, found: Found) -> bool:
		texts = [found.name, found.public_name]
		if isinstance(found, FoundSound):
			# Le texte se cherche dans l'artiste ou dans le titre, jamais à cheval sur les deux.
			texts = [found.artist, found.title]
		if criteria.category is not None:
			texts += [*self._others(found), *found.columns]
		sought = without_accents(criteria.text)
		return any(sought in without_accents(text) for text in texts)

	def _others(self, found: Found) -> list[str]:
		"""Les autres textes que montre la ligne d'un élément, dans la liste de son genre."""
		texts = [*self.words.get(f"problem {found.problem}", ())]
		match found:
			case FoundSound():
				texts += [found.address, *self.words[f"type {found.sound_type}"], *self.words[_state(found)]]
				if found.duration is not None:
					minutes, seconds = divmod(int(found.duration.total_seconds()), 60)
					texts.append(f"{minutes}:{seconds:02d}")
			case FoundBank():
				texts += [found.directory, *self.words[f"mode {found.mode}"], *self.words[_repeat(found)]]
			case FoundEvent():
				texts += [found.start, found.end, found.recurrence, found.next_broadcast]
				texts += self.words[f"priority {found.priority}"]
			case FoundFeed():
				texts += [found.address, str(found.streams)]
		return texts

	def _sorted(self, criteria: Criteria, found_list: list[Found]) -> list[Found]:
		ordered = sorted(found_list, key=_natural(criteria.category))
		if criteria.sort is None:
			return ordered
		if isinstance(criteria.sort, int):
			rank = criteria.sort
			key: Callable[[Any], Any] = lambda found: "".join(found.columns[rank : rank + 1]).lower()  # noqa: E731
		else:
			key = self._keys()[criteria.sort]
		missing = [found for found in ordered if (criteria.sort not in KEEPING_EMPTY) and (key(found) == "")]
		present = [found for found in ordered if found not in missing]
		# Un tri de Python garde l'ordre des éléments égaux, même à l'envers.
		return [*sorted(present, key=key, reverse=criteria.descending), *missing]

	def _text(self, code: str) -> str:
		"""Le texte par lequel se trie une valeur que l'interface traduit ; vide sans elle."""
		return without_accents(self.words.get(code, ("",))[0])

	def _recurrence(self, recurrence: str) -> Any:
		"""Les jours dans l'ordre de la semaine, puis ce que dit un plugin."""
		if recurrence == "":
			return ""
		days = recurrence.split(", ")
		if set(days) <= set(self.days):
			return (0, [self.days.index(day) for day in days], "")
		return (1, [], recurrence)

	def _next_broadcast(self, text: str) -> str:
		"""À l'antenne, avant toute date."""
		if (text != "") and (text == self.now):
			return "0"
		return text

	def _keys(self) -> dict[Column, Callable[[Any], Any]]:
		return {
			Column.CATEGORY: lambda found: RANKS[found.category],
			Column.NAME: lambda found: found.name.lower(),
			Column.PUBLIC_NAME: lambda found: found.public_name.lower(),
			Column.ANOMALY: lambda found: found.problem != "",
			Column.PROBLEM: lambda found: self._text(f"problem {found.problem}"),
			Column.ARTIST: lambda found: found.artist.lower(),
			Column.TITLE: lambda found: found.title.lower(),
			Column.TYPE: lambda found: self._text(f"type {found.sound_type}"),
			Column.STATE: lambda found: self._text(_state(found)),
			Column.DURATION: _duration,
			Column.ADDRESS: lambda found: found.address.lower(),
			Column.MODE: lambda found: self._text(f"mode {found.mode}"),
			Column.NO_REPEAT: lambda found: self._text(_repeat(found)),
			Column.DIRECTORY: lambda found: found.directory.lower(),
			Column.PRIORITY: lambda found: IMPORTANCE.index(found.priority),
			Column.START: lambda found: _moment(found.start),
			Column.END: lambda found: _moment(found.end),
			Column.RECURRENCE: lambda found: self._recurrence(found.recurrence),
			Column.NEXT_BROADCAST: lambda found: self._next_broadcast(found.next_broadcast),
			Column.STREAMS: lambda found: found.streams,
			Column.CREATED: lambda found: (found.created_at) or (""),
			Column.BANKS: lambda found: found.banks.lower(),
			Column.PLAYS: lambda found: {None: ""}.get(found.plays, found.plays),
		}


OF_SOUNDS = ("artist", "title", "plays", "created", "tag")
"""Ce que seul un sonore a."""
FIELDS = {"type": "sound_type", "location": "address"}
"""Le champ de Found que lit un filtre, quand il n'a pas son nom."""
COMPARED: dict[Operator, Callable[[Any, Any], bool]] = {Operator.MORE: gt, Operator.LESS: lt}


def _state(found: Found) -> str:
	return f"state {found.state} {found.audit_requested}".lower()


def _repeat(found: FoundBank) -> str:
	return f"no_repeat {found.no_repeat}".lower()


def _moment(text: str) -> Any:
	"""Un début ou une fin : les événements qui reviennent, par l'heure, puis les autres, par la date."""
	if text == "":
		return ""
	return (len(text) > ONCE, text)

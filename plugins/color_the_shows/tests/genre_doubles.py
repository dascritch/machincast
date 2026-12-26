"""Doublure en mémoire du port des genres (machincast_color_the_shows.genres_repository), pour tester la palette, la
section et la fenêtre du plugin sans PostgreSQL (https://github.com/dascritch/machincast/issues/913)."""

from collections.abc import Iterator
from contextlib import contextmanager

from machincast_color_the_shows.genres_repository import GenresRepository

from machincast.plugins.repository import Unreachable

GENRES = {1: ("talk", "#f2c14e"), 2: ("jazz", "#5b8def"), 3: ("metal", "#3d3d3d"), 4: ("reggae", "#e07b39")}
PRIORITIES = {"background_programming": "#b4b4b4", "show": "#8fd19e", "special": "#f08c8c"}
"""Les genres et les couleurs que crée la migration du plugin."""


class InMemoryGenres:
	"""Les genres, les couleurs des priorités et le genre des événements, d'abord ceux de l'installation."""

	def __init__(self) -> None:
		self._genres = dict(GENRES)
		self._priorities = dict(PRIORITIES)
		self._events: dict[int, int] = {}
		self._last = max(GENRES)

	def genres(self) -> list[tuple[int, str, str]]:
		found = [(identifier, name, colour) for identifier, (name, colour) in self._genres.items()]
		return sorted(found, key=lambda genre: (genre[1].lower(), genre[0]))

	def priorities(self) -> dict[str, str]:
		return dict(self._priorities)

	def event_genres(self) -> dict[int, int]:
		return dict(self._events)

	def event_genre(self, event: int) -> int | None:
		return self._events.get(event)

	def write_genre(self, event: int, genre: int | None) -> None:
		if genre is None:
			self._events.pop(event, None)
			return
		self._events[event] = genre

	def save(self, kept: list[tuple[int | None, str, str]], priority_colours: dict[str, str]) -> None:
		genres = {}
		for identifier, name, colour in kept:
			genres[self._numbered(identifier)] = (name, colour)
		self._genres = genres
		self._events = {event: genre for event, genre in self._events.items() if genre in genres}
		self._priorities.update(priority_colours)

	def _numbered(self, identifier: int | None) -> int:
		if identifier is not None:
			return identifier
		self._last += 1
		return self._last

	@contextmanager
	def opened(self) -> Iterator[GenresRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		yield self


@contextmanager
def unreachable() -> Iterator[GenresRepository]:
	"""Une base qui ne répond pas."""
	raise Unreachable("connexion refusée")
	yield

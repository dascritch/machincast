"""Doublure en mémoire du port de l'enregistrement du direct (machincast_live_recording.recordings_repository)."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime

from machincast_live_recording.recordings import Settings, Source
from machincast_live_recording.recordings_repository import RecordingsRepository

from machincast.plugins.repository import Unreachable
from machincast.shared.feed_access import Authentication


class InMemoryRecordings:
	def __init__(self) -> None:
		self.reachable = True
		self.incidents: list[str] = []
		self._settings = Settings()
		self._feeds: dict[int, Source] = {}
		self._sounds: dict[int, int | None] = {}
		self._accesses: dict[int, Authentication] = {}
		self._banks: list[str] = []

	def add_feed(self, name: str) -> int:
		feed = len(self._feeds) + 1
		self._feeds[feed] = Source(feed, name)
		return feed

	def protect(self, feed: int, authentication: Authentication) -> None:
		self._accesses[feed] = authentication

	def add_sound(self, feed: int | None) -> int:
		sound = len(self._sounds) + 1
		self._sounds[sound] = feed
		return sound

	def add_bank(self, directory: str) -> None:
		self._banks.append(directory)

	def settings(self) -> Settings:
		return self._settings

	def write_settings(self, settings: Settings) -> None:
		self._settings = settings

	def feed_of(self, sound: int) -> int | None:
		return self._sounds.get(sound)

	def authentication(self, feed: int) -> Authentication | None:
		return self._accesses.get(feed)

	def sources(self) -> list[Source]:
		return sorted(self._feeds.values(), key=lambda source: source.name)

	def bank_directories(self) -> list[str]:
		return sorted(set(self._banks))

	def note_incident(self, message: str, _instant: datetime) -> None:
		self.incidents.append(message)

	@contextmanager
	def opened(self) -> Iterator[RecordingsRepository]:
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self

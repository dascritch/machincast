"""Doublure en mémoire du port de la fiche d'un sonore (machincast.interface.sounds_repository), pour sa suite de contrat
et les scénarios de la fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Mapping
from dataclasses import replace
from datetime import datetime
from typing import Any

from machincast.interface.insertions_repository import Named
from machincast.interface.sounds_repository import EditedSound, FeedChoice, StoredSound
from machincast.plugins.repository import Unreachable

MUSIC = "music_metadata."


def _merged(known: Mapping[str, Any], changed: Mapping[str, object]) -> dict[str, Any]:
	"""Les valeurs changées à la place des anciennes ; None retire la clé."""
	return {key: value for key, value in {**known, **changed}.items() if value is not None}


class InMemorySounds:
	def __init__(self) -> None:
		self.sounds: dict[int, StoredSound] = {}
		self.choices: list[FeedChoice] = []
		self.events: list[Named] = []
		"""Les événements de secours."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def sound(self, identifier: int) -> StoredSound | None:
		self._reach()
		return self.sounds.get(identifier)

	def feeds(self) -> list[FeedChoice]:
		self._reach()
		return sorted(self.choices, key=lambda feed: feed.name)

	def fallbacks(self) -> list[Named]:
		self._reach()
		return sorted(self.events, key=lambda event: event.name)

	def insert_stream(self, url: str | None, feed: int | None) -> int:
		self._reach()
		identifier = max(self.sounds, default=0) + 1
		self.sounds[identifier] = self._following(StoredSound("stream", stream_url=url, feed_id=feed))
		return identifier

	def update(self, identifier: int, edited: EditedSound, instant: datetime) -> bool:
		self._reach()
		sound = self.sounds.get(identifier)
		if sound is None:
			return False
		music = {name.removeprefix(MUSIC): value for name, value in edited.fields.items() if name.startswith(MUSIC)}
		columns: dict[str, Any] = {name: value for name, value in edited.fields.items() if not name.startswith(MUSIC)}
		properties = dict(sound.properties)
		if not {"state", "broadcast_start", "broadcast_end"}.isdisjoint(columns):
			properties.pop("before_enabling", None)
		written = replace(
			sound,
			**columns,
			music_metadata=_merged(sound.music_metadata, music),
			edited_fields=list(dict.fromkeys([*sound.edited_fields, *edited.by_hand])),
			properties=_merged(properties, edited.settings),
		)
		self.sounds[identifier] = self._following(self._scheduled(written, instant))
		return True

	def forget_edited(self, identifier: int, fields: list[str]) -> None:
		self._reach()
		sound = self.sounds[identifier]
		self.sounds[identifier] = replace(
			sound, edited_fields=[name for name in sound.edited_fields if name not in fields]
		)

	def _scheduled(self, sound: StoredSound, instant: datetime) -> StoredSound:
		if sound.state not in ("active", "scheduled"):
			return sound
		if (sound.broadcast_start is not None) and (sound.broadcast_start > instant):
			return replace(sound, state="scheduled")
		return replace(sound, state="active")

	def _following(self, sound: StoredSound) -> StoredSound:
		"""Le stream, avec l'adresse du feed qu'il suit."""
		urls = {feed.identifier: feed.url for feed in self.choices}
		return replace(sound, feed_url=urls.get(sound.feed_id))

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

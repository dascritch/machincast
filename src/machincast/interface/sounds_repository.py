"""Le port de la fiche d'un sonore (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.sound_card). L'adaptateur est machincast.interface.sounds_postgres, la doublure des tests
tests.doubles.sounds. Là où le sonore sert, et son état, ont les leurs, machincast.interface.sound_uses_repository et
machincast.interface.sound_states_repository."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Protocol

from machincast.interface.insertions_repository import Named


@dataclass(frozen=True)
class FeedChoice:
	"""Un feed qu'un stream peut suivre."""

	identifier: int
	name: str
	url: str


@dataclass(frozen=True)
class StoredSound:
	"""Un sonore ; ses champs modifiables ont le nom que leur donne edited_fields."""

	type: str
	"""« file » ou « stream »."""
	location: str | None = None
	stream_url: str | None = None
	feed_id: int | None = None
	feed_url: str | None = None
	fallback_event_id: int | None = None
	artist: str | None = None
	title: str | None = None
	music_metadata: Mapping[str, Any] = field(default_factory=dict)
	crossfade_start: timedelta | None = None
	crossfade_end: timedelta | None = None
	"""None : non réglé ; une durée nulle est un réglage (https://github.com/dascritch/machincast/issues/145)."""
	max_plays: int | None = None
	state: str = "active"
	hide_metadata: bool | None = None
	duration: timedelta | None = None
	broadcast_start: datetime | None = None
	broadcast_end: datetime | None = None
	edited_fields: list[str] = field(default_factory=list)
	"""Les champs saisis à la main, que l'indexeur ne change plus."""
	mime_type: str | None = None
	checked_at: datetime | None = None
	silence_detection: bool = False
	detected_start: timedelta | None = None
	detected_end: timedelta | None = None
	audited: bool = False
	properties: Mapping[str, Any] = field(default_factory=dict)
	"""Dont son seuil de crête, les points et les positions de ses fondus."""


@dataclass(frozen=True)
class EditedSound:
	"""Ce qui change d'un sonore."""

	fields: Mapping[str, object]
	"""Les seuls champs modifiés de StoredSound ; une métadonnée musicale est « music_metadata.<clé> », None la retire."""
	settings: Mapping[str, object]
	"""Ses réglages propres, parmi ses propriétés, dont une valeur None retire la clé."""

	@property
	def by_hand(self) -> list[str]:
		"""Les champs que l'indexeur ne changera plus : tous, sauf l'état, qu'un fichier défectueux change encore."""
		return [name for name in self.fields if name != "state"]


class SoundsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def sound(self, identifier: int) -> StoredSound | None: ...

	def feeds(self) -> list[FeedChoice]:
		"""Les feeds qu'un stream peut suivre, par nom."""
		...

	def fallbacks(self) -> list[Named]:
		"""Les événements de secours, non supprimés, par nom."""
		...

	def insert_stream(self, url: str | None, feed: int | None) -> int:
		"""Un nouveau stream, actif, à cette adresse ou qui suit ce feed ; son identifiant."""
		...

	def update(self, identifier: int, edited: EditedSound, instant: datetime) -> bool:
		"""Écrit ce qui change, et le reste est gardé, tel que l'indexation ou la diffusion l'a laissé. Un sonore actif
		attend sa date de début, si elle suit cet instant (https://github.com/dascritch/machincast/issues/962). Faux, et
		rien ne s'écrit, pour un sonore absent de la base."""
		...

	def forget_edited(self, identifier: int, fields: list[str]) -> None:
		"""Ces champs ne sont plus saisis à la main : l'indexeur les remplit de nouveau
		(https://github.com/dascritch/machincast/issues/388)."""
		...

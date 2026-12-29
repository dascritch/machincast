"""Le port du catalogue de l'intranet : les listes et les fiches des sonores, banques, séquences et événements
(https://github.com/dascritch/machincast/issues/1177).

Il rend des objets métier typés, jamais une ligne de la base : l'API en fait ses DTO
(https://github.com/dascritch/machincast/issues/1176). L'adaptateur PostgreSQL est
machincast.webserver.catalogue_postgres, la doublure des tests tests.doubles.catalogue.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Protocol

DEFAULT_LIMIT = 100
"""Éléments d'une page, par défaut."""
MAXIMUM_LIMIT = 1000
"""Éléments d'une page, au plus."""


@dataclass(frozen=True)
class SoundSummary:
	"""Un sonore, dans la liste du catalogue."""

	id: int
	type: str
	artist: str | None
	title: str | None
	location: str | None
	stream_url: str | None
	state: str
	duration: timedelta | None
	modified_at: datetime


@dataclass(frozen=True)
class BankSummary:
	"""Une banque, dans la liste du catalogue."""

	id: int
	internal_name: str
	public_name: str | None
	mode: str
	no_repeat: bool
	modified_at: datetime


@dataclass(frozen=True)
class SequenceSummary:
	"""Une séquence, dans la liste du catalogue."""

	id: int
	internal_name: str
	public_name: str | None
	modified_at: datetime


@dataclass(frozen=True)
class EventSummary:
	"""Un événement, dans la liste du catalogue."""

	id: int
	internal_name: str
	public_name: str | None
	priority: str
	starts_at: datetime | None
	ends_at: datetime | None
	recurrence_days: tuple[str, ...]
	modified_at: datetime


@dataclass(frozen=True)
class SoundCard:
	"""La fiche d'un sonore, telle que la table la garde, sauf les champs d'indexation et d'édition."""

	id: int
	type: str
	location: str | None
	stream_url: str | None
	feed_id: int | None
	fallback_event_id: int | None
	artist: str | None
	title: str | None
	music_metadata: dict[str, Any]
	crossfade_start: timedelta | None
	crossfade_end: timedelta | None
	max_plays: int | None
	state: str
	hide_metadata: bool | None
	duration: timedelta | None
	broadcast_start: datetime | None
	broadcast_end: datetime | None
	file_modified_at: datetime | None
	file_size: int | None
	indexed_at: datetime | None
	modified_at: datetime
	mime_type: str | None
	checked_at: datetime | None
	detected_start: timedelta | None
	detected_end: timedelta | None
	silence_detection: bool
	audit_requested: bool
	audited_at: datetime | None
	audit_threshold: float | None
	deleted_at: datetime | None
	missing_at: datetime | None
	properties: dict[str, Any]


@dataclass(frozen=True)
class BankItem:
	"""Un sonore d'une banque, dans l'ordre de la banque."""

	position: int
	sound_id: int | None
	name: str | None
	state: str


@dataclass(frozen=True)
class Directory:
	"""Un répertoire indexé par une banque."""

	directory: str
	scanned_at: datetime | None


@dataclass(frozen=True)
class BankCard:
	"""La fiche d'une banque, ses sonores et ses répertoires compris."""

	id: int
	internal_name: str
	public_name: str | None
	mode: str
	hide_metadata: bool | None
	no_repeat: bool
	modified_at: datetime
	crossfade_start_rule: str
	crossfade_start: timedelta
	crossfade_end_rule: str
	crossfade_end: timedelta
	min_duration: timedelta | None
	max_duration: timedelta | None
	silence_detection: bool
	deleted_at: datetime | None
	properties: dict[str, Any]
	items: list[BankItem]
	directories: list[Directory]


@dataclass(frozen=True)
class SequenceItem:
	"""Un sonore ou une banque d'une séquence, dans l'ordre de la séquence."""

	position: int
	sound_id: int | None
	bank_id: int | None
	name: str | None


@dataclass(frozen=True)
class SequenceCard:
	"""La fiche d'une séquence, ses éléments compris."""

	id: int
	internal_name: str
	public_name: str | None
	hide_metadata: bool | None
	modified_at: datetime
	deleted_at: datetime | None
	properties: dict[str, Any]
	items: list[SequenceItem]


@dataclass(frozen=True)
class EventItem:
	"""Un sonore, une banque ou une séquence d'un événement, dans l'ordre de l'événement."""

	position: int
	sound_id: int | None
	bank_id: int | None
	sequence_id: int | None
	name: str | None


@dataclass(frozen=True)
class EventCard:
	"""La fiche d'un événement, ses éléments compris."""

	id: int
	internal_name: str
	public_name: str | None
	priority: str
	starts_at: datetime | None
	ends_at: datetime | None
	recurrence_days: tuple[str, ...]
	hide_metadata: bool | None
	modified_at: datetime
	deleted_at: datetime | None
	end_of_list: str
	properties: dict[str, Any]
	end_fallback_event_id: int | None
	stream_fallback_event_id: int | None
	items: list[EventItem]


type Card = SoundCard | BankCard | SequenceCard | EventCard
"""La fiche d'un des quatre genres d'élément."""

type Summary = SoundSummary | BankSummary | SequenceSummary | EventSummary
"""Un élément d'une des quatre listes."""


class CatalogueRepository(Protocol):
	"""Les listes par pages, sans les éléments supprimés, et les fiches par identifiant, supprimées comprises."""

	def sounds(self, after: int, limit: int) -> list[SoundSummary]:
		"""Une page de sonores, d'identifiant plus grand que after, triée par identifiant."""
		...

	def sound(self, identifier: int) -> SoundCard | None:
		"""La fiche d'un sonore, ou None s'il n'existe pas."""
		...

	def banks(self, after: int, limit: int) -> list[BankSummary]:
		"""Une page de banques, d'identifiant plus grand que after, triée par identifiant."""
		...

	def bank(self, identifier: int) -> BankCard | None:
		"""La fiche d'une banque, ses sonores et ses répertoires compris, ou None si elle n'existe pas."""
		...

	def sequences(self, after: int, limit: int) -> list[SequenceSummary]:
		"""Une page de séquences, d'identifiant plus grand que after, triée par identifiant."""
		...

	def sequence(self, identifier: int) -> SequenceCard | None:
		"""La fiche d'une séquence, ses éléments compris, ou None si elle n'existe pas."""
		...

	def events(self, after: int, limit: int) -> list[EventSummary]:
		"""Une page d'événements, d'identifiant plus grand que after, triée par identifiant."""
		...

	def event(self, identifier: int) -> EventCard | None:
		"""La fiche d'un événement, ses éléments compris, ou None s'il n'existe pas."""
		...

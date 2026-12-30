"""Les DTO de l'API v1 de l'intranet (https://github.com/dascritch/machincast/issues/1176).

Le chemin d'une réponse : PostgreSQL, adaptateur, objet typé du port, mapping explicite ici, DTO, JSON.
Aucun objet du port n'est sérialisé tel quel : un champ ajouté au port ou à la table n'entre dans `/api/v1` que
par une décision ici, champ par champ. `location` reste, le chemin du fichier sur le poste de diffusion.

Le schéma OpenAPI d'un DTO se déduit de sa définition (`schema_of`) : une seule définition par réponse, close
(`additionalProperties: false`). Les durées sont des secondes et les dates des ISO 8601, comme les sérialise
`machincast.webserver.api.dumps`.
"""

from dataclasses import dataclass, fields, is_dataclass
from datetime import date, datetime, timedelta
from types import NoneType, UnionType
from typing import Any, Union, get_args, get_origin, get_type_hints

from machincast.webserver.antenna_repository import Incident
from machincast.webserver.catalogue_repository import (
	BankCard,
	BankItem,
	BankSummary,
	Card,
	Directory,
	EventCard,
	EventItem,
	EventSummary,
	SequenceCard,
	SequenceItem,
	SequenceSummary,
	SoundCard,
	SoundSummary,
	Summary,
)


@dataclass(frozen=True)
class SoundSummaryDTO:
	"""Un sonore dans la liste `/api/v1/sounds`."""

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
class SoundCardDTO:
	"""La fiche d'un sonore dans `/api/v1/sounds/<id>`.

	`properties` et les champs techniques d'indexation et d'audit (`indexed_at`, `checked_at`, `file_modified_at`,
	`file_size`, `detected_start`, `detected_end`, `silence_detection`, `audit_requested`, `audited_at`,
	`audit_threshold`) sortent du contrat.
	"""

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
	modified_at: datetime
	mime_type: str | None
	deleted_at: datetime | None
	missing_at: datetime | None


def sound_summary(row: SoundSummary) -> SoundSummaryDTO:
	"""Le DTO d'un sonore de la liste, champ par champ depuis l'objet du port."""
	return SoundSummaryDTO(
		id=row.id,
		type=row.type,
		artist=row.artist,
		title=row.title,
		location=row.location,
		stream_url=row.stream_url,
		state=row.state,
		duration=row.duration,
		modified_at=row.modified_at,
	)


def sound_card(card: SoundCard) -> SoundCardDTO:
	"""Le DTO de la fiche d'un sonore, champ par champ depuis l'objet du port."""
	return SoundCardDTO(
		id=card.id,
		type=card.type,
		location=card.location,
		stream_url=card.stream_url,
		feed_id=card.feed_id,
		fallback_event_id=card.fallback_event_id,
		artist=card.artist,
		title=card.title,
		music_metadata=card.music_metadata,
		crossfade_start=card.crossfade_start,
		crossfade_end=card.crossfade_end,
		max_plays=card.max_plays,
		state=card.state,
		hide_metadata=card.hide_metadata,
		duration=card.duration,
		broadcast_start=card.broadcast_start,
		broadcast_end=card.broadcast_end,
		modified_at=card.modified_at,
		mime_type=card.mime_type,
		deleted_at=card.deleted_at,
		missing_at=card.missing_at,
	)


@dataclass(frozen=True)
class BankSummaryDTO:
	"""Une banque dans la liste `/api/v1/banks`."""

	id: int
	internal_name: str
	public_name: str | None
	mode: str
	no_repeat: bool
	modified_at: datetime


@dataclass(frozen=True)
class BankItemDTO:
	"""Un sonore d'une banque, dans sa fiche."""

	position: int
	sound_id: int | None
	name: str | None
	state: str


@dataclass(frozen=True)
class DirectoryDTO:
	"""Un répertoire indexé par une banque, dans sa fiche."""

	directory: str
	scanned_at: datetime | None


@dataclass(frozen=True)
class BankCardDTO:
	"""La fiche d'une banque dans `/api/v1/banks/<id>`. `properties` en sort."""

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
	items: list[BankItemDTO]
	directories: list[DirectoryDTO]


@dataclass(frozen=True)
class SequenceSummaryDTO:
	"""Une séquence dans la liste `/api/v1/sequences`."""

	id: int
	internal_name: str
	public_name: str | None
	modified_at: datetime


@dataclass(frozen=True)
class SequenceItemDTO:
	"""Un élément d'une séquence, dans sa fiche."""

	position: int
	sound_id: int | None
	bank_id: int | None
	name: str | None


@dataclass(frozen=True)
class SequenceCardDTO:
	"""La fiche d'une séquence dans `/api/v1/sequences/<id>`. `properties` en sort."""

	id: int
	internal_name: str
	public_name: str | None
	hide_metadata: bool | None
	modified_at: datetime
	deleted_at: datetime | None
	items: list[SequenceItemDTO]


@dataclass(frozen=True)
class EventSummaryDTO:
	"""Un événement dans la liste `/api/v1/events`."""

	id: int
	internal_name: str
	public_name: str | None
	priority: str
	starts_at: datetime | None
	ends_at: datetime | None
	recurrence_days: tuple[str, ...]
	modified_at: datetime


@dataclass(frozen=True)
class EventItemDTO:
	"""Un élément d'un événement, dans sa fiche."""

	position: int
	sound_id: int | None
	bank_id: int | None
	sequence_id: int | None
	name: str | None


@dataclass(frozen=True)
class EventCardDTO:
	"""La fiche d'un événement dans `/api/v1/events/<id>`. `properties` en sort."""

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
	end_fallback_event_id: int | None
	stream_fallback_event_id: int | None
	items: list[EventItemDTO]


def bank_summary(row: BankSummary) -> BankSummaryDTO:
	"""Le DTO d'une banque de la liste, champ par champ depuis l'objet du port."""
	return BankSummaryDTO(
		id=row.id,
		internal_name=row.internal_name,
		public_name=row.public_name,
		mode=row.mode,
		no_repeat=row.no_repeat,
		modified_at=row.modified_at,
	)


def bank_item(item: BankItem) -> BankItemDTO:
	"""Le DTO d'un sonore de banque, champ par champ depuis l'objet du port."""
	return BankItemDTO(position=item.position, sound_id=item.sound_id, name=item.name, state=item.state)


def directory(row: Directory) -> DirectoryDTO:
	"""Le DTO d'un répertoire de banque, champ par champ depuis l'objet du port."""
	return DirectoryDTO(directory=row.directory, scanned_at=row.scanned_at)


def bank_card(card: BankCard) -> BankCardDTO:
	"""Le DTO de la fiche d'une banque, champ par champ depuis l'objet du port."""
	return BankCardDTO(
		id=card.id,
		internal_name=card.internal_name,
		public_name=card.public_name,
		mode=card.mode,
		hide_metadata=card.hide_metadata,
		no_repeat=card.no_repeat,
		modified_at=card.modified_at,
		crossfade_start_rule=card.crossfade_start_rule,
		crossfade_start=card.crossfade_start,
		crossfade_end_rule=card.crossfade_end_rule,
		crossfade_end=card.crossfade_end,
		min_duration=card.min_duration,
		max_duration=card.max_duration,
		silence_detection=card.silence_detection,
		deleted_at=card.deleted_at,
		items=[bank_item(item) for item in card.items],
		directories=[directory(row) for row in card.directories],
	)


def sequence_summary(row: SequenceSummary) -> SequenceSummaryDTO:
	"""Le DTO d'une séquence de la liste, champ par champ depuis l'objet du port."""
	return SequenceSummaryDTO(
		id=row.id,
		internal_name=row.internal_name,
		public_name=row.public_name,
		modified_at=row.modified_at,
	)


def sequence_item(item: SequenceItem) -> SequenceItemDTO:
	"""Le DTO d'un élément de séquence, champ par champ depuis l'objet du port."""
	return SequenceItemDTO(position=item.position, sound_id=item.sound_id, bank_id=item.bank_id, name=item.name)


def sequence_card(card: SequenceCard) -> SequenceCardDTO:
	"""Le DTO de la fiche d'une séquence, champ par champ depuis l'objet du port."""
	return SequenceCardDTO(
		id=card.id,
		internal_name=card.internal_name,
		public_name=card.public_name,
		hide_metadata=card.hide_metadata,
		modified_at=card.modified_at,
		deleted_at=card.deleted_at,
		items=[sequence_item(item) for item in card.items],
	)


def event_summary(row: EventSummary) -> EventSummaryDTO:
	"""Le DTO d'un événement de la liste, champ par champ depuis l'objet du port."""
	return EventSummaryDTO(
		id=row.id,
		internal_name=row.internal_name,
		public_name=row.public_name,
		priority=row.priority,
		starts_at=row.starts_at,
		ends_at=row.ends_at,
		recurrence_days=row.recurrence_days,
		modified_at=row.modified_at,
	)


def event_item(item: EventItem) -> EventItemDTO:
	"""Le DTO d'un élément d'événement, champ par champ depuis l'objet du port."""
	return EventItemDTO(
		position=item.position,
		sound_id=item.sound_id,
		bank_id=item.bank_id,
		sequence_id=item.sequence_id,
		name=item.name,
	)


def event_card(card: EventCard) -> EventCardDTO:
	"""Le DTO de la fiche d'un événement, champ par champ depuis l'objet du port."""
	return EventCardDTO(
		id=card.id,
		internal_name=card.internal_name,
		public_name=card.public_name,
		priority=card.priority,
		starts_at=card.starts_at,
		ends_at=card.ends_at,
		recurrence_days=card.recurrence_days,
		hide_metadata=card.hide_metadata,
		modified_at=card.modified_at,
		deleted_at=card.deleted_at,
		end_of_list=card.end_of_list,
		end_fallback_event_id=card.end_fallback_event_id,
		stream_fallback_event_id=card.stream_fallback_event_id,
		items=[event_item(item) for item in card.items],
	)


def card(found: Card) -> SoundCardDTO | BankCardDTO | SequenceCardDTO | EventCardDTO:
	"""Le DTO de la fiche, selon le genre de l'objet du port."""
	if isinstance(found, SoundCard):
		return sound_card(found)
	if isinstance(found, BankCard):
		return bank_card(found)
	if isinstance(found, SequenceCard):
		return sequence_card(found)
	if isinstance(found, EventCard):
		return event_card(found)
	raise TypeError(type(found).__name__)


def summary(row: Summary) -> SoundSummaryDTO | BankSummaryDTO | SequenceSummaryDTO | EventSummaryDTO:
	"""Le DTO du résumé, selon le genre de l'objet du port."""
	if isinstance(row, SoundSummary):
		return sound_summary(row)
	if isinstance(row, BankSummary):
		return bank_summary(row)
	if isinstance(row, SequenceSummary):
		return sequence_summary(row)
	if isinstance(row, EventSummary):
		return event_summary(row)
	raise TypeError(type(row).__name__)


@dataclass(frozen=True)
class IncidentDTO:
	"""Un incident dans `/api/v1/incidents`."""

	id: int
	logged_at: datetime
	kind: str
	message: str
	sound_id: int | None
	bank_id: int | None
	event_id: int | None
	sound: str | None
	bank: str | None
	event: str | None


@dataclass(frozen=True)
class PastPlayDTO:
	"""Un passage terminé dans `/api/v1/live`, sous `previous`."""

	sound_id: int | None
	artist: str | None
	title: str | None
	location: str | None
	start: datetime
	end: datetime
	duration: timedelta
	event_id: int | None
	event: str | None
	sequence_id: int | None
	sequence: str | None
	bank_id: int | None
	bank: str | None


@dataclass(frozen=True)
class LiveSoundDTO:
	"""Un sonore de l'antenne en direct : en cours ou à venir."""

	sound_id: int
	type: str
	artist: str | None
	title: str | None
	location: str | None
	duration: float | None
	event: str
	event_id: int
	event_start: str | None
	event_end: str | None
	sequence: str | None
	sequence_id: int | None
	bank: str | None
	bank_id: int | None


@dataclass(frozen=True)
class PlayingSoundDTO(LiveSoundDTO):
	"""Le sonore en cours, avec sa position et sa fin estimée."""

	start: str | None
	estimated_end: str | None
	position: float


@dataclass(frozen=True)
class PlannedSoundDTO(LiveSoundDTO):
	"""Un sonore à venir, avec ses début et fin estimés."""

	estimated_start: str | None
	estimated_end: str | None


@dataclass(frozen=True)
class LiveEventDTO:
	"""Un événement de l'antenne en direct, autour de l'instant présent."""

	id: int
	name: str
	priority: str
	start: datetime | None
	end: datetime | None


@dataclass(frozen=True)
class LiveEventsDTO:
	"""Les événements précédent, en cours et suivant de l'antenne en direct."""

	previous: LiveEventDTO | None
	current: LiveEventDTO | None
	next: LiveEventDTO | None


@dataclass(frozen=True)
class LiveDTO:
	"""L'antenne en direct dans `/api/v1/live`."""

	time: datetime
	state: str
	public_text: str | None
	current: PlayingSoundDTO | None
	next: list[PlannedSoundDTO]
	previous: list[PastPlayDTO]
	events: LiveEventsDTO


@dataclass(frozen=True)
class OnAirDTO:
	"""Un moment où une occurrence serait à l'antenne, dans le calendrier."""

	start: datetime
	end: datetime


@dataclass(frozen=True)
class CalendarEntryDTO:
	"""Une occurrence dans `/api/v1/calendar`."""

	id: int
	name: str
	priority: str
	colour: str | None
	start: datetime
	end: datetime
	on_air: list[OnAirDTO]
	covered: bool
	skipped: bool
	deleted: bool
	defined: bool


def incident(row: Incident) -> IncidentDTO:
	"""Le DTO d'un incident, champ par champ depuis l'objet du port."""
	return IncidentDTO(
		id=row.id,
		logged_at=row.logged_at,
		kind=row.kind,
		message=row.message,
		sound_id=row.sound_id,
		bank_id=row.bank_id,
		event_id=row.event_id,
		sound=row.sound,
		bank=row.bank,
		event=row.event,
	)


def past_play(value: dict[str, Any]) -> PastPlayDTO:
	"""Le DTO d'un dernier passage, champ par champ depuis le dict de `live.live`."""
	return PastPlayDTO(
		sound_id=value["sound_id"],
		artist=value["artist"],
		title=value["title"],
		location=value["location"],
		start=value["start"],
		end=value["end"],
		duration=value["duration"],
		event_id=value["event_id"],
		event=value["event"],
		sequence_id=value["sequence_id"],
		sequence=value["sequence"],
		bank_id=value["bank_id"],
		bank=value["bank"],
	)


def playing_sound(value: dict[str, Any]) -> PlayingSoundDTO:
	"""Le DTO du sonore en cours, champ par champ depuis le dict de `live.live`."""
	return PlayingSoundDTO(
		sound_id=value["sound_id"],
		type=value["type"],
		artist=value["artist"],
		title=value["title"],
		location=value["location"],
		duration=value["duration"],
		event=value["event"],
		event_id=value["event_id"],
		event_start=value["event_start"],
		event_end=value["event_end"],
		sequence=value["sequence"],
		sequence_id=value["sequence_id"],
		bank=value["bank"],
		bank_id=value["bank_id"],
		start=value["start"],
		estimated_end=value["estimated_end"],
		position=value["position"],
	)


def planned_sound(value: dict[str, Any]) -> PlannedSoundDTO:
	"""Le DTO d'un sonore à venir, champ par champ depuis le dict de `live.live`."""
	return PlannedSoundDTO(
		sound_id=value["sound_id"],
		type=value["type"],
		artist=value["artist"],
		title=value["title"],
		location=value["location"],
		duration=value["duration"],
		event=value["event"],
		event_id=value["event_id"],
		event_start=value["event_start"],
		event_end=value["event_end"],
		sequence=value["sequence"],
		sequence_id=value["sequence_id"],
		bank=value["bank"],
		bank_id=value["bank_id"],
		estimated_start=value["estimated_start"],
		estimated_end=value["estimated_end"],
	)


def live_event(value: dict[str, Any] | None) -> LiveEventDTO | None:
	"""Le DTO d'un événement de l'antenne en direct, ou None hors de la période cherchée."""
	if value is None:
		return None
	return LiveEventDTO(
		id=value["id"], name=value["name"], priority=value["priority"], start=value["start"], end=value["end"]
	)


def live_answer(value: dict[str, Any]) -> LiveDTO:
	"""Le DTO de l'antenne en direct, champ par champ depuis le dict de `live.live`."""
	current = value["current"]
	current_dto = None
	if current is not None:
		current_dto = playing_sound(current)
	events = value["events"]
	return LiveDTO(
		time=value["time"],
		state=value["state"],
		public_text=value["public_text"],
		current=current_dto,
		next=[planned_sound(one) for one in value["next"]],
		previous=[past_play(one) for one in value["previous"]],
		events=LiveEventsDTO(
			previous=live_event(events["previous"]),
			current=live_event(events["current"]),
			next=live_event(events["next"]),
		),
	)


def on_air(value: dict[str, Any]) -> OnAirDTO:
	"""Le DTO d'un moment à l'antenne, champ par champ depuis le dict du calendrier."""
	return OnAirDTO(start=value["start"], end=value["end"])


def calendar_entry(value: dict[str, Any]) -> CalendarEntryDTO:
	"""Le DTO d'une occurrence, champ par champ depuis le dict de `calendar.entries`."""
	return CalendarEntryDTO(
		id=value["id"],
		name=value["name"],
		priority=value["priority"],
		colour=value["colour"],
		start=value["start"],
		end=value["end"],
		on_air=[on_air(one) for one in value["on_air"]],
		covered=value["covered"],
		skipped=value["skipped"],
		deleted=value["deleted"],
		defined=value["defined"],
	)


def _is_union(hint: Any) -> bool:
	"""Vrai quand le type est une union, `X | Y` ou `Union[X, Y]`."""
	origin = get_origin(hint)
	if origin is Union:
		return True
	return isinstance(hint, UnionType)


def _nullable(hint: Any) -> bool:
	"""Vrai quand le type admet None, donc quand le champ n'est pas requis dans le schéma."""
	if not _is_union(hint):
		return False
	return any(argument is NoneType for argument in get_args(hint))


def _object_schema(dto_type: type) -> dict[str, Any]:
	"""Le schéma d'un DTO : ses champs, ses requis, aucun champ en trop."""
	hints = get_type_hints(dto_type)
	properties: dict[str, Any] = {}
	required = []
	for dto_field in fields(dto_type):
		hint = hints[dto_field.name]
		properties[dto_field.name] = schema_of(hint)
		if not _nullable(hint):
			required.append(dto_field.name)
	return {"type": "object", "properties": properties, "required": required, "additionalProperties": False}


def schema_of(hint: Any) -> dict[str, Any]:
	"""Le schéma OpenAPI d'un type de DTO ou d'un de ses champs, déduit de sa définition."""
	if hint is Any:
		return {}
	if hint is NoneType:
		return {"type": "null"}
	if _is_union(hint):
		alternatives = []
		for argument in get_args(hint):
			alternatives.append(schema_of(argument))
		return {"anyOf": alternatives}
	origin = get_origin(hint)
	if origin is list:
		return {"type": "array", "items": schema_of(get_args(hint)[0])}
	if origin is tuple:
		return {"type": "array", "items": schema_of(get_args(hint)[0])}
	if origin is dict:
		return {"type": "object", "additionalProperties": {}}
	if (isinstance(hint, type)) and (is_dataclass(hint)):
		return _object_schema(hint)
	return _scalar_schema(hint)


def _scalar_schema(hint: Any) -> dict[str, Any]:
	"""Le schéma d'un type simple : texte, nombre, entier, booléen, date, durée en secondes."""
	if hint is bool:
		return {"type": "boolean"}
	if hint is int:
		return {"type": "integer"}
	if hint is float:
		return {"type": "number"}
	if hint is str:
		return {"type": "string"}
	if hint is datetime:
		return {"type": "string", "format": "date-time"}
	if hint is date:
		return {"type": "string", "format": "date"}
	if hint is timedelta:
		return {"type": "number"}
	raise TypeError(str(hint))

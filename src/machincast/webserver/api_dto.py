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

from machincast.webserver.catalogue_repository import SoundCard, SoundSummary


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
		return {"type": "object"}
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

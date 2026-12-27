"""L'état de la diffusion, dans les mots du contrat (https://github.com/dascritch/machincast/issues/1090).

La diffusion décrit son état par un dictionnaire (Broadcast._state) ; state_message en fait le message State de
machincast/shared/protocol/player.proto. Un champ que cette traduction ne connaît pas la fait échouer : ajouté à la
diffusion sans l'être au contrat, il se perdrait sans rien dire.
"""

from datetime import datetime
from typing import Any

from machincast.i18n import _
from machincast.shared.protocol import player_pb2 as contract

STATE_FIELDS = frozenset(
	{"timestamp", "state", "current", "outgoing", "blank", "next", "upcoming", "next_event", "grid_reread"},
)
SOUND_FIELDS = frozenset(
	{
		"sound_id",
		"type",
		"artist",
		"title",
		"public_text",
		"location",
		"duration",
		"event",
		"event_id",
		"event_priority",
		"event_start",
		"event_end",
		"lender",
		"lender_id",
		"sequence",
		"sequence_id",
		"bank",
		"bank_id",
		"estimated_end",
	}
)
"""Les champs d'un sonore, à l'antenne ou à venir."""
PLAYING_FIELDS = SOUND_FIELDS | {"start", "position", "progress", "buffer", "cut_by", "cut_by_id"}
PLANNED_FIELDS = SOUND_FIELDS | {"estimated_start", "healthy", "blank_before"}


def state_message(state: dict[str, Any]) -> contract.State:
	"""Le message du contrat que dit cet état ; ValueError, TypeError ou KeyError s'il ne peut pas le dire."""
	_check(state, STATE_FIELDS)
	blank = (state.get("blank")) or ({})
	following = None
	if state.get("next") is not None:
		following = _planned(state["next"])
	return contract.State(
		published_at=_instant(state.get("timestamp")),
		status=f"STATUS_{state['state'].upper()}",
		current=_playing(state.get("current")),
		outgoing=_playing(state.get("outgoing")),
		blank_until=_instant(blank.get("end")),
		next=following,
		upcoming=[_planned(sound) for sound in state.get("upcoming", ())],
		next_event=_next_event(state.get("next_event")),
		grid_reread_at=_instant(state.get("grid_reread")),
	)


def _check(fields: dict[str, Any], known: frozenset[str]) -> None:
	unknown = sorted(fields.keys() - known)
	if unknown != []:
		raise ValueError(_("fields missing from the contract: {names}").format(names=", ".join(unknown)))


def _instant(text: str | None) -> datetime | None:
	if text is None:
		return None
	return datetime.fromisoformat(text)


def _playing(sound: dict[str, Any] | None) -> contract.PlayingSound | None:
	if sound is None:
		return None
	_check(sound, PLAYING_FIELDS)
	buffer = sound.get("buffer")
	if buffer is not None:
		buffer = contract.Buffer(level_seconds=buffer["level"], target_seconds=buffer["target"])
	return contract.PlayingSound(
		sound=_sound(sound),
		start=_instant(sound["start"]),
		estimated_end=_instant(sound.get("estimated_end")),
		position_seconds=sound["position"],
		progress=sound.get("progress"),
		buffer=buffer,
		cut_by=_reference(sound, "cut_by"),
	)


def _planned(sound: dict[str, Any]) -> contract.PlannedSound:
	_check(sound, PLANNED_FIELDS)
	return contract.PlannedSound(
		sound=_sound(sound),
		estimated_start=_instant(sound.get("estimated_start")),
		estimated_end=_instant(sound.get("estimated_end")),
		healthy=sound.get("healthy"),
		blank_before_seconds=sound.get("blank_before"),
	)


def _sound(sound: dict[str, Any]) -> contract.Sound:
	return contract.Sound(
		id=sound["sound_id"],
		type=f"SOUND_TYPE_{sound['type'].upper()}",
		artist=sound.get("artist"),
		title=sound.get("title"),
		public_text=sound.get("public_text"),
		location=sound.get("location"),
		duration_seconds=sound.get("duration"),
		event=contract.Occurrence(
			id=sound["event_id"],
			name=sound["event"],
			priority=f"PRIORITY_{sound['event_priority'].upper()}",
			wall_start=sound.get("event_start"),
			wall_end=sound.get("event_end"),
		),
		lender=_reference(sound, "lender"),
		sequence=_reference(sound, "sequence"),
		bank=_reference(sound, "bank"),
	)


def _reference(sound: dict[str, Any], name: str) -> contract.Reference | None:
	"""Ce que nomment deux champs, « bank » et « bank_id » ; None sans identifiant."""
	identifier = sound.get(f"{name}_id")
	if identifier is None:
		return None
	return contract.Reference(id=identifier, name=sound.get(name))


def _next_event(event: dict[str, Any] | None) -> contract.Occurrence | None:
	if event is None:
		return None
	return contract.Occurrence(
		id=event["id"],
		name=event["name"],
		priority=f"PRIORITY_{event['priority'].upper()}",
		wall_start=event["start"],
		wall_end=event.get("end"),
	)

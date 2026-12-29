"""Suite de contrat du port du catalogue de l'intranet (https://github.com/dascritch/machincast/issues/1177).

Une seule suite, jouée sur les deux adaptateurs : la doublure en mémoire et PostgresCatalogue, sous le rôle
machincast_webserver comme en production.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest
from psycopg.types.json import Jsonb

from machincast.database import Role
from machincast.webserver.catalogue_postgres import PostgresCatalogue
from machincast.webserver.catalogue_repository import (
	BankCard,
	BankItem,
	BankSummary,
	Directory,
	EventCard,
	EventItem,
	EventSummary,
	SequenceCard,
	SequenceItem,
	SequenceSummary,
	SoundCard,
	SoundSummary,
)
from tests.contrat.databases import Connection, contract_database
from tests.doubles.catalogue import InMemoryCatalogue

MOMENT = datetime(2026, 12, 28, 10, 0, tzinfo=UTC)
AFTER = MOMENT + timedelta(minutes=5)
DELETED_AT = MOMENT + timedelta(days=1)

SOUND_1 = SoundCard(
	id=1,
	type="file",
	location="/srv/musique/cafe.flac",
	stream_url=None,
	feed_id=None,
	fallback_event_id=None,
	artist="Les Gaufres",
	title="Café à minuit",
	music_metadata={"year": 2026},
	crossfade_start=timedelta(seconds=1),
	crossfade_end=None,
	max_plays=None,
	state="active",
	hide_metadata=False,
	duration=timedelta(seconds=214),
	broadcast_start=None,
	broadcast_end=None,
	file_modified_at=MOMENT,
	file_size=12345,
	indexed_at=MOMENT,
	modified_at=MOMENT,
	mime_type="audio/flac",
	checked_at=MOMENT,
	detected_start=None,
	detected_end=None,
	silence_detection=False,
	audit_requested=False,
	audited_at=None,
	audit_threshold=None,
	deleted_at=None,
	missing_at=None,
	properties={"machincast": {"x": 1}},
)
SOUND_2 = SoundCard(
	id=2,
	type="stream",
	location=None,
	stream_url="https://flux.exemple/direct.flac",
	feed_id=None,
	fallback_event_id=None,
	artist=None,
	title="Direct",
	music_metadata={},
	crossfade_start=None,
	crossfade_end=None,
	max_plays=12,
	state="active",
	hide_metadata=None,
	duration=None,
	broadcast_start=None,
	broadcast_end=None,
	file_modified_at=None,
	file_size=None,
	indexed_at=None,
	modified_at=AFTER,
	mime_type=None,
	checked_at=None,
	detected_start=None,
	detected_end=None,
	silence_detection=False,
	audit_requested=True,
	audited_at=None,
	audit_threshold=None,
	deleted_at=None,
	missing_at=None,
	properties={},
)
SOUND_3 = SoundCard(
	id=3,
	type="file",
	location="/srv/musique/efface.flac",
	stream_url=None,
	feed_id=None,
	fallback_event_id=None,
	artist="Ancien",
	title="Effacé",
	music_metadata={},
	crossfade_start=None,
	crossfade_end=None,
	max_plays=None,
	state="active",
	hide_metadata=False,
	duration=timedelta(seconds=60),
	broadcast_start=None,
	broadcast_end=None,
	file_modified_at=None,
	file_size=None,
	indexed_at=None,
	modified_at=AFTER,
	mime_type=None,
	checked_at=None,
	detected_start=None,
	detected_end=None,
	silence_detection=False,
	audit_requested=False,
	audited_at=None,
	audit_threshold=None,
	deleted_at=DELETED_AT,
	missing_at=None,
	properties={},
)
BANK_1 = BankCard(
	id=1,
	internal_name="Rotation",
	public_name=None,
	mode="random",
	hide_metadata=False,
	no_repeat=True,
	modified_at=MOMENT,
	crossfade_start_rule="sound",
	crossfade_start=timedelta(0),
	crossfade_end_rule="sound",
	crossfade_end=timedelta(0),
	min_duration=None,
	max_duration=None,
	silence_detection=False,
	deleted_at=None,
	properties={"machincast": {"y": 2}},
	items=[
		BankItem(1, 1, "Les Gaufres – Café à minuit", "active"),
		BankItem(2, 2, "Direct", "active"),
	],
	directories=[Directory("/srv/musique", MOMENT)],
)
SEQUENCE_1 = SequenceCard(
	id=1,
	internal_name="Passage pub",
	public_name="Pub",
	hide_metadata=None,
	modified_at=MOMENT,
	deleted_at=None,
	properties={},
	items=[
		SequenceItem(1, 1, None, "Les Gaufres – Café à minuit"),
		SequenceItem(2, None, 1, "Rotation"),
	],
)
EVENT_1 = EventCard(
	id=1,
	internal_name="Fil de jour",
	public_name="Fil",
	priority="background_programming",
	starts_at=None,
	ends_at=None,
	recurrence_days=("monday", "wednesday"),
	hide_metadata=None,
	modified_at=MOMENT,
	deleted_at=None,
	end_of_list="replay",
	properties={"machincast": {"z": 3}},
	end_fallback_event_id=None,
	stream_fallback_event_id=None,
	items=[
		EventItem(1, 1, None, None, "Les Gaufres – Café à minuit"),
		EventItem(2, None, 1, None, "Rotation"),
		EventItem(3, None, None, 1, "Passage pub"),
	],
)


def _sound_summary(card: SoundCard) -> SoundSummary:
	return SoundSummary(
		card.id,
		card.type,
		card.artist,
		card.title,
		card.location,
		card.stream_url,
		card.state,
		card.duration,
		card.modified_at,
	)


def _bank_summary(card: BankCard) -> BankSummary:
	return BankSummary(card.id, card.internal_name, card.public_name, card.mode, card.no_repeat, card.modified_at)


def _sequence_summary(card: SequenceCard) -> SequenceSummary:
	return SequenceSummary(card.id, card.internal_name, card.public_name, card.modified_at)


def _event_summary(card: EventCard) -> EventSummary:
	return EventSummary(
		card.id,
		card.internal_name,
		card.public_name,
		card.priority,
		card.starts_at,
		card.ends_at,
		card.recurrence_days,
		card.modified_at,
	)


def _write_sound(owner: Connection, card: SoundCard) -> None:
	owner.execute(
		"INSERT INTO sounds (id, type, location, stream_url, feed_id, fallback_event_id, artist, title, music_metadata,"
		" crossfade_start, crossfade_end, max_plays, state, hide_metadata, duration, broadcast_start, broadcast_end,"
		" file_modified_at, file_size, indexed_at, modified_at, mime_type, checked_at, detected_start, detected_end,"
		" silence_detection, audit_requested, audited_at, audit_threshold, deleted_at, missing_at, properties)"
		" OVERRIDING SYSTEM VALUE VALUES"
		" (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
		(
			card.id,
			card.type,
			card.location,
			card.stream_url,
			card.feed_id,
			card.fallback_event_id,
			card.artist,
			card.title,
			Jsonb(card.music_metadata),
			card.crossfade_start,
			card.crossfade_end,
			card.max_plays,
			card.state,
			card.hide_metadata,
			card.duration,
			card.broadcast_start,
			card.broadcast_end,
			card.file_modified_at,
			card.file_size,
			card.indexed_at,
			card.modified_at,
			card.mime_type,
			card.checked_at,
			card.detected_start,
			card.detected_end,
			card.silence_detection,
			card.audit_requested,
			card.audited_at,
			card.audit_threshold,
			card.deleted_at,
			card.missing_at,
			Jsonb(card.properties),
		),
	)


def _write_bank(owner: Connection, card: BankCard) -> None:
	owner.execute(
		"INSERT INTO banks (id, internal_name, public_name, mode, hide_metadata, no_repeat, modified_at,"
		" crossfade_start_rule, crossfade_start, crossfade_end_rule, crossfade_end, min_duration, max_duration,"
		" silence_detection, deleted_at, properties) OVERRIDING SYSTEM VALUE"
		" VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
		(
			card.id,
			card.internal_name,
			card.public_name,
			card.mode,
			card.hide_metadata,
			card.no_repeat,
			card.modified_at,
			card.crossfade_start_rule,
			card.crossfade_start,
			card.crossfade_end_rule,
			card.crossfade_end,
			card.min_duration,
			card.max_duration,
			card.silence_detection,
			card.deleted_at,
			Jsonb(card.properties),
		),
	)
	for item in card.items:
		owner.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)",
			(card.id, item.sound_id, item.position),
		)
	for directory in card.directories:
		owner.execute(
			"INSERT INTO bank_directories (bank_id, directory, scanned_at) VALUES (%s, %s, %s)",
			(card.id, directory.directory, directory.scanned_at),
		)


def _write_sequence(owner: Connection, card: SequenceCard) -> None:
	owner.execute(
		"INSERT INTO sequences (id, internal_name, public_name, hide_metadata, modified_at, deleted_at, properties)"
		" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s, %s)",
		(
			card.id,
			card.internal_name,
			card.public_name,
			card.hide_metadata,
			card.modified_at,
			card.deleted_at,
			Jsonb(card.properties),
		),
	)
	for item in card.items:
		owner.execute(
			"INSERT INTO sequence_items (sequence_id, position, sound_id, bank_id) VALUES (%s, %s, %s, %s)",
			(card.id, item.position, item.sound_id, item.bank_id),
		)


def _write_event(owner: Connection, card: EventCard) -> None:
	owner.execute(
		"INSERT INTO events (id, internal_name, public_name, priority, starts_at, ends_at, recurrence_days,"
		" hide_metadata, modified_at, deleted_at, end_of_list, properties) OVERRIDING SYSTEM VALUE"
		" VALUES (%s, %s, %s, %s, %s, %s, %s::weekday[], %s, %s, %s, %s, %s)",
		(
			card.id,
			card.internal_name,
			card.public_name,
			card.priority,
			card.starts_at,
			card.ends_at,
			list(card.recurrence_days),
			card.hide_metadata,
			card.modified_at,
			card.deleted_at,
			card.end_of_list,
			Jsonb(card.properties),
		),
	)
	for item in card.items:
		owner.execute(
			"INSERT INTO event_items (event_id, position, sound_id, bank_id, sequence_id) VALUES (%s, %s, %s, %s, %s)",
			(card.id, item.position, item.sound_id, item.bank_id, item.sequence_id),
		)


@dataclass
class Case:
	repository: Any
	add_sound: Callable[[SoundCard], None]
	add_bank: Callable[[BankCard], None]
	add_sequence: Callable[[SequenceCard], None]
	add_event: Callable[[EventCard], None]


@pytest.fixture
def memory() -> Case:
	repository = InMemoryCatalogue()

	def add_sound(card: SoundCard) -> None:
		repository.sound_cards[card.id] = card
		if card.deleted_at is None:
			repository.listed_sounds.append(_sound_summary(card))

	def add_bank(card: BankCard) -> None:
		repository.bank_cards[card.id] = card
		if card.deleted_at is None:
			repository.listed_banks.append(_bank_summary(card))

	def add_sequence(card: SequenceCard) -> None:
		repository.sequence_cards[card.id] = card
		if card.deleted_at is None:
			repository.listed_sequences.append(_sequence_summary(card))

	def add_event(card: EventCard) -> None:
		repository.event_cards[card.id] = card
		if card.deleted_at is None:
			repository.listed_events.append(_event_summary(card))

	return Case(repository, add_sound, add_bank, add_sequence, add_event)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)

	def open_intranet() -> Any:
		connection = connect()
		connection.execute(f"SET ROLE {Role.INTRANET}")
		connection.commit()
		return connection

	with connect() as owner:
		owner.autocommit = True
		yield Case(
			PostgresCatalogue(open_intranet),
			lambda card: _write_sound(owner, card),
			lambda card: _write_bank(owner, card),
			lambda card: _write_sequence(owner, card),
			lambda card: _write_event(owner, card),
		)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_empty_catalogue_has_no_element(case: Case) -> None:
	assert case.repository.sounds(0, 10) == []
	assert case.repository.sound(1) is None
	assert case.repository.banks(0, 10) == []
	assert case.repository.bank(1) is None
	assert case.repository.sequences(0, 10) == []
	assert case.repository.sequence(1) is None
	assert case.repository.events(0, 10) == []
	assert case.repository.event(1) is None


def test_lists_are_paged_without_deleted_elements(case: Case) -> None:
	case.add_sound(SOUND_1)
	case.add_sound(SOUND_2)
	case.add_sound(SOUND_3)
	assert case.repository.sounds(0, 1) == [_sound_summary(SOUND_1)]
	assert case.repository.sounds(1, 10) == [_sound_summary(SOUND_2)]
	assert case.repository.sounds(2, 10) == []
	case.add_bank(BANK_1)
	assert case.repository.banks(0, 10) == [_bank_summary(BANK_1)]
	case.add_sequence(SEQUENCE_1)
	assert case.repository.sequences(0, 10) == [_sequence_summary(SEQUENCE_1)]
	case.add_event(EVENT_1)
	assert case.repository.events(0, 10) == [_event_summary(EVENT_1)]


def test_a_sound_card_is_typed_and_whole(case: Case) -> None:
	case.add_sound(SOUND_1)
	assert case.repository.sound(1) == SOUND_1


def test_a_bank_card_gives_its_sounds_and_directories(case: Case) -> None:
	case.add_sound(SOUND_1)
	case.add_sound(SOUND_2)
	case.add_bank(BANK_1)
	assert case.repository.bank(1) == BANK_1


def test_a_sequence_card_gives_its_items_in_order(case: Case) -> None:
	case.add_sound(SOUND_1)
	case.add_sound(SOUND_2)
	case.add_bank(BANK_1)
	case.add_sequence(SEQUENCE_1)
	assert case.repository.sequence(1) == SEQUENCE_1


def test_an_event_card_gives_its_items_and_its_days(case: Case) -> None:
	case.add_sound(SOUND_1)
	case.add_sound(SOUND_2)
	case.add_bank(BANK_1)
	case.add_sequence(SEQUENCE_1)
	case.add_event(EVENT_1)
	assert case.repository.event(1) == EVENT_1


def test_a_deleted_element_keeps_its_card(case: Case) -> None:
	case.add_sound(SOUND_3)
	assert case.repository.sounds(0, 10) == []
	assert case.repository.sound(3) == SOUND_3

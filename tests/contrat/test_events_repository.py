"""Suite de contrat du port de la fiche d'un événement (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import datetime, timedelta

import pytest

from machincast.interface.events_postgres import PostgresEvents
from machincast.interface.events_repository import DesignatedBy, EventsRepository, StoredEvent
from machincast.interface.insertions_repository import Named
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connect, Connection, as_interface, contract_database
from tests.doubles.events import InMemoryEvents

OUTAGE, SPARE, DELETED_FALLBACK, NEWS, NIGHT, DELETED, ABSENT = range(900_001, 900_008)
NAMED_STREAM, UNNAMED_STREAM, FILE, DELETED_STREAM = range(900_011, 900_015)
URL = "https://flux.exemple/direct"
BANK, FILE_BANK = 900_021, 900_022
SEQUENCE, SEQUENCE_OF_BANK, FILE_SEQUENCE = 900_031, 900_032, 900_033
START = datetime(2026, 12, 28, 19).astimezone()


def _event(name: str, priority: str, **changed: object) -> StoredEvent:
	return replace(StoredEvent(name, None, priority, None, None, [], None, "replay", None, None), **changed)


FALLBACK = _event("Panne", "fallback")
STORED = _event(
	"Journal",
	"show",
	public_name="Le journal",
	start=START,
	end=START + timedelta(hours=1),
	days=["monday", "friday"],
	hides=True,
	end_of_list="fallback",
	end_fallback=OUTAGE,
	stream_fallback=SPARE,
)
EVENTS = {
	OUTAGE: FALLBACK,
	SPARE: _event("Rechange", "fallback"),
	DELETED_FALLBACK: _event("Ancien secours", "fallback"),
	NEWS: STORED,
	NIGHT: _event("Nuit", "background_programming", stream_fallback=OUTAGE),
	DELETED: _event("Ancien fil", "background_programming", stream_fallback=OUTAGE),
}

type Case = tuple[EventsRepository, Callable[[], None]]
"""L'adaptateur, aux événements de EVENTS, dont DELETED_FALLBACK et DELETED sont supprimés ; et de quoi perdre la base."""


@pytest.fixture
def connect(request: pytest.FixtureRequest) -> Connect:
	return contract_database(request)


@pytest.fixture
def owner(connect: Connect) -> Iterator[Connection]:
	with connect() as connection:
		connection.autocommit = True
		for identifier, event in EVENTS.items():
			connection.execute(
				"INSERT INTO events (id, internal_name, public_name, priority, starts_at, ends_at, recurrence_days,"
				" hide_metadata, end_of_list, properties, deleted_at) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, %s, %s, %s, %s::weekday[], %s, %s, jsonb_strip_nulls(jsonb_build_object("
				"'end_fallback_event', %s::bigint, 'stream_fallback_event', %s::bigint)), %s)",
				(
					*(identifier, event.name, event.public_name, event.priority, event.start, event.end, event.days),
					*(event.hides, event.end_of_list, event.end_fallback, event.stream_fallback, None),
				),
			)
		connection.execute("UPDATE events SET deleted_at = now() WHERE id IN (%s, %s)", (DELETED_FALLBACK, DELETED))
		connection.execute(
			"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (900041, 'Direct', %s)", (URL,)
		)
		connection.execute(
			"INSERT INTO sounds (id, type, title, feed_id, fallback_event_id, location, deleted_at)"
			" OVERRIDING SYSTEM VALUE VALUES (900011, 'stream', 'antenne', 900041, 900001, NULL, NULL),"
			" (900012, 'stream', NULL, 900041, 900001, NULL, NULL),"
			" (900013, 'file', 'neige', NULL, NULL, '/srv/neige.flac', NULL),"
			" (900014, 'stream', 'ancien', 900041, NULL, NULL, now())"
		)
		connection.execute(
			"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE"
			" VALUES (900021, 'Directs', 'random'), (900022, 'Titres', 'random')"
		)
		connection.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (900021, 900011, 1), (900022, 900013, 1)"
		)
		connection.execute(
			"INSERT INTO sequences (id, internal_name) OVERRIDING SYSTEM VALUE"
			" VALUES (900031, 'Relais'), (900032, 'Relais au choix'), (900033, 'Habillage')"
		)
		connection.execute(
			"INSERT INTO sequence_items (sequence_id, position, sound_id, bank_id)"
			" VALUES (900031, 1, 900012, NULL), (900032, 1, NULL, 900021), (900033, 1, 900013, NULL)"
		)
		yield connection


@pytest.fixture
def postgresql(connect: Connect, owner: Connection) -> Iterator[Case]:
	with as_interface(connect) as writer:
		yield PostgresEvents(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryEvents()
	repository.events = dict(EVENTS)
	repository.deleted = {DELETED_FALLBACK, DELETED}
	repository.streams = {
		"sound": {NAMED_STREAM, UNNAMED_STREAM},
		"bank": {BANK},
		"sequence": {SEQUENCE, SEQUENCE_OF_BANK},
	}
	repository.rescued = {OUTAGE: [URL, "antenne"]}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_event_says_its_fields(case: Case) -> None:
	events, _lose = case
	assert (events.event(NEWS), events.event(OUTAGE), events.event(ABSENT)) == (STORED, FALLBACK, None)


@pytest.mark.parametrize(
	"written",
	[
		replace(STORED, name="Flash"),
		_event("Flash", "background_programming", hides=False, stream_fallback=SPARE),
		_event("Flash", "breaking", start=START, end=START + timedelta(minutes=5), end_of_list="lend_name"),
	],
	ids=["une émission", "un fil musical", "un imprévu"],
)
def test_a_written_event_is_read_back(case: Case, written: StoredEvent) -> None:
	events, _lose = case
	assert events.event(events.insert(written)) == written
	changed = replace(written, name="Journal du soir")
	events.update(NEWS, changed)
	assert events.event(NEWS) == changed


def test_the_fallbacks_are_offered_by_name_but_itself(case: Case) -> None:
	events, _lose = case
	outage, spare = Named(OUTAGE, "Panne"), Named(SPARE, "Rechange")
	assert (events.fallbacks(None), events.fallbacks(OUTAGE)) == ([outage, spare], [spare])


def test_a_name_is_taken_by_another_event_that_is_not_deleted(case: Case) -> None:
	events, _lose = case
	assert events.name_taken("Journal", None)
	assert not events.name_taken("Journal", NEWS)
	assert not events.name_taken("Ancien fil", None)


@pytest.mark.parametrize(
	("sounds", "banks", "sequences", "called"),
	[
		([FILE, NAMED_STREAM], [], [], True),
		([], [FILE_BANK, BANK], [], True),
		([], [], [FILE_SEQUENCE, SEQUENCE], True),
		([], [], [SEQUENCE_OF_BANK], True),
		([FILE, DELETED_STREAM], [FILE_BANK], [FILE_SEQUENCE], False),
		([], [], [], False),
	],
)
def test_a_stream_is_called_directly_or_not(
	case: Case, sounds: list[int], banks: list[int], sequences: list[int], called: bool
) -> None:
	events, _lose = case
	assert events.calls_stream(sounds, banks, sequences) is called


def test_a_fallback_says_what_designates_it(case: Case) -> None:
	events, _lose = case
	assert events.designated_by(OUTAGE) == DesignatedBy(["Journal", "Nuit"], ["antenne", URL])
	assert events.designated_by(SPARE) == DesignatedBy(["Journal"], [])
	assert events.designated_by(NEWS) == DesignatedBy([], [])


def test_a_lost_database_is_unreachable(case: Case) -> None:
	events, lose = case
	lose()
	for operation in (
		lambda: events.event(NEWS),
		lambda: events.fallbacks(None),
		lambda: events.name_taken("Journal", None),
		lambda: events.insert(FALLBACK),
		lambda: events.update(OUTAGE, FALLBACK),
		lambda: events.calls_stream([FILE], [], []),
		lambda: events.designated_by(OUTAGE),
	):
		with pytest.raises(Unreachable):
			operation()


def test_the_property_of_a_plugin_stays(postgresql: Case, owner: Connection) -> None:
	events, _lose = postgresql
	owner.execute("""UPDATE events SET properties = properties || '{"greffon": {"ton": 3}}' WHERE id = %s""", (NEWS,))
	events.update(NEWS, replace(STORED, end_of_list="replay", end_fallback=None, stream_fallback=None))
	assert owner.execute("SELECT properties FROM events WHERE id = %s", (NEWS,)).fetchone() == (
		{"greffon": {"ton": 3}},
	)

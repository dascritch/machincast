"""Suite de contrat du port de l'antenne passée (https://github.com/dascritch/machincast/issues/1177).

Une seule suite, jouée sur les deux adaptateurs : la doublure en mémoire et PostgresAntenna, sous le rôle
machincast_webserver comme en production.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import uuid4

import pytest

from machincast.database import Role
from machincast.webserver.antenna_postgres import PostgresAntenna
from machincast.webserver.antenna_repository import Incident, PastPlay
from tests.contrat.databases import Connection, contract_database
from tests.doubles.antenna import InMemoryAntenna

START = datetime(2026, 12, 28, 10, 0, tzinfo=UTC)
FIRST = PastPlay(
	sound_id=1,
	artist="Les Gaufres",
	title="Café à minuit",
	location="/srv/musique/cafe.flac",
	start=START,
	end=START + timedelta(minutes=3),
	duration=timedelta(minutes=3),
	event_id=1,
	event="Journal",
	sequence_id=None,
	sequence=None,
	bank_id=1,
	bank="Rotation",
)
SECOND = PastPlay(
	sound_id=1,
	artist="Les Gaufres",
	title="Café à minuit",
	location="/srv/musique/cafe.flac",
	start=START + timedelta(minutes=3),
	end=START + timedelta(minutes=5),
	duration=timedelta(minutes=2),
	event_id=1,
	event="Journal",
	sequence_id=None,
	sequence=None,
	bank_id=None,
	bank=None,
)
INCIDENTS = [
	Incident(3, START + timedelta(minutes=2), "dropped stream", "flux tombé", None, None, None, None, None, None),
	Incident(
		2,
		START + timedelta(minutes=1),
		"dead air",
		"blanc de 4 s",
		1,
		1,
		1,
		"Les Gaufres – Café à minuit",
		"Rotation",
		"Journal",
	),
]
ALL_LOGS = [
	Incident(1, START, "start", "pour information", None, None, None, None, None, None),
	*INCIDENTS,
	Incident(4, START + timedelta(minutes=3), "late", "avertissement", None, None, None, None, None, None),
]
"""Tout le log : seuls les incidens en sortent."""
LEVELS = {1: "info", 2: "incident", 3: "incident", 4: "warning"}


def _write_postgres(owner: Connection) -> None:
	owner.execute(
		"INSERT INTO sounds (id, type, artist, title, location, duration) OVERRIDING SYSTEM VALUE"
		" VALUES (1, 'file', %s, %s, %s, %s)",
		("Les Gaufres", "Café à minuit", "/srv/musique/cafe.flac", timedelta(seconds=214)),
	)
	owner.execute(
		"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE VALUES (1, 'Rotation', 'random')"
	)
	owner.execute(
		"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE"
		" VALUES (1, 'Journal', 'background_programming')"
	)
	for entry in ALL_LOGS:
		owner.execute(
			"INSERT INTO log (id, logged_at, level, kind, message, sound_id, bank_id, event_id)"
			" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
			(
				entry.id,
				entry.logged_at,
				LEVELS[entry.id],
				entry.kind,
				entry.message,
				entry.sound_id,
				entry.bank_id,
				entry.event_id,
			),
		)
	for play in (FIRST, SECOND):
		owner.execute(
			"INSERT INTO airplay (play_id, started_at, ended_at, sound_id, bank_id, event_id, location, artist, title,"
			" played_duration, without_incident) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, true)",
			(
				uuid4(),
				play.start,
				play.end,
				play.sound_id,
				play.bank_id,
				play.event_id,
				play.location,
				play.artist,
				play.title,
				play.duration,
			),
		)


@dataclass
class Case:
	repository: Any
	fill: Callable[[], None]


@pytest.fixture
def memory() -> Case:
	repository = InMemoryAntenna()

	def fill() -> None:
		repository.incident_list = list(INCIDENTS)
		repository.play_list = list(reversed([FIRST, SECOND]))

	return Case(repository, fill)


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
		yield Case(PostgresAntenna(open_intranet), lambda: _write_postgres(owner))


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_empty_antenna_has_nothing(case: Case) -> None:
	assert case.repository.incidents() == []
	assert case.repository.previous_plays() == []


def test_only_incidents_come_newest_first(case: Case) -> None:
	case.fill()
	assert case.repository.incidents() == INCIDENTS


def test_incidents_can_be_limited(case: Case) -> None:
	case.fill()
	assert case.repository.incidents(1) == INCIDENTS[:1]


def test_plays_come_newest_first(case: Case) -> None:
	case.fill()
	assert case.repository.previous_plays() == [SECOND, FIRST]


def test_plays_can_be_limited(case: Case) -> None:
	case.fill()
	assert case.repository.previous_plays(1) == [SECOND]
	assert case.repository.previous_plays(5) == [SECOND, FIRST]

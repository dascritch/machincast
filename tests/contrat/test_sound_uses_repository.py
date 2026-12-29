"""Suite de contrat du port de ce qui se sert d'un sonore (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from datetime import datetime, timedelta

import pytest

from machincast.interface.sound_uses_postgres import PostgresSoundUses
from machincast.interface.sound_uses_repository import PlayIncident, Relation, SoundPlay, SoundUsesRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connection, as_interface, contract_database
from tests.doubles.sound_uses import InMemorySoundUses

SOUND, UNUSED = 900_001, 900_002
SEQUENCE = Relation("sequence", 900_011, "Habillage")
JINGLES = Relation("bank", 900_021, "Jingles", timedelta(seconds=5), timedelta(seconds=30), silence_detection=True)
TITLES = Relation("bank", 900_022, "Titres")
EVENT = Relation("event", 900_031, "Matinale")
RELATIONS = [SEQUENCE, JINGLES, TITLES, EVENT]
DIRECTORIES = ["/srv/jingles", "/srv/titres"]
MINUTE = timedelta(minutes=1)
START = datetime(2026, 12, 29, 7).astimezone()
FIRST = SoundPlay(START, START + 3 * MINUTE, 3 * MINUTE, "Matinale", "Habillage", None, [])
SECOND = SoundPlay(
	START + 10 * MINUTE,
	START + 11 * MINUTE,
	MINUTE,
	"Matinale",
	None,
	"Titres",
	[
		PlayIncident(START + 10 * MINUTE, "silence", "Silence de 5 s"),
		PlayIncident(START + 11 * MINUTE, "cut", "Coupure"),
	],
)
ONGOING = SoundPlay(START + 20 * MINUTE, None, None, None, None, None, [])

type Case = tuple[SoundUsesRepository, Callable[[], None]]
"""L'adaptateur, au sonore SOUND, que citent RELATIONS et qui a joué trois fois ; et de quoi perdre la base."""


def _fill(owner: Connection) -> None:
	owner.execute(
		"INSERT INTO sounds (id, type, location) OVERRIDING SYSTEM VALUE"
		" VALUES (900001, 'file', '/srv/neige.flac'), (900002, 'file', '/srv/pluie.flac')"
	)
	owner.execute(
		"INSERT INTO sequences (id, internal_name, deleted_at) OVERRIDING SYSTEM VALUE"
		" VALUES (900011, 'Habillage', NULL), (900012, 'Ancienne', now())"
	)
	owner.execute(
		"INSERT INTO banks (id, internal_name, mode, min_duration, max_duration, silence_detection, deleted_at)"
		" OVERRIDING SYSTEM VALUE VALUES (900022, 'Titres', 'random', NULL, NULL, false, NULL),"
		" (900021, 'Jingles', 'random', '5 s', '30 s', true, NULL), (900023, 'Ancienne', 'random', NULL, NULL, true, now())"
	)
	owner.execute(
		"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (900031, 'Matinale', 'fallback')"
	)
	owner.execute(
		"INSERT INTO sequence_items (sequence_id, position, sound_id)"
		" VALUES (900011, 1, 900001), (900011, 2, 900002), (900011, 3, 900001), (900012, 1, 900001)"
	)
	owner.execute(
		"INSERT INTO bank_sounds (bank_id, sound_id, position)"
		" VALUES (900021, 900001, 1), (900022, 900001, 1), (900023, 900001, 1)"
	)
	owner.execute("INSERT INTO event_items (event_id, position, sound_id) VALUES (900031, 1, 900001)")
	owner.execute(
		"INSERT INTO bank_directories (bank_id, directory) VALUES (900021, '/srv/titres'), (900021, '/srv/jingles')"
	)
	for play, sequence, bank in ((FIRST, SEQUENCE.identifier, None), (SECOND, None, TITLES.identifier)):
		owner.execute(
			"INSERT INTO airplay (play_id, sound_id, event_id, sequence_id, bank_id, started_at, ended_at, played_duration,"
			" without_incident) VALUES (gen_random_uuid(), 900001, 900031, %s, %s, %s, %s, %s, true)",
			(sequence, bank, play.start, play.end, play.duration),
		)
	owner.execute(
		"INSERT INTO airplay (play_id, sound_id, started_at) VALUES (gen_random_uuid(), 900001, %s)", (ONGOING.start,)
	)
	for level, sound, incident in (
		*(("incident", SOUND, incident) for incident in reversed(SECOND.incidents)),
		("info", SOUND, PlayIncident(START + 10 * MINUTE, "start", "Lancé")),
		("warning", UNUSED, PlayIncident(START + 10 * MINUTE, "other", "Un autre sonore")),
		("warning", SOUND, PlayIncident(START + 15 * MINUTE, "between", "Entre deux passages")),
	):
		owner.execute(
			"INSERT INTO log (logged_at, level, kind, message, sound_id) VALUES (%s, %s, %s, %s, %s)",
			(incident.at, level, incident.kind, incident.message, sound),
		)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		_fill(owner)
		owner.commit()
		yield PostgresSoundUses(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySoundUses()
	repository.related = {SOUND: list(reversed(RELATIONS))}
	repository.directories = {JINGLES.identifier: list(reversed(DIRECTORIES))}
	repository.played = {SOUND: [FIRST, SECOND, ONGOING]}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_what_uses_a_sound_comes_by_kind_then_name(case: Case) -> None:
	uses, _lose = case
	assert (uses.relations(SOUND), uses.relations(900_009)) == (RELATIONS, [])


@pytest.mark.parametrize("removed", RELATIONS, ids=lambda relation: relation.name)
def test_a_sound_leaves_one_list_and_stays_in_the_others(case: Case, removed: Relation) -> None:
	uses, _lose = case
	uses.remove(SOUND, removed.category, removed.identifier)
	assert uses.relations(SOUND) == [relation for relation in RELATIONS if relation != removed]


def test_a_bank_says_its_directories(case: Case) -> None:
	uses, _lose = case
	assert (uses.bank_directories(JINGLES.identifier), uses.bank_directories(TITLES.identifier)) == (DIRECTORIES, [])


def test_the_latest_plays_come_first_with_their_incidents(case: Case) -> None:
	uses, _lose = case
	assert uses.plays(SOUND, 50) == [ONGOING, SECOND, FIRST]
	assert uses.plays(SOUND, 2) == [ONGOING, SECOND]
	assert uses.plays(UNUSED, 50) == []


def test_a_lost_database_is_unreachable(case: Case) -> None:
	uses, lose = case
	lose()
	for operation in (
		lambda: uses.relations(SOUND),
		lambda: uses.remove(SOUND, "bank", TITLES.identifier),
		lambda: uses.bank_directories(TITLES.identifier),
		lambda: uses.plays(SOUND, 1),
	):
		with pytest.raises(Unreachable):
			operation()

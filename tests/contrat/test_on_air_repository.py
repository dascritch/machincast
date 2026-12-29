"""Suite de contrat du port de l'onglet Antenne (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

import uuid
from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from machincast.configuration import Metadata
from machincast.interface.on_air_postgres import PostgresOnAir
from machincast.interface.on_air_repository import OnAirRepository, StoredPlan
from machincast.interface.plays_repository import DisplayedPlay
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.on_air import InMemoryOnAir

SECOND = timedelta(seconds=1)
START = datetime(2026, 10, 16, 18, tzinfo=UTC)
PUBLIC_TEXT = "Radio Tisane"
FILE, WITHOUT_DURATION, STREAM, BANK = 1, 2, 3, 7
OWN = StoredPlan(60 * SECOND, SECOND, None, False, 3 * SECOND, None, True, {"fade_in_point": 1.5}, ["detected_start"])
BANKED = replace(
	OWN,
	silence_detection=True,
	bank_start_rule="default",
	bank_start=2 * SECOND,
	bank_end_rule="forced",
	bank_end=4 * SECOND,
	bank_properties={"fade_in_rule": "force"},
)


def _play(rank: int) -> DisplayedPlay:
	start = START + rank * SECOND
	title = f"Titre {rank}"
	return DisplayedPlay(start, start + SECOND, SECOND, None, title, None, None, None, True, public_text=title)


PLAYS = [_play(rank) for rank in range(4)]

type Case = tuple[OnAirRepository, Callable[[datetime], None], Callable[[], None]]
"""L'adaptateur, aux passages PLAYS et au fichier FILE, seul ou dans la banque BANK ; de quoi noter un lancement de
Machin player, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True
		for play in PLAYS:
			owner.execute(
				"INSERT INTO airplay (play_id, started_at, ended_at, played_duration, title, without_incident)"
				" VALUES (%s, %s, %s, %s, %s, %s)",
				(uuid.uuid4(), play.start, play.end, play.duration, play.title, play.without_incident),
			)
		owner.execute(
			"INSERT INTO sounds (id, type, location, stream_url, duration, detected_start, crossfade_start, audited_at,"
			" audit_threshold, properties, edited_fields) OVERRIDING SYSTEM VALUE VALUES"
			" (%s, 'file', '/srv/neige.flac', NULL, '60 s', '1 s', '3 s', now(), -40, '{\"fade_in_point\": 1.5}',"
			" '{detected_start}'),"
			" (%s, 'file', '/srv/inconnu.flac', NULL, NULL, NULL, NULL, NULL, NULL, '{}', '{}'),"
			" (%s, 'stream', NULL, 'https://radio.example', NULL, NULL, NULL, NULL, NULL, '{}', '{}')",
			(FILE, WITHOUT_DURATION, STREAM),
		)
		owner.execute(
			"INSERT INTO banks (id, internal_name, mode, silence_detection, crossfade_start_rule, crossfade_start,"
			" crossfade_end_rule, crossfade_end, properties) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'Titres', 'random', true, 'default', '2 s', 'forced', '4 s', '{\"fade_in_rule\": \"force\"}')",
			(BANK,),
		)

		def launch(moment: datetime) -> None:
			owner.execute(
				"INSERT INTO log (logged_at, level, kind, message) VALUES (%s, 'info', 'start', 'Machin_player 0.9.4, pid 1')",
				(moment,),
			)

		yield PostgresOnAir(reader, Metadata(hide=False, public_text=PUBLIC_TEXT)), launch, reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryOnAir()
	repository.plays = list(PLAYS)
	repository.plans = {(FILE, None): OWN, (FILE, BANK): BANKED}

	def launch(moment: datetime) -> None:
		repository.launched = moment

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, launch, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_the_latest_plays_come_first_as_many_as_asked(case: Case) -> None:
	on_air, _launch, _lose = case
	assert on_air.latest_plays(10) == list(reversed(PLAYS))
	assert on_air.latest_plays(2) == [PLAYS[3], PLAYS[2]]


def test_no_play_from_before_the_last_launch_of_the_player(case: Case) -> None:
	on_air, launch, _lose = case
	launch(PLAYS[2].start)
	assert on_air.latest_plays(10) == [PLAYS[3], PLAYS[2]]


@pytest.mark.parametrize(("bank", "expected"), [(None, OWN), (BANK, BANKED)], ids=["sans banque", "par une banque"])
def test_a_file_has_its_settings_and_its_bank_s(case: Case, bank: int | None, expected: StoredPlan) -> None:
	on_air, _launch, _lose = case
	assert on_air.stored_plan(FILE, bank) == expected


@pytest.mark.parametrize("sound", [WITHOUT_DURATION, STREAM, 999])
def test_a_stream_or_a_file_without_duration_has_no_plan(case: Case, sound: int) -> None:
	on_air, _launch, _lose = case
	assert on_air.stored_plan(sound, None) is None


def test_a_lost_database_is_unreachable(case: Case) -> None:
	on_air, _launch, lose = case
	lose()
	with pytest.raises(Unreachable):
		on_air.latest_plays(10)
	with pytest.raises(Unreachable):
		on_air.stored_plan(FILE, None)

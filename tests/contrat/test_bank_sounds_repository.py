"""Suite de contrat du port des sonores d'une banque (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from datetime import timedelta

import pytest

from machincast.interface.bank_sounds_postgres import PostgresBankSounds
from machincast.interface.bank_sounds_repository import BankPage, BankSound, BankSoundsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.bank_sounds import InMemoryBankSounds

BANK, OTHER, EMPTY = 900_001, 900_002, 900_003
SNOW = BankSound(900_011, "Les Gaufres", "Neige", timedelta(minutes=3), "/srv/neige.flac", "/srv/neige.flac", "active")
RAIN = BankSound(900_012, None, None, None, "/srv/pluie.flac", "/srv/pluie.flac", "corrupt")
DIRECT = BankSound(900_013, None, "Direct", None, None, "https://flux.exemple", "active")
WIND = BankSound(900_014, None, "Vent", timedelta(minutes=2), "/srv/vent.flac", "/srv/vent.flac", "disabled")
SOUNDS = {sound.identifier: sound for sound in (SNOW, RAIN, DIRECT, WIND) if sound.identifier is not None}
ABSENT = 900_019
PLACES = {900_013: 2, 900_011: 5, 900_012: 7}
"""Les positions de BANK, avec les trous que laisse un retrait."""

type Case = tuple[BankSoundsRepository, Callable[[], None]]
"""L'adaptateur, à la banque BANK, de DIRECT, SNOW et RAIN, dans cet ordre, et à OTHER, de WIND ; et de quoi perdre la
base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.execute(
			"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE"
			" VALUES (900001, 'Titres', 'sequential'), (900002, 'Jingles', 'random'), (900003, 'Vide', 'random')"
		)
		owner.execute(
			"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (900041, 'Direct', 'https://flux.exemple')"
		)
		for identifier, sound in SOUNDS.items():
			owner.execute(
				"INSERT INTO sounds (id, type, feed_id, artist, title, duration, location, state)"
				" OVERRIDING SYSTEM VALUE VALUES (%s, CASE WHEN %s::text IS NULL THEN 'stream' ELSE 'file' END::sound_type,"
				" CASE WHEN %s::text IS NULL THEN 900041 END, %s, %s, %s, %s, %s)",
				(
					identifier,
					sound.file,
					sound.file,
					sound.artist,
					sound.title,
					sound.duration,
					sound.file,
					sound.state,
				),
			)
		for bank, places in ((BANK, PLACES), (OTHER, {WIND.identifier: 1})):
			for sound, place in places.items():
				owner.execute(
					"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)", (bank, sound, place)
				)
		owner.commit()
		yield PostgresBankSounds(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryBankSounds()
	repository.sounds = dict(SOUNDS)
	repository.banks = {BANK: dict(PLACES), OTHER: {900_014: 1}}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def _by_identifier(sounds: list[BankSound]) -> list[BankSound]:
	return sorted(sounds, key=lambda sound: (sound.identifier) or (0))


def test_a_bank_gives_its_sounds_in_order(case: Case) -> None:
	sounds, _lose = case
	assert sounds.page(BANK, 0, None) == BankPage([DIRECT, SNOW, RAIN])
	assert sounds.page(EMPTY, 0, None) == BankPage([])


def test_a_page_says_where_it_stops_and_the_states_that_follow(case: Case) -> None:
	sounds, _lose = case
	assert sounds.page(BANK, 0, 1) == BankPage([DIRECT], 2, {"active": 1, "corrupt": 1})
	assert sounds.page(BANK, 2, 1) == BankPage([SNOW], 5, {"corrupt": 1})
	assert sounds.page(BANK, 5, 1) == BankPage([RAIN])
	assert sounds.page(BANK, 0, 3) == BankPage([DIRECT, SNOW, RAIN])


def test_sounds_are_found_by_identifier_or_by_file(case: Case) -> None:
	sounds, _lose = case
	assert _by_identifier(sounds.by_identifier([900_013, ABSENT, 900_011])) == [SNOW, DIRECT]
	assert _by_identifier(sounds.by_file(["/srv/vent.flac", "/srv/absent.flac", "/srv/pluie.flac"])) == [RAIN, WIND]
	assert sounds.existing([900_013, ABSENT, 900_014]) == {900_013, 900_014}


def test_a_rewritten_list_keeps_adds_moves_and_removes(case: Case) -> None:
	sounds, _lose = case
	assert sounds.locked(BANK) == [900_013, 900_011, 900_012]
	sounds.keep(BANK, [900_012, 900_013, 900_014])
	assert sounds.locked(BANK) == [900_013, 900_012]
	sounds.place(BANK, [900_012, 900_014, 900_013], 0)
	assert sounds.page(BANK, 0, None) == BankPage([RAIN, WIND, DIRECT])
	assert sounds.page(BANK, 1, 1) == BankPage([WIND], 2, {"active": 1})
	assert sounds.locked(OTHER) == [900_014]


def test_a_list_is_written_slice_after_slice(case: Case) -> None:
	sounds, _lose = case
	sounds.place(EMPTY, [900_014, 900_011], 0)
	sounds.place(EMPTY, [900_012], 2)
	assert sounds.locked(EMPTY) == [900_014, 900_011, 900_012]


def test_a_lost_database_is_unreachable(case: Case) -> None:
	sounds, lose = case
	lose()
	for operation in (
		lambda: sounds.page(BANK, 0, None),
		lambda: sounds.by_identifier([900_011]),
		lambda: sounds.by_file(["/srv/neige.flac"]),
		lambda: sounds.locked(BANK),
		lambda: sounds.existing([900_011]),
		lambda: sounds.keep(BANK, []),
		lambda: sounds.place(BANK, [900_011], 0),
	):
		with pytest.raises(Unreachable):
			operation()

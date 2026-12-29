"""Suite de contrat du port des actions sur une sélection (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pytest

from machincast.interface.groups_postgres import PostgresGroups
from machincast.interface.groups_repository import GroupsRepository, Moved
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.groups import InMemoryGroups

SNOW, RAIN, WIND, DIRECT = range(900_001, 900_005)
"""Trois fichiers, et un stream."""
TITLES, JINGLES, EMPTY, ABSENT = range(900_011, 900_015)
NAMES = {TITLES: "Titres", JINGLES: "Jingles", EMPTY: "Vide"}
BANKS = {TITLES: [SNOW, RAIN, DIRECT], JINGLES: [RAIN], EMPTY: []}


@dataclass(frozen=True)
class Case:
	"""L'adaptateur, aux banques de BANKS."""

	groups: GroupsRepository
	banks: Callable[[], dict[int, list[int]]]
	audited: Callable[[], set[int]]
	hiding: Callable[[], dict[int, bool | None]]
	lose: Callable[[], None]


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		owner.execute(
			"INSERT INTO sounds (id, type, location, stream_url) OVERRIDING SYSTEM VALUE VALUES"
			" (900001, 'file', '/srv/neige.flac', NULL), (900002, 'file', '/srv/pluie.flac', NULL),"
			" (900003, 'file', '/srv/vent.flac', NULL), (900004, 'stream', NULL, 'https://flux.exemple')"
		)
		for bank, name in NAMES.items():
			owner.execute(
				"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'random')",
				(bank, name),
			)
			owner.execute(
				"INSERT INTO bank_sounds (bank_id, sound_id, position) SELECT %s, v.id, v.rank"
				" FROM unnest(%s::bigint[]) WITH ORDINALITY AS v (id, rank)",
				(bank, BANKS[bank]),
			)

		def banks() -> dict[int, list[int]]:
			"""Les sonores de chaque banque, dont les positions se suivent sans trou."""
			found: dict[int, list[int]] = {bank: [] for bank in NAMES}
			for bank, sound, position in owner.execute(
				"SELECT bank_id, sound_id, position FROM bank_sounds ORDER BY bank_id, position"
			).fetchall():
				found[bank].append(sound)
				assert position == len(found[bank])
			return found

		def audited() -> set[int]:
			return {sound for (sound,) in owner.execute("SELECT id FROM sounds WHERE audit_requested").fetchall()}

		def hiding() -> dict[int, bool | None]:
			return dict(owner.execute("SELECT id, hide_metadata FROM banks").fetchall())

		yield Case(PostgresGroups(writer), banks, audited, hiding, writer.close)


@pytest.fixture
def memory() -> Case:
	repository = InMemoryGroups()
	repository.names, repository.streams = dict(NAMES), {DIRECT}
	repository.banks = {bank: list(sounds) for bank, sounds in BANKS.items()}
	repository.hiding = dict.fromkeys(NAMES)

	def lose() -> None:
		repository.error = "connexion perdue"

	return Case(repository, lambda: repository.banks, lambda: repository.audited, lambda: repository.hiding, lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_banks_are_found_and_named(case: Case) -> None:
	assert case.groups.banks_of([RAIN, WIND]) == [JINGLES, TITLES]
	assert case.groups.banks_of([WIND]) == []
	assert case.groups.bank_names([EMPTY, ABSENT, JINGLES]) == ["Vide", "Jingles"]


def test_sounds_go_to_the_end_of_banks_once(case: Case) -> None:
	assert case.groups.add([WIND, RAIN, SNOW], [TITLES, JINGLES, EMPTY]) == Moved(3, 3)
	assert case.banks() == {
		TITLES: [SNOW, RAIN, DIRECT, WIND],
		JINGLES: [RAIN, WIND, SNOW],
		EMPTY: [WIND, RAIN, SNOW],
	}
	assert case.groups.add([RAIN], [TITLES, JINGLES]) == Moved(0, 0)


def test_sounds_leave_banks_that_close_up(case: Case) -> None:
	assert case.groups.remove([SNOW, RAIN, WIND], [TITLES, JINGLES, EMPTY]) == Moved(2, 2)
	assert case.banks() == {TITLES: [DIRECT], JINGLES: [], EMPTY: []}
	assert case.groups.remove([WIND], [TITLES]) == Moved(0, 0)


def test_only_files_are_audited(case: Case) -> None:
	assert case.groups.ask_audit([SNOW, DIRECT]) == 1
	assert case.audited() == {SNOW}


def test_the_files_of_banks_are_audited_once(case: Case) -> None:
	assert case.groups.ask_bank_audit([TITLES, JINGLES]) == 2
	assert case.audited() == {SNOW, RAIN}
	assert case.groups.ask_bank_audit([EMPTY]) == 0


@pytest.mark.parametrize("value", [True, False, None])
def test_banks_hide_their_sounds_or_not(case: Case, value: bool | None) -> None:
	case.groups.hide([TITLES, EMPTY], value=not value)
	assert case.groups.hide([TITLES, JINGLES], value=value) == 2
	assert case.hiding() == {TITLES: value, JINGLES: value, EMPTY: not value}


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (
		lambda: case.groups.banks_of([SNOW]),
		lambda: case.groups.bank_names([TITLES]),
		lambda: case.groups.add([SNOW], [EMPTY]),
		lambda: case.groups.remove([SNOW], [TITLES]),
		lambda: case.groups.ask_audit([SNOW]),
		lambda: case.groups.ask_bank_audit([TITLES]),
		lambda: case.groups.hide([TITLES], value=True),
	):
		with pytest.raises(Unreachable):
			operation()

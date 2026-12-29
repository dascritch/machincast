"""Suite de contrat du port de la fiche d'une banque (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import timedelta

import pytest

from machincast.interface.banks_postgres import PostgresBanks
from machincast.interface.banks_repository import BanksRepository, StoredBank
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connect, Connection, as_interface, contract_database
from tests.doubles.banks import InMemoryBanks

BANK, DELETED, ABSENT = 900_001, 900_002, 900_009
STORED = StoredBank("Jingles", None, "random", None, no_repeat=False)
FULL = StoredBank(
	"Titres",
	"Radio Tisane",
	"sequential",
	hides=True,
	no_repeat=True,
	crossfade_start_rule="forced",
	crossfade_start=timedelta(seconds=1.5),
	crossfade_end_rule="default",
	crossfade_end=timedelta(seconds=2),
	min_duration=timedelta(seconds=30),
	max_duration=timedelta(minutes=5),
	silence_detection=True,
	fade_in_rule="force",
	fade_out_rule="forbid",
	directories=["/srv/titres", "/srv/nouveautés"],
)

type Case = tuple[BanksRepository, Callable[[], None]]
"""L'adaptateur, aux banques « Jingles », et « Ancienne », supprimée ; et de quoi perdre la base."""


@pytest.fixture
def connect(request: pytest.FixtureRequest) -> Connect:
	return contract_database(request)


@pytest.fixture
def owner(connect: Connect) -> Iterator[Connection]:
	with connect() as connection:
		connection.autocommit = True
		connection.execute(
			"INSERT INTO banks (id, internal_name, mode, deleted_at) OVERRIDING SYSTEM VALUE"
			" VALUES (900001, 'Jingles', 'random', NULL), (900002, 'Ancienne', 'random', now())"
		)
		yield connection


@pytest.fixture
def postgresql(connect: Connect, owner: Connection) -> Iterator[Case]:
	with as_interface(connect) as writer:
		yield PostgresBanks(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryBanks()
	repository.banks = {BANK: STORED, DELETED: replace(STORED, name="Ancienne")}
	repository.deleted = {DELETED}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def _read(banks: BanksRepository, identifier: int) -> StoredBank:
	"""La banque, ses répertoires dans leur ordre : le port n'en promet aucun."""
	found = banks.bank(identifier)
	assert found is not None
	return replace(found, directories=sorted(found.directories))


def test_a_bank_says_its_fields(case: Case) -> None:
	banks, _lose = case
	assert (banks.bank(BANK), banks.bank(ABSENT)) == (STORED, None)


def test_a_written_bank_is_read_back(case: Case) -> None:
	banks, _lose = case
	expected = replace(FULL, directories=sorted(FULL.directories))
	assert _read(banks, banks.insert(FULL)) == expected
	banks.update(BANK, replace(FULL, name="Titres du soir"))
	assert _read(banks, BANK) == replace(expected, name="Titres du soir")


def test_a_bank_forgets_its_rules_and_its_directories(case: Case) -> None:
	banks, _lose = case
	identifier = banks.insert(FULL)
	plain = replace(STORED, name="Titres")
	banks.update(identifier, plain)
	assert banks.bank(identifier) == plain


def test_a_name_is_taken_by_another_bank_that_is_not_deleted(case: Case) -> None:
	banks, _lose = case
	assert banks.name_taken("Jingles", None)
	assert not banks.name_taken("Jingles", BANK)
	assert not banks.name_taken("Ancienne", None)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	banks, lose = case
	lose()
	for operation in (
		lambda: banks.bank(BANK),
		lambda: banks.name_taken("Jingles", None),
		lambda: banks.insert(FULL),
		lambda: banks.update(BANK, FULL),
	):
		with pytest.raises(Unreachable):
			operation()


def test_the_property_of_a_plugin_stays(postgresql: Case, owner: Connection) -> None:
	banks, _lose = postgresql
	owner.execute("""UPDATE banks SET properties = '{"greffon": {"ton": null}}' WHERE id = %s""", (BANK,))
	banks.update(BANK, FULL)
	banks.update(BANK, STORED)
	assert owner.execute("SELECT properties FROM banks WHERE id = %s", (BANK,)).fetchone() == (
		{"greffon": {"ton": None}},
	)

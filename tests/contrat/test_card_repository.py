"""Suite de contrat du port commun aux fiches (https://github.com/dascritch/machincast/issues/1159), pour des séquences.

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.card_postgres import PostgresCard
from machincast.interface.card_repository import CardRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.card import InMemoryCard

SEQUENCE, DELETED, ABSENT = 900_001, 900_002, 900_003
SOUND, FILE = 900_001, "/srv/neige.flac"
NEW_FILES = ["/srv/pluie.flac", "/srv/vent.flac"]

type Case = tuple[CardRepository, Callable[[], None]]
"""L'adaptateur, aux séquences « Habillage » et « Ancienne », supprimée, et au sonore du fichier FILE ; et de quoi perdre
la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.execute(
			"INSERT INTO sequences (id, internal_name, deleted_at) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'Habillage', NULL), (%s, 'Ancienne', now())",
			(SEQUENCE, DELETED),
		)
		owner.execute(
			"INSERT INTO sounds (id, type, location) OVERRIDING SYSTEM VALUE VALUES (%s, 'file', %s)", (SOUND, FILE)
		)
		owner.commit()
		yield PostgresCard(writer, "sequence"), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryCard()
	repository.names = {SEQUENCE: "Habillage", DELETED: "Ancienne"}
	repository.deleted = {DELETED}
	repository.sounds = {FILE: SOUND}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_deleted_element_still_exists_but_gives_its_name_back(case: Case) -> None:
	card, _lose = case
	assert [card.exists(identifier) for identifier in (SEQUENCE, DELETED, ABSENT)] == [True, True, False]
	assert [card.name_taken(name) for name in ("Habillage", "Ancienne", "Autre")] == [True, False, False]


def test_the_row_of_an_element_names_its_columns(case: Case) -> None:
	card, _lose = case
	row = card.row(SEQUENCE)
	assert (row["id"], row["internal_name"]) == (SEQUENCE, "Habillage")


def test_new_files_become_sounds(case: Case) -> None:
	card, _lose = case
	assert card.sounds_of_files([FILE, *NEW_FILES]) == {FILE: SOUND}
	added = card.add_sounds(NEW_FILES)
	assert list(added) == NEW_FILES
	assert card.sounds_of_files([FILE, *NEW_FILES]) == {FILE: SOUND, **added}


def test_together_an_error_undoes_everything(case: Case) -> None:
	card, _lose = case
	with pytest.raises(ZeroDivisionError), card.together():
		card.add_sounds(NEW_FILES)
		raise ZeroDivisionError
	assert card.sounds_of_files(NEW_FILES) == {}


def test_a_lost_database_is_unreachable(case: Case) -> None:
	card, lose = case
	lose()
	for operation in (
		lambda: card.exists(SEQUENCE),
		lambda: card.name_taken("Habillage"),
		lambda: card.row(SEQUENCE),
		lambda: card.sounds_of_files([FILE]),
		lambda: card.add_sounds(NEW_FILES),
	):
		with pytest.raises(Unreachable):
			operation()
	with pytest.raises(Unreachable), card.together():
		pass

"""Suite de contrat du port de Machin prepare (https://github.com/dascritch/machincast/issues/372).

Une seule suite, jouée sur les deux adaptateurs : le dépôt en mémoire et PostgresRepository, contre le PostgreSQL de
test de la suite (la base `database.test`, vidée et migrée par la fixture `empty_database`). Sans PostgreSQL joignable,
la partie PostgreSQL est ignorée avec un message, jamais en échec.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.prepare.prepare_repository import BankPlan, EventPlan, Plan, PrepareRepository, StreamPlan
from machincast.prepare.scenarios import Bank
from tests.doubles.prepare import InMemoryRepository

Factory = Callable[[], PrepareRepository]

PLAN = Plan(
	(BankPlan("Music", Bank("Music"), "/music"), BankPlan("Announces", Bank("Announces"), None)),
	(
		EventPlan(
			"Thread", "Music thread", "background_programming", False, ("Music", StreamPlan("Feed", "http://a/b"))
		),
		EventPlan("Night", "Night thread", "show", False, ("Music",), night=True),
	),
)


@pytest.fixture
def memory() -> Iterator[PrepareRepository]:
	yield InMemoryRepository()


@pytest.fixture
def postgres(request: pytest.FixtureRequest) -> Iterator[PrepareRepository]:
	"""Le PostgreSQL de test de la machine, par socket Unix ; ignoré, avec un message, quand il n'est pas joignable."""
	try:
		request.getfixturevalue("empty_database")
	except Exception as error:
		pytest.skip(f"PostgreSQL de test injoignable, suite de contrat PostgreSQL ignorée : {error}")
	from dataclasses import replace

	from machincast.prepare.prepare_postgres import PostgresRepository
	from tests.database_fixtures import configuration_test

	configuration = configuration_test()
	database = replace(configuration.database, production=configuration.database.test)
	yield PostgresRepository(replace(configuration, database=database))


@pytest.fixture(params=["memory", "postgres"])
def repository(request: pytest.FixtureRequest) -> PrepareRepository:
	found: PrepareRepository = request.getfixturevalue(request.param)
	return found


def test_une_base_neuve_est_fraiche(repository: PrepareRepository) -> None:
	assert repository.is_fresh()


def test_ce_que_le_plan_cree_rend_la_base_non_fraiche(repository: PrepareRepository) -> None:
	repository.create(PLAN)
	assert not repository.is_fresh()


def test_la_remise_a_neuf_rend_la_base_fraiche(repository: PrepareRepository) -> None:
	repository.create(PLAN)
	repository.start_over()
	assert repository.is_fresh()


def test_sans_sonore_aucun_fichier_actif(repository: PrepareRepository) -> None:
	repository.create(PLAN)
	assert repository.active_files() == []

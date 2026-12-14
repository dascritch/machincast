"""Suite de contrat du dépôt de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Une seule suite, jouée sur les deux adaptateurs : le dépôt en mémoire et PostgresRepository, contre un vrai PostgreSQL
lancé par Testcontainers, avec les migrations et les rôles, et la lecture endossant machincast_player comme en
production. Un poste sans Docker ignore la suite PostgreSQL, avec un message ; jamais un échec.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import psycopg
import pytest

from machincast.database import apply_migrations
from machincast.player.schedule_postgres import PostgresRepository
from machincast.player.schedule_repository import ScheduleRepository
from tests.doubles.schedule import InMemoryRepository

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
ABSENT = 999_999


@dataclass
class Harness:
	"""Un adaptateur, et le moyen de créer les banques qu'il doit lire. La connexion, pour l'adaptateur PostgreSQL."""

	repository: ScheduleRepository
	add_bank: Callable[[str, bool], int]
	connection: psycopg.Connection | None = None


@pytest.fixture
def memory_harness() -> Iterator[Harness]:
	repository = InMemoryRepository()
	identifiers = iter(range(1, 1000))

	def add_bank(name: str, no_repeat: bool) -> int:
		identifier = next(identifiers)
		if no_repeat:
			repository.marked[identifier] = name
		return identifier

	yield Harness(repository=repository, add_bank=add_bank)


@pytest.fixture
def postgres_harness() -> Iterator[Harness]:
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		container = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		container.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host = container.get_container_host_ip()
		port = int(container.get_exposed_port(5432))
		apply_migrations(f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}")
		owner = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE, autocommit=True)
		player = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
		player.execute("SET ROLE machincast_player")
		# Valider le SET ROLE : la connexion de production part inactive, sans transaction ouverte par la fixture.
		player.commit()
		try:

			def add_bank(name: str, no_repeat: bool) -> int:
				row = owner.execute(
					"INSERT INTO banks (internal_name, mode, no_repeat) VALUES (%s, 'random', %s) RETURNING id",
					(name, no_repeat),
				).fetchone()
				assert row is not None
				return int(row[0])

			yield Harness(repository=PostgresRepository(player), add_bank=add_bank, connection=player)
		finally:
			player.close()
			owner.close()
	finally:
		container.stop()


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		return request.getfixturevalue("memory_harness")
	return request.getfixturevalue("postgres_harness")


def test_banque_marquee_rend_son_nom(harness: Harness) -> None:
	bank = harness.add_bank("Accroche", True)

	assert harness.repository.has_no_repeat(bank) == "Accroche"


def test_banque_non_marquee_ne_rend_rien(harness: Harness) -> None:
	bank = harness.add_bank("Musique", False)

	assert harness.repository.has_no_repeat(bank) is None


def test_banque_absente_ne_rend_rien(harness: Harness) -> None:
	assert harness.repository.has_no_repeat(ABSENT) is None


def test_transaction_est_un_contexte_qui_lit_normalement(harness: Harness) -> None:
	bank = harness.add_bank("Accroche", True)

	with harness.repository.transaction():
		assert harness.repository.has_no_repeat(bank) == "Accroche"


def test_evenement_absent_rend_none(harness: Harness) -> None:
	assert harness.repository.event(ABSENT) is None
	assert harness.repository.item(ABSENT) is None


def test_grille_et_empreinte(harness: Harness) -> None:
	assert isinstance(harness.repository.grid(), list)
	assert isinstance(harness.repository.grid_fingerprint(), str)


def test_les_lectures_ne_laissent_aucune_transaction_ouverte(harness: Harness) -> None:
	"""Chaque lecture ferme sa transaction, appelée seule comme dans une transaction de l'appelant : la connexion de la
	diffusion reste inactive, et ce qu'elle écrit ensuite est validé. Le dépôt en mémoire n'a pas de connexion."""
	bank = harness.add_bank("Accroche", False)
	reads: dict[str, Callable[[], object]] = {
		"has_no_repeat": lambda: harness.repository.has_no_repeat(bank),
		"grid": lambda: harness.repository.grid(),
		"event": lambda: harness.repository.event(ABSENT),
		"items": lambda: harness.repository.items(ABSENT),
		"item": lambda: harness.repository.item(ABSENT),
		"grid_fingerprint": lambda: harness.repository.grid_fingerprint(),
		"sequence_name": lambda: harness.repository.sequence_name(ABSENT),
		"sequence_and_bank_names": lambda: harness.repository.sequence_and_bank_names(ABSENT, bank),
		"event_public_name": lambda: harness.repository.event_public_name(ABSENT),
	}

	for name, read in reads.items():
		read()
		if harness.connection is not None:
			assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE, name


def test_empreinte_ne_laisse_aucune_transaction_ouverte(harness: Harness) -> None:
	"""Sans transaction autour de la lecture, la connexion reste « idle in transaction » après l'empreinte, et les
	écritures suivantes ne sont jamais validées. Le dépôt en mémoire n'a pas de connexion : rien à vérifier."""
	harness.repository.grid_fingerprint()

	if harness.connection is not None:
		assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE

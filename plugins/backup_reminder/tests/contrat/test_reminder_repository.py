"""Suite de contrat du port du rappel des sauvegardes (https://github.com/dascritch/machincast/issues/828).

La même suite se joue sur la doublure en mémoire et sur PostgresReminder, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_backup_reminder.reminder import Reminder  # noqa: E402
from machincast_backup_reminder.reminder_postgres import NAME, SCOPE, PostgresReminder  # noqa: E402
from machincast_backup_reminder.reminder_repository import ReminderRepository  # noqa: E402
from reminder_doubles import InMemoryReminder  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared import parameters  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
NEXT_YEAR = datetime(2027, 1, 30, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def server() -> Iterator[tuple[str, int]]:
	"""Un PostgreSQL jetable, aux migrations du cœur : le plugin n'a pas de table."""
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		container = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		container.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host, port = container.get_container_host_ip(), int(container.get_exposed_port(5432))
		url = f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}"
		apply_migrations(url)
		yield host, port
	finally:
		container.stop()


@pytest.fixture
def connection(server: tuple[str, int]) -> Iterator[psycopg.Connection]:
	"""Une connexion dont rien ne reste : chaque test repart d'une base vide."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	yield opened
	opened.rollback()
	opened.close()


@pytest.fixture(params=["memoire", "postgresql"])
def repository(request: pytest.FixtureRequest) -> ReminderRepository:
	if request.param == "memoire":
		return InMemoryReminder()
	connection: psycopg.Connection = request.getfixturevalue("connection")
	connection.execute("SET ROLE machincast_interface")
	return PostgresReminder(connection)


def test_a_l_installation_les_delais_d_origine_sans_silence(repository: ReminderRepository) -> None:
	assert repository.reminder() == Reminder(30, 30)


def test_les_delais_et_le_silence_se_relisent(repository: ReminderRepository) -> None:
	repository.keep(Reminder(60, 45, NEXT_YEAR))

	assert repository.reminder() == Reminder(60, 45, NEXT_YEAR)


def test_un_silence_retire_ne_revient_pas(repository: ReminderRepository) -> None:
	repository.keep(Reminder(60, 45, NEXT_YEAR))
	repository.keep(Reminder(60, 45))

	assert repository.reminder() == Reminder(60, 45)


def test_les_deux_delais_suffisent_a_un_deploiement(connection: psycopg.Connection) -> None:
	parameters.write(connection, (SCOPE, NAME), {"first": 60, "later": 45}, {}, None)

	assert PostgresReminder(connection).reminder() == Reminder(60, 45)


@pytest.mark.parametrize(
	"wrong", [{"first": "bientôt"}, {"first": None}, {"silent_until": "demain"}, {"silent_until": 3}]
)
def test_un_parametre_mal_deploye_rend_les_reglages_d_origine(
	connection: psycopg.Connection, wrong: dict[str, object]
) -> None:
	parameters.write(connection, (SCOPE, NAME), {"first": 60, "later": 45, **wrong}, {}, None)

	assert PostgresReminder(connection).reminder() == Reminder()

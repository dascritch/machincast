"""Suite de contrat du port du station ID régulier (https://github.com/dascritch/machincast/issues/921).

La même suite se joue sur la doublure en mémoire et sur PostgresStation, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_timely_station_id.station_postgres import PostgresStation  # noqa: E402
from machincast_timely_station_id.station_repository import StationRepository  # noqa: E402
from station_doubles import InMemoryStation  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"


@dataclass
class Harness:
	"""Un adaptateur, et de quoi créer un événement et une banque."""

	repository: StationRepository
	add_event: Callable[[], int]
	add_bank: Callable[[str], object]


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


def _inserted(connection: psycopg.Connection, query: str, value: str) -> int:
	row = connection.execute(query + " RETURNING id", (value,)).fetchone()
	assert row is not None
	return int(row[0])


def _add_event(connection: psycopg.Connection, properties: str = "{}") -> int:
	return _inserted(
		connection,
		"INSERT INTO events (internal_name, priority, properties)"
		" VALUES (gen_random_uuid()::text, 'background_programming', %s)",
		properties,
	)


def _add_bank(connection: psycopg.Connection, name: str) -> int:
	return _inserted(connection, "INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", name)


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryStation()
		numbers = iter(range(1, 1000))
		return Harness(stored, lambda: next(numbers), stored.add_bank)
	connection: psycopg.Connection = request.getfixturevalue("connection")
	connection.execute("SET ROLE machincast_interface")
	return Harness(
		PostgresStation(connection), lambda: _add_event(connection), lambda name: _add_bank(connection, name)
	)


def test_un_evenement_n_a_pas_d_abord_le_station_id_regulier(harness: Harness) -> None:
	assert not harness.repository.regular(harness.add_event())


def test_le_choix_d_un_evenement_se_relit_et_se_retire(harness: Harness) -> None:
	event, other = harness.add_event(), harness.add_event()

	harness.repository.write_regular(event, regular=True)
	assert harness.repository.regular(event)
	assert not harness.repository.regular(other)

	harness.repository.write_regular(event, regular=False)
	assert not harness.repository.regular(event)


def test_les_banques_sont_par_nom_sans_tenir_compte_de_la_casse(harness: Harness) -> None:
	assert harness.repository.bank_names() == []
	for name in ("station ID", "Saison", "Archives"):
		harness.add_bank(name)

	assert harness.repository.bank_names() == ["Archives", "Saison", "station ID"]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_choisir_ou_retirer_garde_les_autres_proprietes(connection: psycopg.Connection) -> None:
	event = _add_event(connection, '{"autre": 1}')
	repository = PostgresStation(connection)

	def properties() -> object:
		row = connection.execute("SELECT properties FROM events WHERE id = %s", (event,)).fetchone()
		assert row is not None
		return row[0]

	repository.write_regular(event, regular=True)
	assert properties() == {"autre": 1, "timely_station_id": True}

	repository.write_regular(event, regular=False)
	assert properties() == {"autre": 1}


def test_une_banque_supprimee_n_est_ni_proposee_ni_trouvee(connection: psycopg.Connection) -> None:
	deleted, kept = _add_bank(connection, "Ancienne"), _add_bank(connection, "Station ID")
	connection.execute("UPDATE banks SET deleted_at = now() WHERE id = %s", (deleted,))
	repository = PostgresStation(connection)

	assert repository.bank_names() == ["Station ID"]
	assert repository.banks(("Station ID", "Ancienne", "Inconnue")) == {"Station ID": kept}


def test_l_antenne_lit_le_choix_et_les_banques(connection: psycopg.Connection) -> None:
	event = _add_event(connection, '{"timely_station_id": true}')
	bank = _add_bank(connection, "Station ID")
	connection.execute("SET ROLE machincast_player")
	repository = PostgresStation(connection)

	assert repository.regular(event)
	assert repository.banks(("Station ID",)) == {"Station ID": bank}

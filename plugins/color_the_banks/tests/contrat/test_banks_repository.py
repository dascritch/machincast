"""Suite de contrat du port des couleurs des banques (https://github.com/dascritch/machincast/issues/1312).

La même suite se joue sur la doublure en mémoire et sur PostgresColours, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import sys
from collections.abc import Callable, Iterator
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from colour_doubles import InMemoryColours  # noqa: E402
from machincast_color_the_banks.banks_postgres import PostgresColours  # noqa: E402
from machincast_color_the_banks.banks_repository import ColoursRepository  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"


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


type Harness = tuple[ColoursRepository, Callable[[str], int], Callable[[int], object]]
"""Le dépôt, de quoi créer une banque, et de quoi la supprimer."""


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		memory = InMemoryColours()
		return memory, memory.add_bank, memory.delete_bank
	connection: psycopg.Connection = request.getfixturevalue("connection")
	connection.execute("SET ROLE machincast_interface")

	def add(name: str) -> int:
		found = connection.execute(
			"INSERT INTO banks (internal_name, mode, properties) VALUES (%s, 'random', '{\"autre\": 1}') RETURNING id",
			(name,),
		).fetchone()
		assert found is not None
		return int(found[0])

	def delete(bank: int) -> object:
		return connection.execute("UPDATE banks SET deleted_at = now() WHERE id = %s", (bank,))

	return PostgresColours(connection), add, delete


def test_la_couleur_d_une_banque_se_relit_et_se_retire(harness: Harness) -> None:
	repository, add, _delete = harness
	jingles, discs = add("Jingles"), add("Disques")
	assert (repository.colours(), repository.colour(jingles)) == ({}, None)

	repository.write_colour(jingles, "#2040c0")
	repository.write_colour(discs, "#ffffff")
	repository.write_colour(discs, "#80c020")
	assert repository.colours() == {"Jingles": "#2040c0", "Disques": "#80c020"}
	assert repository.colour(jingles) == "#2040c0"

	repository.write_colour(jingles, None)
	assert (repository.colours(), repository.colour(jingles)) == ({"Disques": "#80c020"}, None)


def test_une_banque_supprimee_ne_donne_plus_sa_couleur_a_son_nom(harness: Harness) -> None:
	repository, add, delete = harness
	former = add("Jingles")
	repository.write_colour(former, "#2040c0")
	delete(former)

	assert repository.colours() == {}
	repository.write_colour(add("Jingles"), "#80c020")
	assert repository.colours() == {"Jingles": "#80c020"}


def test_une_banque_inconnue_n_a_pas_de_couleur(harness: Harness) -> None:
	repository, _add, _delete = harness

	assert repository.colour(999_999) is None


def test_la_frise_se_colore_si_on_le_demande(harness: Harness) -> None:
	repository, _add, _delete = harness
	assert repository.on_timeline() is False

	repository.colour_timeline(on=True)
	assert repository.on_timeline() is True
	repository.colour_timeline(on=False)
	assert repository.on_timeline() is False


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_les_proprietes_des_autres_plugins_restent(connection: psycopg.Connection) -> None:
	found = connection.execute(
		"INSERT INTO banks (internal_name, mode, properties) VALUES ('Jingles', 'random', '{\"autre\": 1}') RETURNING id"
	).fetchone()
	assert found is not None
	repository = PostgresColours(connection)

	repository.write_colour(found[0], "#2040c0")
	repository.write_colour(found[0], None)

	assert connection.execute("SELECT properties FROM banks").fetchall() == [({"autre": 1},)]

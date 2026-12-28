"""Suite de contrat du port des genres (https://github.com/dascritch/machincast/issues/913).

La même suite se joue sur la doublure en mémoire et sur PostgresGenres, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur et du plugin, au rôle de Machin interface. Un poste sans Docker ignore la
moitié PostgreSQL, avec un message.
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

from genre_doubles import GENRES, PRIORITIES, InMemoryGenres  # noqa: E402
from machincast_color_the_shows.genres_postgres import PostgresGenres  # noqa: E402
from machincast_color_the_shows.genres_repository import GenresRepository  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.plugins import schema  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
READERS = ("machincast_webserver", "machincast_cast")
"""Les rôles qui lisent les couleurs sans les régler."""


@dataclass
class Harness:
	"""Un adaptateur, et le moyen de créer les événements dont il range le genre."""

	repository: GenresRepository
	add_event: Callable[[str], int]


@pytest.fixture(scope="module")
def server() -> Iterator[tuple[str, int]]:
	"""Un PostgreSQL jetable, aux migrations du cœur et du plugin."""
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
		schema.apply(url, PLUGIN)
		yield host, port
	finally:
		container.stop()


@pytest.fixture
def connection(server: tuple[str, int]) -> Iterator[psycopg.Connection]:
	"""Une connexion dont rien ne reste : chaque test repart des valeurs de l'installation."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	yield opened
	opened.rollback()
	opened.close()


def _add_event(connection: psycopg.Connection, name: str) -> int:
	row = connection.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, properties)"
		" VALUES (%s, 'show', '2026-11-23 10:00+01', '2026-11-23 11:00+01', '{\"autre\": 1}') RETURNING id",
		(name,),
	).fetchone()
	assert row is not None
	return int(row[0])


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		numbers = iter(range(1, 1000))
		return Harness(InMemoryGenres(), lambda _name: next(numbers))
	connection: psycopg.Connection = request.getfixturevalue("connection")

	def add_event(name: str) -> int:
		connection.execute("RESET ROLE")
		identifier = _add_event(connection, name)
		connection.execute("SET ROLE machincast_interface")
		return identifier

	connection.execute("SET ROLE machincast_interface")
	return Harness(PostgresGenres(connection), add_event)


def _by_name(repository: GenresRepository) -> dict[str, int]:
	return {name: identifier for identifier, name, _colour in repository.genres()}


def test_a_l_installation_les_genres_par_nom_et_les_couleurs_des_priorites(harness: Harness) -> None:
	found = [(name, colour) for _identifier, name, colour in harness.repository.genres()]

	assert found == sorted(GENRES.values())
	assert harness.repository.priorities() == PRIORITIES


def test_un_evenement_sans_genre_n_en_a_aucun(harness: Harness) -> None:
	event = harness.add_event("Le débat")

	assert harness.repository.event_genre(event) is None
	assert harness.repository.event_genres() == {}


def test_un_genre_ecrit_se_relit_et_se_remplace(harness: Harness) -> None:
	event, other = harness.add_event("Jazz à FIP"), harness.add_event("Le débat")
	genres = _by_name(harness.repository)

	harness.repository.write_genre(event, genres["talk"])
	harness.repository.write_genre(event, genres["jazz"])

	assert harness.repository.event_genre(event) == genres["jazz"]
	assert harness.repository.event_genre(other) is None
	assert harness.repository.event_genres() == {event: genres["jazz"]}


def test_ecrire_aucun_genre_le_retire(harness: Harness) -> None:
	event = harness.add_event("Jazz à FIP")
	harness.repository.write_genre(event, _by_name(harness.repository)["jazz"])

	harness.repository.write_genre(event, None)

	assert harness.repository.event_genre(event) is None
	assert harness.repository.event_genres() == {}


def test_enregistrer_ajoute_renomme_et_retire_des_genres(harness: Harness) -> None:
	genres = _by_name(harness.repository)
	kept = [(genres["talk"], "Parole", "#000001"), (None, "rock", "#000002")]

	harness.repository.save(kept, {})

	found = harness.repository.genres()
	assert [(name, colour) for _identifier, name, colour in found] == [("Parole", "#000001"), ("rock", "#000002")]
	assert found[0][0] == genres["talk"]
	assert found[1][0] not in genres.values()


def test_un_genre_retire_quitte_les_evenements_qui_l_avaient(harness: Harness) -> None:
	jazz, talk = harness.add_event("Jazz à FIP"), harness.add_event("Le débat")
	genres = _by_name(harness.repository)
	harness.repository.write_genre(jazz, genres["jazz"])
	harness.repository.write_genre(talk, genres["talk"])

	harness.repository.save([(genres["talk"], "talk", "#f2c14e")], {})

	assert harness.repository.event_genres() == {talk: genres["talk"]}


def test_deux_genres_echangent_leurs_noms(harness: Harness) -> None:
	genres = _by_name(harness.repository)
	kept = [(genres["jazz"], "metal", "#5b8def"), (genres["metal"], "jazz", "#3d3d3d")]

	harness.repository.save(kept, {})

	assert _by_name(harness.repository) == {"jazz": genres["metal"], "metal": genres["jazz"]}


def test_seules_les_couleurs_de_priorite_donnees_changent(harness: Harness) -> None:
	harness.repository.save([], {"show": "#00aa00"})

	assert harness.repository.priorities() == {**PRIORITIES, "show": "#00aa00"}


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_ecrire_ou_retirer_un_genre_garde_les_autres_proprietes(connection: psycopg.Connection) -> None:
	event = _add_event(connection, "Jazz à FIP")
	repository = PostgresGenres(connection)

	def properties() -> object:
		row = connection.execute("SELECT properties FROM events WHERE id = %s", (event,)).fetchone()
		assert row is not None
		return row[0]

	repository.write_genre(event, 2)
	assert properties() == {"autre": 1, "color_the_shows": {"genre": 2}}

	repository.write_genre(event, None)
	assert properties() == {"autre": 1}


@pytest.mark.parametrize("role", READERS)
def test_l_intranet_et_l_antenne_lisent_sans_pouvoir_regler(connection: psycopg.Connection, role: str) -> None:
	connection.execute(f"SET ROLE {role}")
	repository = PostgresGenres(connection)

	assert (len(repository.genres()), repository.event_genres()) == (len(GENRES), {})
	with pytest.raises(psycopg.errors.InsufficientPrivilege):
		repository.save([], {})


def test_machin_player_que_le_plugin_a_quitte_n_a_plus_aucun_droit(connection: psycopg.Connection) -> None:
	"""https://github.com/dascritch/machincast/issues/1124 : ses migrations les donnaient, puis les retirent."""
	connection.execute("SET ROLE machincast_player")

	with pytest.raises(psycopg.errors.InsufficientPrivilege):
		PostgresGenres(connection).genres()

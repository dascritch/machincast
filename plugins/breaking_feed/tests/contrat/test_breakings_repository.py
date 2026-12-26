"""Suite de contrat du port de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/910).

La même suite se joue sur la doublure en mémoire et sur PostgresBreakings, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur et du plugin, au rôle de Machin interface. Un poste sans Docker ignore la
moitié PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from breaking_doubles import Base, InMemoryBreakings, Scene, Stored, Stream  # noqa: E402
from machincast_breaking_feed.breaking import Breaking, Feed  # noqa: E402
from machincast_breaking_feed.breakings_postgres import PostgresBreakings  # noqa: E402
from machincast_breaking_feed.breakings_repository import BreakingsRepository  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.plugins import schema  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
NOON = datetime(2026, 12, 2, 12, tzinfo=UTC)
SHOW = Stored(0, "Journal", None, "show", NOON, NOON + timedelta(hours=1), (), {})
SATELLITE = Feed(0, "Satellite", "https://flux.exemple/satellite", 2.5)
MARK = {"breaking_feed": {"feed": 1}}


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
def base(server: tuple[str, int]) -> Iterator[Base]:
	"""Une base dont rien ne reste : chaque test repart d'une base vide."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	opened.execute("SET ROLE machincast_interface")
	yield Base(opened)
	opened.rollback()
	opened.close()


Harness = tuple[BreakingsRepository, Scene]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryBreakings()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresBreakings(base.connection), base


def _feed(scene: Scene, feed: Feed = SATELLITE) -> Feed:
	return replace(feed, id=scene.add_feed(feed))


def test_les_feeds_se_lisent_par_nom(harness: Harness) -> None:
	repository, scene = harness
	assert repository.feeds() == []
	satellite = _feed(scene)
	studio = _feed(scene, Feed(0, "Micro studio", "input:micro", 10.0))

	assert repository.feeds() == [studio, satellite]


def test_la_grille_n_a_pas_les_evenements_supprimes(harness: Harness) -> None:
	repository, scene = harness
	show = scene.add_event(SHOW)
	repository.mark_deleted(scene.add_event(replace(SHOW, name="Alerte", priority="breaking", properties=MARK)))

	assert [(event.id, event.name, event.start) for event in repository.grid()] == [(show, "Journal", NOON)]


def test_le_stream_d_un_feed_est_le_plus_ancien_des_siens_en_service(harness: Harness) -> None:
	repository, scene = harness
	other, feed = _feed(scene, replace(SATELLITE, name="Autre", address="https://flux.exemple/autre")), _feed(scene)
	scene.add_stream(Stream(0, "Autre", other.id))
	scene.add_stream(Stream(0, "Inactif", feed.id, "disabled"))
	scene.add_stream(Stream(0, "Supprimé", feed.id, deleted=True))
	oldest = scene.add_stream(Stream(0, "Relais", feed.id))
	scene.add_stream(Stream(0, "Relais bis", feed.id))

	assert repository.stream_of(feed) == oldest
	assert len(scene.streams()) == 5


def test_un_feed_sans_stream_en_recoit_un_seul_titre_de_son_nom(harness: Harness) -> None:
	repository, scene = harness
	feed = _feed(scene)

	created = repository.stream_of(feed)

	assert repository.stream_of(feed) == created
	assert scene.streams() == [Stream(created, "Satellite", feed.id, "active")]


@pytest.mark.parametrize("public_name", ["Édition spéciale", None])
@pytest.mark.parametrize("end", [NOON + timedelta(hours=1), None])
def test_un_imprevu_joue_le_stream_du_feed_et_porte_la_marque_du_plugin(
	harness: Harness, public_name: str | None, end: datetime | None
) -> None:
	repository, scene = harness
	feed = _feed(scene)

	repository.create(Breaking("Breaking feed", public_name, NOON, end, feed))

	(found,) = scene.events()
	properties = {"breaking_feed": {"feed": feed.id}}
	assert found == Stored(found.id, "Breaking feed", public_name, "breaking", NOON, end, ("Satellite",), properties)
	assert [stream.feed for stream in scene.streams()] == [feed.id]


def test_un_nom_est_pris_par_un_evenement_non_supprime(harness: Harness) -> None:
	repository, scene = harness
	event = scene.add_event(replace(SHOW, name="Alerte", priority="breaking", properties=MARK))
	assert (repository.name_taken("Alerte"), repository.name_taken("Autre")) == (True, False)

	repository.mark_deleted(event)

	assert not repository.name_taken("Alerte")


def test_seul_un_imprevu_du_plugin_se_marque_supprime(harness: Harness) -> None:
	repository, scene = harness
	card = scene.add_event(replace(SHOW, name="Alerte", priority="breaking"))
	show = scene.add_event(replace(SHOW, properties=MARK))
	ended = scene.add_event(replace(SHOW, name="Breaking feed", priority="breaking", properties=MARK))

	for event in (card, show, ended, 999_999):
		repository.mark_deleted(event)

	assert [(event.name, event.deleted) for event in scene.events()] == [
		("Alerte", False),
		("Journal", False),
		("Breaking feed", True),
	]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_machin_player_marque_supprime_et_n_ecrit_rien_d_autre(base: Base) -> None:
	event = base.add_event(replace(SHOW, priority="breaking", properties=MARK))
	base.connection.execute("SET ROLE machincast_player")

	PostgresBreakings(base.connection).mark_deleted(event)

	assert [found.deleted for found in base.events()] == [True]
	with pytest.raises(psycopg.errors.InsufficientPrivilege):
		base.connection.execute("UPDATE events SET internal_name = 'autre' WHERE id = %s", (event,))


def test_un_evenement_deja_supprime_garde_sa_date(base: Base) -> None:
	event = base.add_event(replace(SHOW, priority="breaking", properties=MARK))
	base.connection.execute("UPDATE events SET deleted_at = %s WHERE id = %s", (NOON, event))

	PostgresBreakings(base.connection).mark_deleted(event)

	assert base.connection.execute("SELECT deleted_at FROM events WHERE id = %s", (event,)).fetchone() == (NOON,)

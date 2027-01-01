"""Suite de contrat du port du calendrier (https://github.com/dascritch/machincast/issues/911).

La même suite se joue sur la doublure en mémoire et sur PostgresPlanning, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from calendar_doubles import Base, InMemoryPlanning, Scene  # noqa: E402
from machincast_calendar.planning_postgres import PostgresPlanning  # noqa: E402
from machincast_calendar.planning_repository import PlanningRepository  # noqa: E402
from machincast_calendar.settings import Kept  # noqa: E402

from machincast import plugins  # noqa: E402
from machincast.database import apply_migrations  # noqa: E402
from machincast.shared.grid import NEVER, Event, Priority  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
MONDAY = datetime(2026, 11, 30, 7, tzinfo=UTC)
SHOW = Event(0, "Matinale", Priority.SHOW, MONDAY, MONDAY + timedelta(hours=2), frozenset({0}), NEVER)
SPECIAL = replace(SHOW, name="Concert", priority=Priority.SPECIAL, days=frozenset())
DELETED = replace(SPECIAL, name="Ancienne", deleted_at=MONDAY + timedelta(hours=1))
FALLBACK = Event(0, "Panne", Priority.FALLBACK, None, None, frozenset(), NEVER)
WEEK = [date(2001, 1, 1) + timedelta(days=offset) for offset in range(7)]
OTHERS = Kept(
	layout="day",
	names="internal",
	cancelled=True,
	reruns=False,
	colours=False,
	format="csv",
	days=14,
	metadata=("podcast",),
	details=True,
)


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
def base(server: tuple[str, int]) -> Iterator[Base]:
	"""Une base dont rien ne reste : chaque test repart d'une base vide."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	opened.execute("SET ROLE machincast_interface")
	yield Base(opened)
	opened.rollback()
	opened.close()


Harness = tuple[PlanningRepository, Scene]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryPlanning()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresPlanning(base.connection), base


def test_la_grille_a_les_evenements_supprimes_et_les_sessions_sautees_sans_les_secours(harness: Harness) -> None:
	repository, scene = harness
	show, special, deleted = scene.add(SHOW), scene.add(SPECIAL), scene.add(DELETED)
	scene.add(FALLBACK)
	scene.skip("Matinale", date(2026, 12, 7))

	found = {event.id: event for event in repository.grid_with_deleted()}

	assert sorted(found) == [show, special, deleted]
	assert (found[show].name, found[show].start, found[show].days) == ("Matinale", MONDAY, frozenset({0}))
	assert found[show].skipped_list == {date(2026, 12, 7)}
	assert (found[deleted].deleted_at, found[special].deleted_at) == (DELETED.deleted_at, None)


def test_chaque_evenement_a_son_nom_public_ou_aucun(harness: Harness) -> None:
	repository, scene = harness
	show, deleted = scene.add(SHOW, "La matinale"), scene.add(DELETED, "L'ancienne")
	special = scene.add(SPECIAL)

	assert repository.public_names() == {show: "La matinale", deleted: "L'ancienne", special: None}


def test_un_format_ne_nomme_pas_une_emission(harness: Harness) -> None:
	"""https://github.com/dascritch/machincast/issues/170 : la grille garde son nom interne."""
	repository, scene = harness
	show = scene.add(SHOW, "La matinale : {titre}")

	assert repository.public_names() == {show: None}


def test_sans_reglages_gardes_ce_sont_ceux_par_defaut(harness: Harness) -> None:
	repository, _scene = harness

	assert repository.kept() == Kept()


@pytest.mark.parametrize("kept", [OTHERS, Kept(keep=False)])
def test_les_reglages_gardes_remplacent_les_precedents(harness: Harness, kept: Kept) -> None:
	repository, _scene = harness
	repository.keep(Kept(format="html"))

	repository.keep(kept)

	assert repository.kept() == kept


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_la_semaine_type_a_les_recurrents_avec_ce_qu_en_disent_les_plugins(
	base: Base, monkeypatch: pytest.MonkeyPatch
) -> None:
	pytest.importorskip(
		"PySide6", reason="la semaine type est celle de l'interface, qui importe Qt", exc_type=ImportError
	)
	show = base.add(SHOW, "La matinale")
	base.add(SPECIAL)

	from machincast.interface.lists import EventNote

	monkeypatch.setattr(plugins, "_active", plugins.Loaded())
	note = {show: EventNote(rhythm="semaine paire", share=0.5)}
	plugins.active().points.subscribe("alternation", "interface.events_list", lambda _data: note)

	(block,) = PostgresPlanning(base.connection).typical_week(WEEK)

	assert (block.event.id, block.public_name, block.share) == (show, "La matinale", 0.5)
	assert (block.start.date(), block.end - block.start) == (WEEK[0], timedelta(hours=2))
	assert block.rhythm == "semaine paire"


def test_les_reglages_sont_un_parametre_du_plugin_sans_secret(base: Base) -> None:
	PostgresPlanning(base.connection).keep(Kept(keep=False))

	rows = base.connection.execute("SELECT scope, name, public FROM parameters").fetchall()
	assert rows == [("calendar", "export", {"keep": False})]

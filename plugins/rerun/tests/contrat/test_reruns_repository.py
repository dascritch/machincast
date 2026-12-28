"""Suite de contrat du port des rediffusions (https://github.com/dascritch/machincast/issues/917).

La même suite se joue sur la doublure en mémoire et sur PostgresReruns, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import json
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Protocol

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_rerun.replay import Planned, Rerun  # noqa: E402
from machincast_rerun.reruns_postgres import PostgresReruns  # noqa: E402
from machincast_rerun.reruns_repository import RerunsRepository  # noqa: E402
from rerun_doubles import InMemoryReruns  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared.grid import DAYS, NEVER, Event, Priority  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
MONDAY = datetime(2026, 11, 30, 7, tzinfo=UTC)
SHOW = Event(0, "Matinale", Priority.SHOW, MONDAY, MONDAY + timedelta(hours=2), frozenset({0}), NEVER)
FALLBACK = Event(0, "Panne", Priority.FALLBACK, None, None, frozenset(), NEVER)


class Maker(Protocol):
	"""De quoi créer les événements que lit le port."""

	def add(self, event: Event) -> int: ...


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


class Base:
	"""Les mêmes créations, en base."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection

	def add(self, event: Event) -> int:
		row = self.connection.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days, properties)"
			" VALUES (%s, %s, %s, %s, %s::weekday[], %s::jsonb) RETURNING id",
			(
				event.name,
				str(event.priority),
				event.start,
				event.end,
				[DAYS[day] for day in event.days],
				json.dumps(dict(event.properties), default=dict),
			),
		).fetchone()
		assert row is not None
		return int(row[0])


@pytest.fixture
def base(connection: psycopg.Connection) -> Base:
	connection.execute("SET ROLE machincast_interface")
	return Base(connection)


Harness = tuple[RerunsRepository, Maker]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryReruns()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresReruns(base.connection), base


def _planned(source: int, name: str = "Matinale ® J+1", offset: int = 1) -> Planned:
	start = MONDAY + timedelta(days=offset, hours=13)
	return Planned(
		name, Priority.SHOW, start, start + timedelta(hours=2), frozenset({1, 3}), Rerun(source, offset, sounds=False)
	)


def _event(repository: RerunsRepository, identifier: int) -> Event:
	found = repository.event(identifier)
	assert found is not None
	return found


def test_un_evenement_se_lit_tel_qu_enregistre(harness: Harness) -> None:
	repository, maker = harness
	show = maker.add(SHOW)

	assert replace(_event(repository, show), id=0, modified_at=NEVER) == SHOW
	assert repository.event(999_999) is None


def test_une_rediffusion_creee_est_un_evenement(harness: Harness) -> None:
	repository, maker = harness
	source = maker.add(SHOW)
	planned = _planned(source)

	found = _event(repository, repository.create(planned))

	assert (found.name, found.priority, found.start, found.end, found.days) == (
		planned.name,
		planned.priority,
		planned.start,
		planned.end,
		planned.days,
	)
	assert dict(found.properties) == {"rerun": {"source": source, "offset": 1, "sounds": False}}


def test_une_rediffusion_mise_a_jour_garde_ses_autres_proprietes(harness: Harness) -> None:
	repository, maker = harness
	source = maker.add(SHOW)
	rerun = maker.add(replace(SHOW, name="Matinale bis", properties={"autre": 1}))

	repository.update(rerun, replace(_planned(source, "Matinale ® J+2", 2), days=frozenset()))

	found = _event(repository, rerun)
	assert (found.name, found.start, found.days) == (
		"Matinale ® J+2",
		MONDAY + timedelta(days=2, hours=13),
		frozenset(),
	)
	assert dict(found.properties) == {"autre": 1, "rerun": {"source": source, "offset": 2, "sounds": False}}


def test_les_rediffusions_d_un_evenement_sont_les_siennes_non_supprimees(harness: Harness) -> None:
	repository, maker = harness
	source, other = maker.add(SHOW), maker.add(replace(SHOW, name="Journal"))
	first = repository.create(_planned(source, "a"))
	repository.create(_planned(other, "b"))
	second, gone = repository.create(_planned(source, "c")), repository.create(_planned(source, "d"))
	invalid = maker.add(replace(SHOW, name="e", properties={"rerun": {"source": source, "offset": 99}}))
	repository.delete(gone, MONDAY)

	assert [event.id for event in repository.reruns(source)] == [first, second, invalid]
	assert repository.reruns(first) == []


def test_toutes_les_rediffusions_valides_avec_le_nom_de_leur_source(harness: Harness) -> None:
	repository, maker = harness
	source = maker.add(SHOW)
	rerun, orphan = repository.create(_planned(source, "a")), repository.create(_planned(999_999, "b"))
	repository.delete(repository.create(_planned(source, "c")), MONDAY)
	maker.add(replace(SHOW, name="d", properties={"rerun": {"source": source, "offset": 99}}))

	assert repository.all_reruns() == [
		(rerun, Rerun(source, 1, sounds=False), "Matinale"),
		(orphan, Rerun(999_999, 1, sounds=False), None),
	]


def test_un_nom_est_pris_par_un_autre_evenement_non_supprime(harness: Harness) -> None:
	repository, maker = harness
	source = maker.add(SHOW)
	rerun = repository.create(_planned(source, "a"))

	assert (repository.name_taken("a", None), repository.name_taken("a", source)) == (True, True)
	assert (repository.name_taken("a", rerun), repository.name_taken("b", None)) == (False, False)

	repository.delete(rerun, MONDAY)
	assert not repository.name_taken("a", None)


def test_une_rediffusion_supprimee_l_est_a_cet_instant_et_quitte_la_grille(harness: Harness) -> None:
	repository, maker = harness
	source = maker.add(SHOW)
	maker.add(FALLBACK)
	rerun = repository.create(_planned(source))
	assert [event.id for event in repository.grid()] == [source, rerun]

	repository.delete(rerun, MONDAY)

	assert _event(repository, rerun).deleted_at == MONDAY
	assert [event.id for event in repository.grid()] == [source]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_une_rediffusion_n_a_ni_nom_public_ni_liste(base: Base) -> None:
	rerun = PostgresReruns(base.connection).create(_planned(base.add(SHOW)))

	row = base.connection.execute(
		"SELECT public_name, (SELECT count(*) FROM event_items WHERE event_id = e.id) FROM events e WHERE id = %s",
		(rerun,),
	).fetchone()
	assert row == (None, 0)

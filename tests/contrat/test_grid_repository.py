"""Suite de contrat du dépôt de la grille (https://github.com/dascritch/machincast/issues/1014).

Une seule suite, jouée sur les deux adaptateurs : la doublure en mémoire et PostgresGrid, contre la base de test du poste,
ou, sans elle, contre un PostgreSQL lancé par Testcontainers. Un poste sans l'une ni l'autre ignore la partie
PostgreSQL, avec un message ; jamais un échec.
"""

import json
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, timedelta
from functools import partial
from typing import Any

import psycopg
import pytest

from machincast.database import apply_migrations
from machincast.plugins.points import Points
from machincast.shared.grid import NEVER, SUBSTITUTIONS, Event, Priority, Substitution, active_event, plan
from machincast.shared.grid_postgres import PostgresGrid
from machincast.shared.grid_repository import GridRepository
from tests.doubles.grid import InMemoryGrid

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat_grid"
ABSENT = 999_999
MONDAY = datetime(2026, 10, 12, 8, tzinfo=UTC)
HOUR = timedelta(hours=1)

FEED = Event(1, "Fil", Priority.BACKGROUND_PROGRAMMING, None, None, frozenset(), NEVER)
SLOT = Event(
	2,
	"Créneau",
	Priority.SHOW,
	MONDAY,
	MONDAY + HOUR,
	frozenset({0}),
	NEVER,
	properties={"plays": 3},
	end_of_list="replay",
)
SHOW = Event(3, "Émission", Priority.SHOW, MONDAY, MONDAY + HOUR, frozenset({0}), NEVER)
SPECIAL = Event(4, "Spécial", Priority.SPECIAL, MONDAY + 4 * HOUR, MONDAY + 5 * HOUR, frozenset(), NEVER)
DELETED = replace(SPECIAL, id=5, name="Supprimé", deleted_at=MONDAY + timedelta(days=30))
FALLBACK = Event(6, "Secours", Priority.FALLBACK, None, None, frozenset(), NEVER)
SKIPPED = replace(SLOT, id=7, name="Sauté", properties={}, skipped_list=frozenset({MONDAY.date()}))
EVENTS = (FEED, SLOT, SHOW, SPECIAL, DELETED, FALLBACK)


def _hidden(event: Event) -> frozenset[int]:
	chosen = event.properties.get("plays")
	if isinstance(chosen, int):
		return frozenset({chosen})
	return frozenset()


def _playing(event: Event, _day: date) -> int | None:
	return next(iter(_hidden(event)), None)


def _occurs(event: Event, day: date) -> bool | None:
	"""Le créneau saute le 19 octobre 2026."""
	if event.name == SLOT.name:
		return day != date(2026, 10, 19)
	return None


ALTERNATION = Substitution(_hidden, _playing, _occurs)
"""Un plugin qui fait jouer un événement par un autre, et l'espace, d'après ses seules propriétés."""

Connect = Callable[[], psycopg.Connection[Any]]
Build = Callable[[Sequence[Event], Sequence[Substitution]], GridRepository]


@dataclass
class Server:
	"""Une base vide, et la connexion qui la lit au rôle de la diffusion."""

	owner: psycopg.Connection[Any]
	reader: psycopg.Connection[Any]


@pytest.fixture(scope="module")
def container() -> Iterator[Connect]:
	"""Un PostgreSQL jetable, aux migrations passées ; ignoré sans Docker."""
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		server = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		server.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host, port = server.get_container_host_ip(), int(server.get_exposed_port(5432))
		apply_migrations(f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}")
		yield partial(psycopg.connect, host=host, port=port, user="test", password="test", dbname=DATABASE)
	finally:
		server.stop()


@pytest.fixture
def connect(request: pytest.FixtureRequest) -> Connect:
	"""Ouvre une connexion à une base sans événement."""
	try:
		request.getfixturevalue("empty_database")
	except pytest.FixtureLookupError:
		opened: Connect = request.getfixturevalue("container")
		with opened() as connection:
			connection.execute("DELETE FROM events")
		return opened
	from tests.database_fixtures import sample_database_parameters

	socket, database = sample_database_parameters()
	return partial(psycopg.connect, host=str(socket), dbname=database)


@pytest.fixture
def server(connect: Connect) -> Iterator[Server]:
	with connect() as owner, connect() as reader:
		owner.autocommit = True
		reader.execute("SET ROLE machincast_player")
		reader.commit()
		yield Server(owner, reader)


def _insert(owner: psycopg.Connection[Any], event: Event) -> None:
	days = []
	for day in sorted(event.days):
		days.append(("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")[day])
	owner.execute(
		"INSERT INTO events (id, internal_name, priority, starts_at, ends_at, recurrence_days, deleted_at, properties)"
		" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s::weekday[], %s, %s)",
		(
			event.id,
			event.name,
			event.priority.value,
			event.start,
			event.end,
			"{" + ",".join(days) + "}",
			event.deleted_at,
			psycopg.types.json.Jsonb(dict(event.properties), dumps=partial(json.dumps, default=dict)),
		),
	)
	for day in event.skipped_list:
		owner.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (event.id, day))


def _points(substitutions: Sequence[Substitution]) -> Points:
	"""Les points où chaque substitution est répondue par un plugin."""
	points = Points()
	for substitution in substitutions:
		points.subscribe("essai", SUBSTITUTIONS, lambda data, answer=substitution: answer)
	return points


@pytest.fixture(params=["memoire", "postgresql"])
def build(request: pytest.FixtureRequest) -> Build:
	"""Construit l'adaptateur, avec ces événements et ces substitutions."""
	if request.param == "memoire":
		return InMemoryGrid
	server: Server = request.getfixturevalue("server")

	def postgres(events: Sequence[Event], substitutions: Sequence[Substitution]) -> GridRepository:
		for event in events:
			_insert(server.owner, event)
		return PostgresGrid(server.reader, _points(substitutions))

	return postgres


def _names(events: Sequence[Event]) -> list[str]:
	return [event.name for event in events]


def test_la_grille_n_a_ni_les_secours_ni_les_supprimes_et_suit_les_identifiants(build: Build) -> None:
	assert _names(build(EVENTS, ()).grid()) == ["Fil", "Créneau", "Émission", "Spécial"]


def test_un_evenement_garde_ce_qui_regle_ses_occurrences(build: Build) -> None:
	found = build((SKIPPED, SLOT), ()).grid()[1]

	assert (found.priority, found.start, found.end, found.days) == (
		SKIPPED.priority,
		MONDAY,
		MONDAY + HOUR,
		SKIPPED.days,
	)
	assert found.skipped_list == SKIPPED.skipped_list


def test_un_plugin_ne_change_pas_les_proprietes_d_un_evenement(build: Build) -> None:
	"""La diffusion garde la grille, et la donne aux plugins (https://github.com/dascritch/machincast/issues/1155)."""
	stored = {"essai": {"liste": [1, 2]}}
	properties: Any = build((replace(SLOT, properties=stored),), ()).grid()[0].properties

	with pytest.raises(TypeError):
		properties["essai"]["liste"] = []
	assert properties == {"essai": {"liste": (1, 2)}}


def test_une_substitution_cache_l_evenement_qu_un_autre_fait_jouer(build: Build) -> None:
	repository = build(EVENTS, (ALTERNATION,))

	grid = repository.grid()

	assert _names(grid) == ["Fil", "Créneau", "Spécial"]
	playing = active_event(grid, MONDAY + HOUR / 2)
	assert (playing is not None) and (playing.event.name == "Émission")


def test_une_substitution_espace_un_evenement(build: Build) -> None:
	grid = build(EVENTS, (ALTERNATION,)).grid()

	playing = active_event(grid, MONDAY + timedelta(days=7) + HOUR / 2)

	assert (playing is not None) and (playing.event.name == "Fil")


def test_les_supprimes_se_lisent_a_part_avec_leur_date(build: Build) -> None:
	found = build(EVENTS, ()).grid_with_deleted()

	assert _names(found) == ["Fil", "Créneau", "Émission", "Spécial", "Supprimé"]
	assert found[-1].deleted_at == DELETED.deleted_at


def test_la_grille_a_venir_donne_le_meme_planning_a_partir_de_l_instant(build: Build) -> None:
	"""Elle peut rendre des événements finis : l'adaptateur en laisse ce qu'il peut écarter sans risque."""
	repository = build(EVENTS, (ALTERNATION,))
	since = MONDAY + timedelta(days=60)

	start = since.astimezone().replace(tzinfo=None)
	coming = plan(repository.coming_grid(since), start, start + timedelta(days=14))

	expected = plan(repository.grid(), start, start + timedelta(days=14))
	assert _planned(coming) == _planned(expected)
	assert "Émission" in str(_planned(coming))


def _planned(found: list[Any]) -> list[tuple[str, datetime | None]]:
	return [(one.occurrence.event.name, one.occurrence.start) for one in found]


def test_les_evenements_tels_qu_enregistres_ne_cachent_rien(build: Build) -> None:
	repository = build(EVENTS, (ALTERNATION,))

	assert _names(repository.own_events()) == ["Fil", "Créneau", "Émission", "Spécial"]


def test_un_creneau_donne_les_evenements_qu_il_fait_jouer(build: Build) -> None:
	assert build(EVENTS, (ALTERNATION,)).slots() == {SLOT.id: (SHOW.id,)}


@pytest.mark.parametrize("event", [SHOW, FALLBACK, DELETED], ids=lambda event: event.name)
def test_un_evenement_se_lit_seul_meme_de_secours_ou_supprime(build: Build, event: Event) -> None:
	found = build(EVENTS, (ALTERNATION,)).event(event.id)

	assert (found is not None) and ((found.name, found.deleted_at) == (event.name, event.deleted_at))


def test_un_evenement_absent_rend_none(build: Build) -> None:
	assert build(EVENTS, ()).event(ABSENT) is None


def test_un_plugin_charge_en_cours_de_route_compte_des_la_lecture_suivante(server: Server) -> None:
	"""La page des plugins en charge un sans relancer l'interface, qui garde le même adaptateur."""
	for event in EVENTS:
		_insert(server.owner, event)
	points = Points()
	repository = PostgresGrid(server.reader, points)
	assert "Émission" in _names(repository.grid())

	points.subscribe("essai", SUBSTITUTIONS, lambda data: ALTERNATION)

	assert "Émission" not in _names(repository.grid())


def test_les_lectures_ne_laissent_aucune_transaction_ouverte(server: Server) -> None:
	"""La connexion de la diffusion reste inactive : ce qu'elle écrit ensuite est validé."""
	repository = PostgresGrid(server.reader, None)
	reads: list[Callable[[], object]] = [
		repository.grid,
		repository.grid_with_deleted,
		lambda: repository.coming_grid(MONDAY),
		repository.own_events,
		repository.slots,
		lambda: repository.event(ABSENT),
	]
	for read in reads:
		read()
		assert server.reader.info.transaction_status == psycopg.pq.TransactionStatus.IDLE

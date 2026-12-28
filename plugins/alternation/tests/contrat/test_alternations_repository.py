"""Suite de contrat du port des émissions en alternance (https://github.com/dascritch/machincast/issues/908).

La même suite se joue sur la doublure en mémoire et sur PostgresAlternations, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import json
import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from alternation_doubles import InMemoryAlternations  # noqa: E402
from machincast_alternation.alternations_postgres import PostgresAlternations  # noqa: E402
from machincast_alternation.alternations_repository import AlternationsRepository  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.interface.sessions import Session  # noqa: E402
from machincast.shared.grid import DAYS, NEVER, Event, Priority, wall_hour  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
WEDNESDAY = datetime(2026, 12, 2, 20).astimezone()
SLOT = Event(0, "Mercredi soir", Priority.SHOW, WEDNESDAY, WEDNESDAY + timedelta(hours=1), frozenset({2}), NEVER)
FALLBACK = Event(0, "Panne", Priority.FALLBACK, None, None, frozenset(), NEVER)
DELETED = WEDNESDAY - timedelta(days=1)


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
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days, properties, deleted_at)"
			" VALUES (%s, %s, %s, %s, %s::weekday[], %s::jsonb, %s) RETURNING id",
			(
				event.name,
				str(event.priority),
				event.start,
				event.end,
				[DAYS[day] for day in event.days],
				json.dumps(dict(event.properties), default=dict),
				event.deleted_at,
			),
		).fetchone()
		assert row is not None
		return int(row[0])


@pytest.fixture
def base(connection: psycopg.Connection) -> Base:
	connection.execute("SET ROLE machincast_interface")
	return Base(connection)


Harness = tuple[AlternationsRepository, Maker]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryAlternations()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresAlternations(base.connection), base


def _named(name: str, priority: Priority = Priority.SHOW, **stored: object) -> Event:
	"""Un événement sur le créneau, avec ce que le plugin y range."""
	properties = {}
	if stored != {}:
		properties["alternation"] = stored
	return replace(SLOT, name=name, priority=priority, properties=properties)


def _event(repository: AlternationsRepository, identifier: int) -> Event:
	found = repository.event(identifier)
	assert found is not None
	return found


def _identifiers(events: list[Event]) -> list[int]:
	return [event.id for event in events]


def test_un_evenement_se_lit_tel_qu_enregistre_meme_supprime(harness: Harness) -> None:
	repository, maker = harness
	slot, gone = maker.add(SLOT), maker.add(replace(SLOT, name="Ancien", deleted_at=DELETED))

	assert replace(_event(repository, slot), id=0, modified_at=NEVER) == SLOT
	assert _event(repository, gone).deleted_at == DELETED
	assert repository.event(999_999) is None


def test_la_grille_n_a_ni_les_supprimes_ni_les_secours(harness: Harness) -> None:
	repository, maker = harness
	slot = maker.add(SLOT)
	maker.add(replace(SLOT, name="Ancien", deleted_at=DELETED))
	maker.add(FALLBACK)

	assert _identifiers(repository.grid()) == [slot]


def test_les_evenements_ou_le_plugin_range_quelque_chose(harness: Harness) -> None:
	repository, maker = harness
	maker.add(SLOT)
	slot = maker.add(_named("Zone", candidates=[1]))
	rhythm = maker.add(_named("Alpha", frequency="fortnightly", week=2))
	maker.add(replace(_named("Ancien", candidates=[1]), deleted_at=DELETED))

	found = repository.alternations()

	assert _identifiers(found) == [slot, rhythm]
	assert (found[1].name, found[1].days) == ("Alpha", frozenset({2}))
	assert dict(found[1].properties) == {"alternation": {"frequency": "fortnightly", "week": 2}}


def test_les_creneaux_d_une_emission_sont_par_nom(harness: Harness) -> None:
	repository, maker = harness
	show, other = maker.add(_named("Sonia")), maker.add(_named("Zôtre"))
	last = maker.add(_named("Mercredi", candidates=[other, show]))
	first = maker.add(_named("Jeudi", candidates=[show]))
	maker.add(_named("Lundi", candidates=[other]))
	maker.add(replace(_named("Ancien", candidates=[show]), deleted_at=DELETED))

	assert _identifiers(repository.slots_of(show)) == [first, last]


def test_les_emissions_proposees_sont_par_nom_sans_l_evenement_ni_les_creneaux(harness: Harness) -> None:
	repository, maker = harness
	sonia = maker.add(_named("Sonia"))
	flash = maker.add(_named("Flash", Priority.SPECIAL))
	rhythm = maker.add(_named("Matinale", frequency="monthly", week=1))
	maker.add(_named("Mercredi", candidates=[sonia]))
	maker.add(_named("Nuit", Priority.BACKGROUND_PROGRAMMING))
	maker.add(replace(_named("Ancien"), deleted_at=DELETED))

	assert repository.candidates(None) == [(flash, "Flash"), (rhythm, "Matinale"), (sonia, "Sonia")]
	assert repository.candidates(sonia) == [(flash, "Flash"), (rhythm, "Matinale")]


def test_ecrire_ou_retirer_garde_les_autres_proprietes(harness: Harness) -> None:
	repository, maker = harness
	slot = maker.add(replace(SLOT, properties={"note": "à relire"}))

	repository.write(slot, {"frequency": "fortnightly", "week": 2})
	assert dict(_event(repository, slot).properties) == {
		"note": "à relire",
		"alternation": {"frequency": "fortnightly", "week": 2},
	}

	repository.write(slot, None)
	assert dict(_event(repository, slot).properties) == {"note": "à relire"}


def test_un_nom_est_pris_par_un_evenement_non_supprime(harness: Harness) -> None:
	repository, maker = harness
	maker.add(SLOT)
	maker.add(replace(SLOT, name="Ancien", deleted_at=DELETED))

	assert [repository.name_taken(name) for name in ("Mercredi soir", "Ancien", "Clara")] == [True, False, False]


def test_une_emission_creee_est_sur_le_creneau_une_seule_fois(harness: Harness) -> None:
	repository, maker = harness
	fallback = maker.add(FALLBACK)
	inherited = {"end_fallback_event": fallback, "stream_fallback_event": fallback}
	slot = maker.add(
		replace(SLOT, priority=Priority.SPECIAL, properties={"note": "à relire", "alternation": {}, **inherited})
	)

	created = _event(repository, repository.create("Clara", slot))

	assert (created.name, created.priority, created.start, created.end, created.days) == (
		"Clara",
		Priority.SHOW,
		SLOT.start,
		SLOT.end,
		frozenset(),
	)
	assert dict(created.properties) == inherited


def _session(event: Event) -> Session:
	"""Sa session du 9 décembre."""
	start = wall_hour(WEDNESDAY) + timedelta(weeks=1)
	return Session(event, start, start + timedelta(hours=1))


def test_une_session_se_saute_et_se_retablit(harness: Harness) -> None:
	repository, maker = harness
	slot = maker.add(SLOT)
	session = _session(_event(repository, slot))

	repository.skip(session)
	repository.skip(session)
	assert _event(repository, slot).skipped_list == {session.start.date()}

	repository.reinstate(session)
	assert _event(repository, slot).skipped_list == frozenset()


def test_une_session_programmee_est_une_copie_ponctuelle(harness: Harness) -> None:
	repository, maker = harness
	stored = {"alternation": {"frequency": "fortnightly", "week": 1}}
	slot = maker.add(replace(SLOT, properties=stored))
	session = _session(_event(repository, slot))

	copy = _event(repository, repository.schedule(session, "Une fois"))

	assert (copy.name, copy.priority, copy.start, copy.end, copy.days) == (
		"Une fois",
		SLOT.priority,
		WEDNESDAY + timedelta(weeks=1),
		WEDNESDAY + timedelta(weeks=1, hours=1),
		frozenset(),
	)
	assert dict(copy.properties) == stored


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_une_emission_creee_herite_du_masquage_et_de_la_fin_de_liste(base: Base) -> None:
	slot = base.add(SLOT)
	base.connection.execute(
		"UPDATE events SET hide_metadata = true, end_of_list = 'background_programming', public_name = 'Le créneau'"
		" WHERE id = %s",
		(slot,),
	)

	created = PostgresAlternations(base.connection).create("Clara", slot)

	row = base.connection.execute(
		"SELECT public_name, hide_metadata, end_of_list::text FROM events WHERE id = %s", (created,)
	).fetchone()
	assert row == ("Clara", True, "background_programming")

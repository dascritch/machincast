"""Suite de contrat du port de l'audit des rotations (https://github.com/dascritch/machincast/issues/918).

La même suite se joue sur la doublure en mémoire et sur PostgresRotations, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Protocol

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_rotation_audit.estimate import Bank, Event, PlayList, Slot, Target  # noqa: E402
from machincast_rotation_audit.rotations_postgres import PostgresRotations  # noqa: E402
from machincast_rotation_audit.rotations_repository import RotationsRepository  # noqa: E402
from rotation_doubles import InMemoryRotations  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared import parameters  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
HEAVY = Target(4.0, 1.0)
MEDIUM = Target(8.5, 2.0)


class Maker(Protocol):
	"""De quoi créer les banques et les événements que lit le port."""

	def add_bank(self, name: str, titles: int, duration: float | None) -> int: ...

	def add_event(self, name: str, slots: list[Slot], *, background: bool) -> int: ...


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


Harness = tuple[RotationsRepository, Maker]


def _inserted(connection: psycopg.Connection, query: str, *values: object) -> int:
	row = connection.execute(query + " RETURNING id", values).fetchone()
	assert row is not None
	return int(row[0])


class Base:
	"""Les mêmes créations, en base."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection

	def add_sound(self, duration: float | None, state: str = "active") -> int:
		return _inserted(
			self.connection,
			"INSERT INTO sounds (type, location, title, state, duration)"
			" VALUES ('file', '/sonores/' || gen_random_uuid() || '.mp3', 'Titre', %s, make_interval(secs => %s))",
			state,
			duration,
		)

	def put(self, bank: int, sound: int) -> None:
		self.connection.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position)"
			" SELECT %s, %s, count(*) + 1 FROM bank_sounds WHERE bank_id = %s",
			(bank, sound, bank),
		)

	def add_bank(self, name: str, titles: int, duration: float | None) -> int:
		bank = _inserted(self.connection, "INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", name)
		for _title in range(titles):
			self.put(bank, self.add_sound(duration))
		return bank

	def add_item(self, event: int, position: int, column: str, identifier: int) -> None:
		self.connection.execute(
			f"INSERT INTO event_items (event_id, position, {column}) VALUES (%s, %s, %s)", (event, position, identifier)
		)

	def add_event(self, name: str, slots: list[Slot], *, background: bool) -> int:
		priority, start = {True: ("background_programming", None), False: ("show", "2026-11-23 10:00+01")}[background]
		event = _inserted(
			self.connection,
			"INSERT INTO events (internal_name, priority, starts_at) VALUES (%s, %s, %s)",
			name,
			priority,
			start,
		)
		for position, slot in enumerate(slots, start=1):
			if slot.bank is None:
				self.add_item(event, position, "sound_id", self.add_sound(slot.duration))
			else:
				self.add_item(event, position, "bank_id", slot.bank)
		return event


@pytest.fixture
def base(connection: psycopg.Connection) -> Base:
	connection.execute("SET ROLE machincast_interface")
	return Base(connection)


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryRotations()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresRotations(base.connection), base


def test_a_l_installation_ni_evenement_ni_choix_ni_rotation_visee(harness: Harness) -> None:
	repository, _maker = harness

	assert (repository.events(), repository.chosen(), repository.targets()) == ([], None, {})


def test_les_evenements_sont_les_fils_musicaux_d_abord_puis_par_nom(harness: Harness) -> None:
	repository, maker = harness
	jingle = [Slot(None, 300.0)]
	show = maker.add_event("Aube", jingle, background=False)
	night = maker.add_event("Nuit", jingle, background=True)
	day = maker.add_event("Jour", jingle, background=True)

	assert repository.events() == [Event(day, "Jour"), Event(night, "Nuit"), Event(show, "Aube")]


def test_la_liste_a_ses_elements_dans_leur_ordre_et_ses_banques_par_nom(harness: Harness) -> None:
	repository, maker = harness
	medium = maker.add_bank("Moyenne", 3, 200.0)
	heavy = maker.add_bank("Lourde", 2, 300.0)
	maker.add_bank("Archives", 1, 60.0)
	event = maker.add_event(
		"Fil", [Slot(medium, None), Slot(None, 12.5), Slot(heavy, None), Slot(medium, None)], background=True
	)

	assert repository.play_list(event) == PlayList(
		[Slot(medium, 200.0), Slot(None, 12.5), Slot(heavy, 300.0), Slot(medium, 200.0)],
		[Bank(heavy, "Lourde", 2, 300.0), Bank(medium, "Moyenne", 3, 200.0)],
	)


def test_une_duree_inconnue_et_une_banque_vide_se_disent(harness: Harness) -> None:
	repository, maker = harness
	streams = maker.add_bank("Streams", 2, None)
	empty = maker.add_bank("Vide", 0, None)
	event = maker.add_event("Fil", [Slot(streams, None), Slot(empty, None), Slot(None, None)], background=True)

	assert repository.play_list(event) == PlayList(
		[Slot(streams, None), Slot(empty, None), Slot(None, None)],
		[Bank(streams, "Streams", 2, None), Bank(empty, "Vide", 0, None)],
	)


def test_le_choix_et_les_rotations_visees_se_relisent(harness: Harness) -> None:
	repository, maker = harness
	event = maker.add_event("Fil", [Slot(None, 300.0)], background=True)

	repository.save(event, {1: HEAVY, 2: MEDIUM})

	assert repository.chosen() == event
	assert repository.targets() == {1: HEAVY, 2: MEDIUM}


def test_enregistrer_ne_change_que_les_banques_donnees(harness: Harness) -> None:
	repository, _maker = harness
	repository.save(7, {1: HEAVY, 2: HEAVY, 3: HEAVY})

	repository.save(None, {1: None, 2: MEDIUM, 4: None})

	assert repository.chosen() == 7
	assert repository.targets() == {2: MEDIUM, 3: HEAVY}


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_un_evenement_supprime_ou_sans_liste_n_est_pas_propose(base: Base) -> None:
	base.add_event("Vide", [], background=True)
	deleted = base.add_event("Supprimé", [Slot(None, 300.0)], background=True)
	base.connection.execute("UPDATE events SET deleted_at = now() WHERE id = %s", (deleted,))

	assert PostgresRotations(base.connection).events() == []


def test_une_sequence_se_deplie_a_sa_place_et_supprimee_ne_fournit_rien(base: Base) -> None:
	heavy, medium = base.add_bank("Lourde", 1, 300.0), base.add_bank("Moyenne", 1, 200.0)
	sequence = _inserted(base.connection, "INSERT INTO sequences (internal_name) VALUES ('Enchaînement')")
	for position, bank in enumerate((medium, heavy), start=1):
		base.connection.execute(
			"INSERT INTO sequence_items (sequence_id, position, bank_id) VALUES (%s, %s, %s)",
			(sequence, position, bank),
		)
	event = base.add_event("Fil", [Slot(heavy, None)], background=True)
	base.add_item(event, 2, "sequence_id", sequence)
	base.add_item(event, 3, "bank_id", heavy)
	repository = PostgresRotations(base.connection)

	assert [slot.bank for slot in repository.play_list(event).slots] == [heavy, medium, heavy, heavy]

	base.connection.execute("UPDATE sequences SET deleted_at = now() WHERE id = %s", (sequence,))
	assert [slot.bank for slot in repository.play_list(event).slots] == [heavy, heavy]


def _with_changed_sound(base: Base, change: str) -> tuple[int, PlayList]:
	"""Une banque d'un titre de 100 s et d'un autre de 300 s, changé, et la liste de cette banque puis de ce sonore."""
	bank = base.add_bank("Lourde", 1, 100.0)
	sound = base.add_sound(300.0)
	base.put(bank, sound)
	event = base.add_event("Fil", [Slot(bank, None)], background=True)
	base.add_item(event, 2, "sound_id", sound)
	base.connection.execute(f"UPDATE sounds SET {change} WHERE id = %s", (sound,))
	return bank, PostgresRotations(base.connection).play_list(event)


def test_un_sonore_dans_sa_periode_de_diffusion_compte(base: Base) -> None:
	bank, found = _with_changed_sound(
		base, "broadcast_start = now() - interval '1 day', broadcast_end = now() + interval '1 day'"
	)

	assert found == PlayList([Slot(bank, 200.0), Slot(None, 300.0)], [Bank(bank, "Lourde", 2, 200.0)])


@pytest.mark.parametrize(
	"change",
	[
		"state = 'preview'",
		"deleted_at = now()",
		"broadcast_start = now() + interval '1 day'",
		"broadcast_end = now() - interval '1 day'",
	],
)
def test_un_sonore_qui_ne_peut_pas_passer_ne_compte_ni_dans_la_liste_ni_dans_sa_banque(base: Base, change: str) -> None:
	bank, found = _with_changed_sound(base, change)

	assert found == PlayList([Slot(bank, 100.0)], [Bank(bank, "Lourde", 1, 100.0)])


def test_une_banque_supprimee_n_est_pas_dans_les_banques_de_la_liste(base: Base) -> None:
	bank = base.add_bank("Lourde", 1, 100.0)
	event = base.add_event("Fil", [Slot(bank, None)], background=True)
	base.connection.execute("UPDATE banks SET deleted_at = now() WHERE id = %s", (bank,))

	assert PostgresRotations(base.connection).play_list(event) == PlayList([Slot(bank, None)], [])


@pytest.mark.parametrize(
	("name", "public"),
	[
		("bank-1", {}),
		("bank-1", {"interval": "4", "margin": 1}),
		("bank-1", {"interval": 4, "margin": -1}),
		("bank-1", {"interval": True, "margin": 1}),
		("banque", {"interval": 4, "margin": 1}),
	],
)
def test_une_rotation_visee_mal_ecrite_par_un_deploiement_est_ignoree(
	base: Base, name: str, public: dict[str, object]
) -> None:
	parameters.write(base.connection, ("rotation_audit", "bank-2"), {"interval": 4, "margin": 1}, {}, None)
	parameters.write(base.connection, ("rotation_audit", name), public, {}, None)

	assert PostgresRotations(base.connection).targets() == {2: HEAVY}


def test_un_choix_mal_ecrit_par_un_deploiement_est_ignore(base: Base) -> None:
	parameters.write(base.connection, ("rotation_audit_settings", "event"), {"event": "Fil"}, {}, None)

	assert PostgresRotations(base.connection).chosen() is None

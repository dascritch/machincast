"""Suite de contrat du dépôt de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Une seule suite, jouée sur les deux adaptateurs : le dépôt en mémoire et PostgresRepository, contre un vrai PostgreSQL
lancé par Testcontainers, avec les migrations et les rôles, et la lecture endossant machincast_player comme en
production. Un poste sans Docker ignore la suite PostgreSQL, avec un message ; jamais un échec.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

import psycopg
import pytest
from psycopg.types.json import Jsonb

from machincast.database import apply_migrations
from machincast.player.schedule_postgres import PostgresRepository
from machincast.player.schedule_repository import Item, ScheduleRepository
from machincast.player.sequences import Sequence, SequenceItem
from machincast.shared.grid import Event, Priority
from tests.doubles.schedule import InMemoryRepository

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
ABSENT = 999_999
MODIFIED_AT = datetime(2026, 10, 14, 20, 0, tzinfo=UTC)


@dataclass
class Harness:
	"""Un adaptateur, et le moyen de créer les données qu'il doit lire. La connexion, pour l'adaptateur PostgreSQL."""

	repository: ScheduleRepository
	add_bank: Callable[..., int]
	add_sequence: Callable[..., int]
	add_event: Callable[..., int]
	add_sound: Callable[[str], int]
	add_event_item: Callable[..., int]
	add_sequence_item: Callable[..., int]
	add_feed: Callable[..., tuple[int, str, int | None]]
	add_public_context: Callable[
		[], tuple[tuple[int, int, int, int], tuple[str, str, str, str, bool, bool, bool, bool]]
	]
	connection: psycopg.Connection | None = None


@pytest.fixture
def memory_harness() -> Iterator[Harness]:
	repository = InMemoryRepository()
	identifiers = iter(range(1, 1000))
	event_positions: dict[int, int] = {}
	sequence_positions: dict[int, int] = {}

	def add_bank(
		name: str, no_repeat: bool = False, *, deleted: bool = False, properties: dict[str, Any] | None = None
	) -> int:
		identifier = next(identifiers)
		repository.add_bank(identifier, name, properties, deleted=deleted)
		if no_repeat:
			repository.marked[identifier] = name
		return identifier

	def add_sequence(name: str, deleted: bool = False, *, public_name: str | None = None) -> int:
		identifier = next(identifiers)
		repository.add_sequence(identifier, name, deleted=deleted, public_name=public_name)
		return identifier

	def add_event(
		name: str,
		public_name: str | None = None,
		*,
		deleted: bool = False,
		properties: dict[str, Any] | None = None,
	) -> int:
		identifier = next(identifiers)
		deleted_at = None
		if deleted:
			deleted_at = MODIFIED_AT
		event = Event(
			id=identifier,
			name=name,
			priority=Priority.BACKGROUND_PROGRAMMING,
			start=None,
			end=None,
			days=frozenset(),
			modified_at=MODIFIED_AT,
			deleted_at=deleted_at,
		)
		repository.add_event(event, public_name=public_name)
		repository.set_event_properties(identifier, (properties) or ({}))
		return identifier

	def add_sound(name: str) -> int:
		return next(identifiers)

	def add_event_item(
		event: int,
		sound: int | None = None,
		bank: int | None = None,
		sequence: int | None = None,
		position: int | None = None,
	) -> int:
		identifier = next(identifiers)
		if position is None:
			position = event_positions.get(event, 0) + 1
		event_positions[event] = max(event_positions.get(event, 0), position)
		repository.add_event_item(event, Item(identifier, position, sound, bank, sequence))
		return identifier

	def add_sequence_item(
		sequence: int,
		sound: int | None = None,
		bank: int | None = None,
		position: int | None = None,
	) -> int:
		identifier = next(identifiers)
		if position is None:
			position = sequence_positions.get(sequence, 0) + 1
		sequence_positions[sequence] = max(sequence_positions.get(sequence, 0), position)
		repository.add_sequence_item(sequence, SequenceItem(identifier, sequence, position, sound, bank))
		return identifier

	def add_public_context() -> tuple[tuple[int, int, int, int], tuple[str, str, str, str, bool, bool, bool, bool]]:
		event = add_event("Emission", "Événement public")
		sequence = add_sequence("Seq", False, public_name="Seq publique")
		bank = add_bank("Banque", False)
		sound = add_sound("ctx")
		key = (event, sequence, bank, sound)
		expected = ("Événement public", "Seq publique", "Banque publique", "♪ {titre}", True, False, True, False)
		repository.set_public_context(*key, expected)
		return key, expected

	def add_feed(name: str, with_stream: bool) -> tuple[int, str, int | None]:
		feed = next(identifiers)
		stream = None
		if with_stream:
			stream = next(identifiers)
		repository.add_feed(feed, name, stream)
		return (feed, name, stream)

	yield Harness(
		repository=repository,
		add_bank=add_bank,
		add_sequence=add_sequence,
		add_event=add_event,
		add_sound=add_sound,
		add_event_item=add_event_item,
		add_sequence_item=add_sequence_item,
		add_feed=add_feed,
		add_public_context=add_public_context,
	)


@pytest.fixture
def postgres_harness() -> Iterator[Harness]:
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		container = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		container.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host = container.get_container_host_ip()
		port = int(container.get_exposed_port(5432))
		apply_migrations(f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}")
		owner = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE, autocommit=True)
		player = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
		player.execute("SET ROLE machincast_player")
		# Valider le SET ROLE : la connexion de production part inactive, sans transaction ouverte par la fixture.
		player.commit()
		try:

			def add_bank(
				name: str, no_repeat: bool = False, *, deleted: bool = False, properties: dict[str, Any] | None = None
			) -> int:
				row = owner.execute(
					"INSERT INTO banks (internal_name, mode, no_repeat, deleted_at, properties)"
					" VALUES (%s, 'random', %s, CASE WHEN %s THEN now() END, %s) RETURNING id",
					(name, no_repeat, deleted, Jsonb((properties) or ({}))),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_sequence(name: str, deleted: bool = False, *, public_name: str | None = None) -> int:
				row = owner.execute(
					"INSERT INTO sequences (internal_name, public_name, deleted_at)"
					" VALUES (%s, %s, CASE WHEN %s THEN now() END) RETURNING id",
					(name, public_name, deleted),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_event(
				name: str,
				public_name: str | None = None,
				*,
				deleted: bool = False,
				properties: dict[str, Any] | None = None,
			) -> int:
				row = owner.execute(
					"INSERT INTO events (internal_name, public_name, priority, deleted_at, properties)"
					" VALUES (%s, %s, 'background_programming', CASE WHEN %s THEN now() END, %s) RETURNING id",
					(name, public_name, deleted, Jsonb((properties) or ({}))),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_sound(name: str) -> int:
				row = owner.execute(
					"INSERT INTO sounds (type, location, state) VALUES ('file', %s, 'active') RETURNING id",
					(f"/path/{name}.flac",),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_event_item(
				event: int,
				sound: int | None = None,
				bank: int | None = None,
				sequence: int | None = None,
				position: int | None = None,
			) -> int:
				row = owner.execute(
					"INSERT INTO event_items (event_id, position, sound_id, bank_id, sequence_id)"
					" VALUES (%s, COALESCE(%s, (SELECT COALESCE(MAX(position), 0) + 1 FROM event_items"
					" WHERE event_id = %s)), %s, %s, %s) RETURNING id",
					(event, position, event, sound, bank, sequence),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_sequence_item(
				sequence: int,
				sound: int | None = None,
				bank: int | None = None,
				position: int | None = None,
			) -> int:
				row = owner.execute(
					"INSERT INTO sequence_items (sequence_id, position, sound_id, bank_id)"
					" VALUES (%s, COALESCE(%s, (SELECT COALESCE(MAX(position), 0) + 1 FROM sequence_items"
					" WHERE sequence_id = %s)), %s, %s) RETURNING id",
					(sequence, position, sequence, sound, bank),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_feed(name: str, with_stream: bool) -> tuple[int, str, int | None]:
				row = owner.execute(
					"INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id",
					(name, "http://example.test/flux"),
				).fetchone()
				assert row is not None
				feed = int(row[0])
				stream = None
				if with_stream:
					row = owner.execute(
						"INSERT INTO sounds (type, stream_url, feed_id, state) VALUES ('stream', NULL, %s, 'active')"
						" RETURNING id",
						(feed,),
					).fetchone()
					assert row is not None
					stream = int(row[0])
				return (feed, name, stream)

			def add_public_context() -> tuple[
				tuple[int, int, int, int], tuple[str, str, str, str, bool, bool, bool, bool]
			]:
				event_row = owner.execute(
					"INSERT INTO events (internal_name, public_name, priority, hide_metadata)"
					" VALUES ('Emission', 'Événement public', 'background_programming', true) RETURNING id"
				).fetchone()
				sequence_row = owner.execute(
					"INSERT INTO sequences (internal_name, public_name, hide_metadata)"
					" VALUES ('Seq', 'Seq publique', false) RETURNING id"
				).fetchone()
				bank_row = owner.execute(
					"INSERT INTO banks (internal_name, public_name, mode, hide_metadata)"
					" VALUES ('Banque', 'Banque publique', 'random', true) RETURNING id"
				).fetchone()
				sound_row = owner.execute(
					"INSERT INTO sounds (type, location, state, hide_metadata)"
					" VALUES ('file', '/path/ctx.flac', 'active', false) RETURNING id"
				).fetchone()
				assert (event_row is not None) and (sequence_row is not None)
				assert (bank_row is not None) and (sound_row is not None)
				owner.execute(
					"INSERT INTO parameters (scope, name, public) VALUES ('public_title', 'sounds', %s)",
					(Jsonb({"format": "♪ {titre}"}),),
				)
				key = (int(event_row[0]), int(sequence_row[0]), int(bank_row[0]), int(sound_row[0]))
				return key, (
					"Événement public",
					"Seq publique",
					"Banque publique",
					"♪ {titre}",
					True,
					False,
					True,
					False,
				)

			yield Harness(
				repository=PostgresRepository(player, None),
				add_bank=add_bank,
				add_sequence=add_sequence,
				add_event=add_event,
				add_sound=add_sound,
				add_event_item=add_event_item,
				add_sequence_item=add_sequence_item,
				add_feed=add_feed,
				add_public_context=add_public_context,
				connection=player,
			)
		finally:
			player.close()
			owner.close()
	finally:
		container.stop()


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		return request.getfixturevalue("memory_harness")
	return request.getfixturevalue("postgres_harness")


def test_banque_marquee_rend_son_nom(harness: Harness) -> None:
	bank = harness.add_bank("Accroche", True)

	assert harness.repository.has_no_repeat(bank) == "Accroche"


def test_banque_non_marquee_ne_rend_rien(harness: Harness) -> None:
	bank = harness.add_bank("Musique", False)

	assert harness.repository.has_no_repeat(bank) is None


def test_banque_absente_ne_rend_rien(harness: Harness) -> None:
	assert harness.repository.has_no_repeat(ABSENT) is None


def test_transaction_est_un_contexte_qui_lit_normalement(harness: Harness) -> None:
	bank = harness.add_bank("Accroche", True)

	with harness.repository.transaction():
		assert harness.repository.has_no_repeat(bank) == "Accroche"


def test_evenement_absent_rend_none(harness: Harness) -> None:
	assert harness.repository.event(ABSENT) is None
	assert harness.repository.item(ABSENT) is None


def test_grille_et_empreinte(harness: Harness) -> None:
	assert isinstance(harness.repository.grid(), list)
	assert isinstance(harness.repository.grid_fingerprint(), str)


def test_items_dun_evenement_dans_l_ordre_de_position(harness: Harness) -> None:
	bank = harness.add_bank("Banque", False)
	sequence = harness.add_sequence("Sequence", False)
	sound = harness.add_sound("son")
	event = harness.add_event("Emission")
	first = harness.add_event_item(event, sound=sound, position=1)
	second = harness.add_event_item(event, sequence=sequence, position=2)
	third = harness.add_event_item(event, bank=bank, position=3)

	assert harness.repository.items(event) == [
		Item(first, 1, sound, None),
		Item(second, 2, None, None, sequence),
		Item(third, 3, None, bank, None),
	]


def test_items_dun_evenement_absent_sont_vides(harness: Harness) -> None:
	assert harness.repository.items(ABSENT) == []


def test_item_par_son_identifiant(harness: Harness) -> None:
	bank = harness.add_bank("Banque", False)
	event = harness.add_event("Emission")
	identifier = harness.add_event_item(event, bank=bank, position=1)

	assert harness.repository.item(identifier) == Item(identifier, 1, None, bank, None)


def test_item_absent_rend_none(harness: Harness) -> None:
	assert harness.repository.item(ABSENT) is None


def test_sequence_et_ses_elements_dans_l_ordre_de_position(harness: Harness) -> None:
	sequence = harness.add_sequence("Accroche", False)
	bank = harness.add_bank("Banque", False)
	sound = harness.add_sound("jingle")
	second = harness.add_sequence_item(sequence, bank=bank, position=2)
	first = harness.add_sequence_item(sequence, sound=sound, position=1)

	assert harness.repository.sequence(sequence) == Sequence(
		sequence,
		"Accroche",
		[
			SequenceItem(first, sequence, 1, sound, None),
			SequenceItem(second, sequence, 2, None, bank),
		],
	)


def test_sequence_absente_rend_none(harness: Harness) -> None:
	assert harness.repository.sequence(ABSENT) is None


def test_sequence_dun_element_de_sequence(harness: Harness) -> None:
	sequence = harness.add_sequence("Accroche", False)
	bank = harness.add_bank("Banque", False)
	item = harness.add_sequence_item(sequence, bank=bank)

	assert harness.repository.sequence_of_item(item) == sequence


def test_element_de_sequence_absent_ne_rend_rien(harness: Harness) -> None:
	assert harness.repository.sequence_of_item(ABSENT) is None


def test_nom_de_sequence(harness: Harness) -> None:
	sequence = harness.add_sequence("Accroche", False)

	assert harness.repository.sequence_name(sequence) == "Accroche"
	assert harness.repository.sequence_name(ABSENT) is None


def test_noms_de_la_sequence_et_de_la_banque(harness: Harness) -> None:
	sequence = harness.add_sequence("Accroche", False)
	bank = harness.add_bank("Musique", False)

	assert harness.repository.sequence_and_bank_names(sequence, bank) == ("Accroche", "Musique")
	assert harness.repository.sequence_and_bank_names(sequence, None) == ("Accroche", None)
	assert harness.repository.sequence_and_bank_names(None, bank) == (None, "Musique")
	assert harness.repository.sequence_and_bank_names(ABSENT, ABSENT) == (None, None)


def test_nom_public_dun_evenement(harness: Harness) -> None:
	event = harness.add_event("Emission", "Nom public")
	without = harness.add_event("Sans nom public")

	assert harness.repository.event_public_name(event) == "Nom public"
	assert harness.repository.event_public_name(without) is None
	assert harness.repository.event_public_name(ABSENT) is None


def test_nom_present_dune_sequence(harness: Harness) -> None:
	sequence = harness.add_sequence("Accroche", False)
	deleted = harness.add_sequence("Ancienne", True)

	assert harness.repository.present_sequence_name(sequence) == "Accroche"
	assert harness.repository.present_sequence_name(deleted) is None
	assert harness.repository.sequence_name(deleted) == "Ancienne"
	assert harness.repository.present_sequence_name(ABSENT) is None


def test_nom_dune_banque_presente(harness: Harness) -> None:
	bank = harness.add_bank("Musique", False)
	deleted = harness.add_bank("Ancienne", False, deleted=True)

	assert harness.repository.bank_name(bank) == "Musique"
	assert harness.repository.bank_name(deleted) is None
	assert harness.repository.bank_name(ABSENT) is None
	assert harness.repository.bank_name(None) is None


def test_feed_et_son_stream(harness: Harness) -> None:
	feed, name, stream = harness.add_feed("Le feed", True)
	bare_feed, bare_name, _stream = harness.add_feed("Feed nu", False)

	assert harness.repository.feed_stream(feed) == (name, stream)
	assert harness.repository.feed_stream(bare_feed) == (bare_name, None)
	assert harness.repository.feed_stream(ABSENT) is None
	assert harness.repository.feed_stream(None) is None


def test_noms_interne_et_public_dune_sequence(harness: Harness) -> None:
	sequence = harness.add_sequence("Accroche", False, public_name="Nom public")
	plain = harness.add_sequence("Plain", False)

	assert harness.repository.sequence_names(sequence) == ("Accroche", "Nom public")
	assert harness.repository.sequence_names(plain) == ("Plain", None)
	assert harness.repository.sequence_names(ABSENT) == (None, None)


def test_contexte_public_dun_sonore(harness: Harness) -> None:
	"""Les quatre noms publics, le dernier étant le format général (https://github.com/dascritch/machincast/issues/170),
	puis les quatre masquages."""
	assert harness.repository.public_context(ABSENT, None, None, ABSENT) == (None,) * 8

	key, expected = harness.add_public_context()

	assert harness.repository.public_context(*key) == expected


def test_les_lectures_ne_laissent_aucune_transaction_ouverte(harness: Harness) -> None:
	"""Chaque lecture ferme sa transaction, appelée seule comme dans une transaction de l'appelant : la connexion de la
	diffusion reste inactive, et ce qu'elle écrit ensuite est validé. Le dépôt en mémoire n'a pas de connexion."""
	bank = harness.add_bank("Accroche", False)
	sequence = harness.add_sequence("Sequence", False)
	event = harness.add_event("Emission", "Nom public")
	item = harness.add_event_item(event, bank=bank)
	sequence_item = harness.add_sequence_item(sequence, bank=bank)
	reads: dict[str, Callable[[], object]] = {
		"has_no_repeat": lambda: harness.repository.has_no_repeat(bank),
		"grid": lambda: harness.repository.grid(),
		"grid_with_deleted": lambda: harness.repository.grid_with_deleted(),
		"coming_grid": lambda: harness.repository.coming_grid(MODIFIED_AT),
		"own_events": lambda: harness.repository.own_events(),
		"slots": lambda: harness.repository.slots(),
		"event": lambda: harness.repository.event(event),
		"items": lambda: harness.repository.items(event),
		"item": lambda: harness.repository.item(item),
		"grid_fingerprint": lambda: harness.repository.grid_fingerprint(),
		"name_taken": lambda: harness.repository.name_taken("Libre", None),
		"sequence_name": lambda: harness.repository.sequence_name(sequence),
		"sequence": lambda: harness.repository.sequence(sequence),
		"sequence_of_item": lambda: harness.repository.sequence_of_item(sequence_item),
		"sequence_and_bank_names": lambda: harness.repository.sequence_and_bank_names(sequence, bank),
		"event_public_name": lambda: harness.repository.event_public_name(event),
		"event_properties": lambda: harness.repository.event_properties(event),
		"bank_properties": lambda: harness.repository.bank_properties(bank),
		"banks_named": lambda: harness.repository.banks_named(["Accroche"]),
		"present_sequence_name": lambda: harness.repository.present_sequence_name(sequence),
		"bank_name": lambda: harness.repository.bank_name(bank),
		"feed_stream": lambda: harness.repository.feed_stream(ABSENT),
		"sequence_names": lambda: harness.repository.sequence_names(sequence),
		"public_context": lambda: harness.repository.public_context(event, sequence, bank, ABSENT),
	}

	for name, read in reads.items():
		read()
		if harness.connection is not None:
			assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE, name


def test_empreinte_ne_laisse_aucune_transaction_ouverte(harness: Harness) -> None:
	"""Sans transaction autour de la lecture, la connexion reste « idle in transaction » après l'empreinte, et les
	écritures suivantes ne sont jamais validées. Le dépôt en mémoire n'a pas de connexion : rien à vérifier."""
	harness.repository.grid_fingerprint()

	if harness.connection is not None:
		assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE


def test_nom_pris_par_une_autre_sequence(harness: Harness) -> None:
	harness.add_sequence("Accroche", False)

	assert harness.repository.name_taken("Accroche", None) is True


def test_nom_libre_n_est_pas_pris(harness: Harness) -> None:
	harness.add_sequence("Accroche", False)

	assert harness.repository.name_taken("Libre", None) is False


def test_sequence_garde_son_propre_nom(harness: Harness) -> None:
	identifier = harness.add_sequence("Accroche", False)

	assert harness.repository.name_taken("Accroche", identifier) is False


def test_sequence_supprimee_ne_prend_pas_le_nom(harness: Harness) -> None:
	harness.add_sequence("Ancienne", True)

	assert harness.repository.name_taken("Ancienne", None) is False


def test_lecture_dans_la_transaction_de_lappelant_ne_la_ferme_pas(harness: Harness) -> None:
	"""La fiche appelle name_taken dans sa transaction d'enregistrement : la lecture ouvre un point de reprise, et ne
	ferme pas la transaction de l'appelant. Le dépôt en mémoire n'a pas de connexion : rien à vérifier."""
	connection = harness.connection
	if connection is None:
		return
	with connection.transaction():
		connection.execute("SET LOCAL machincast.probe = 'ouvert'")
		harness.repository.name_taken("Libre", None)
		assert connection.info.transaction_status == psycopg.pq.TransactionStatus.INTRANS
		assert connection.execute("SELECT current_setting('machincast.probe')").fetchone() == ("ouvert",)
	assert connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE


def test_banques_par_leur_nom_sans_les_absentes_ni_les_supprimees(harness: Harness) -> None:
	"""https://github.com/dascritch/machincast/issues/1155"""
	station = harness.add_bank("Station")
	harness.add_bank("Ancienne", deleted=True)
	assert harness.repository.banks_named(["Station", "Ancienne", "Inconnue"]) == {"Station": station}
	assert harness.repository.banks_named([]) == {}


def test_proprietes_dune_banque_et_dun_evenement(harness: Harness) -> None:
	bank = harness.add_bank("Station", properties={"essai": {"cible": -23}})
	event = harness.add_event("Continue", properties={"essai": True})
	assert harness.repository.bank_properties(bank) == {"essai": {"cible": -23}}
	assert harness.repository.event_properties(event) == {"essai": True}
	assert (harness.repository.bank_properties(ABSENT), harness.repository.event_properties(ABSENT)) == ({}, {})

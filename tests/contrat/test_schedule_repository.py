"""Suite de contrat du dépôt de l'ordonnanceur (https://github.com/dascritch/machincast/issues/773).

Une seule suite, jouée sur les deux adaptateurs : le dépôt en mémoire et PostgresRepository, contre un vrai PostgreSQL
lancé par Testcontainers, avec les migrations et les rôles, et la lecture endossant machincast_player comme en
production. Un poste sans Docker ignore la suite PostgreSQL, avec un message ; jamais un échec.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, LiteralString

import psycopg
import pytest
from psycopg.types.json import Jsonb

from machincast.database import apply_migrations
from machincast.player.schedule_postgres import PostgresRepository
from machincast.player.schedule_repository import ScheduleRepository
from tests.doubles.schedule import InMemoryRepository

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
ABSENT = 999_999


@dataclass
class Facts:
	"""Ce que les plugins savent d'un candidat (https://github.com/dascritch/machincast/issues/1155), à créer dans chaque adaptateur."""

	bank: Callable[[str, dict[str, Any], bool], int]
	event: Callable[[dict[str, Any]], int]
	sound: Callable[[timedelta | None], int]


@dataclass
class Harness:
	"""Un adaptateur, et le moyen de créer les banques qu'il doit lire. La connexion, pour l'adaptateur PostgreSQL."""

	repository: ScheduleRepository
	add_bank: Callable[[str, bool], int]
	add_sequence: Callable[[str, bool], int]
	facts: Facts
	connection: psycopg.Connection | None = None


@pytest.fixture
def memory_harness() -> Iterator[Harness]:
	repository = InMemoryRepository()
	identifiers = iter(range(1, 1000))

	def add_bank(name: str, no_repeat: bool) -> int:
		identifier = next(identifiers)
		if no_repeat:
			repository.marked[identifier] = name
		return identifier

	def add_sequence(name: str, deleted: bool) -> int:
		identifier = next(identifiers)
		repository.add_sequence(identifier, name, deleted=deleted)
		return identifier

	def bank(name: str, properties: dict[str, Any], deleted: bool) -> int:
		identifier = next(identifiers)
		repository.add_bank(identifier, name, properties, deleted=deleted)
		return identifier

	def event(properties: dict[str, Any]) -> int:
		identifier = next(identifiers)
		repository.set_event_properties(identifier, properties)
		return identifier

	def sound(duration: timedelta | None) -> int:
		identifier = next(identifiers)
		if duration is not None:
			repository.set_duration(identifier, duration)
		return identifier

	yield Harness(repository=repository, add_bank=add_bank, add_sequence=add_sequence, facts=Facts(bank, event, sound))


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

			def add_bank(name: str, no_repeat: bool) -> int:
				row = owner.execute(
					"INSERT INTO banks (internal_name, mode, no_repeat) VALUES (%s, 'random', %s) RETURNING id",
					(name, no_repeat),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_sequence(name: str, deleted: bool) -> int:
				row = owner.execute(
					"INSERT INTO sequences (internal_name, deleted_at) VALUES (%s, CASE WHEN %s THEN now() END)"
					" RETURNING id",
					(name, deleted),
				).fetchone()
				assert row is not None
				return int(row[0])

			def created(query: LiteralString, values: tuple[object, ...]) -> int:
				row = owner.execute(query, values).fetchone()
				assert row is not None
				return int(row[0])

			def bank(name: str, properties: dict[str, Any], deleted: bool) -> int:
				return created(
					"INSERT INTO banks (internal_name, mode, properties, deleted_at)"
					" VALUES (%s, 'random', %s, CASE WHEN %s THEN now() END) RETURNING id",
					(name, Jsonb(properties), deleted),
				)

			def event(properties: dict[str, Any]) -> int:
				return created(
					"INSERT INTO events (internal_name, priority, properties)"
					" VALUES ('Continue', 'background_programming', %s) RETURNING id",
					(Jsonb(properties),),
				)

			def sound(duration: timedelta | None) -> int:
				if duration is None:
					return created(
						"INSERT INTO sounds (type, stream_url) VALUES ('stream', 'https://flux.example/a') RETURNING id",
						(),
					)
				return created(
					"INSERT INTO sounds (type, location, duration) VALUES ('file', '/a.flac', %s) RETURNING id",
					(duration,),
				)

			yield Harness(
				repository=PostgresRepository(player, None),
				add_bank=add_bank,
				add_sequence=add_sequence,
				facts=Facts(bank, event, sound),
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


def test_les_lectures_ne_laissent_aucune_transaction_ouverte(harness: Harness) -> None:
	"""Chaque lecture ferme sa transaction, appelée seule comme dans une transaction de l'appelant : la connexion de la
	diffusion reste inactive, et ce qu'elle écrit ensuite est validé. Le dépôt en mémoire n'a pas de connexion."""
	bank = harness.add_bank("Accroche", False)
	reads: dict[str, Callable[[], object]] = {
		"has_no_repeat": lambda: harness.repository.has_no_repeat(bank),
		"grid": lambda: harness.repository.grid(),
		"event": lambda: harness.repository.event(ABSENT),
		"items": lambda: harness.repository.items(ABSENT),
		"item": lambda: harness.repository.item(ABSENT),
		"grid_fingerprint": lambda: harness.repository.grid_fingerprint(),
		"sequence_name": lambda: harness.repository.sequence_name(ABSENT),
		"sequence_and_bank_names": lambda: harness.repository.sequence_and_bank_names(ABSENT, bank),
		"event_public_name": lambda: harness.repository.event_public_name(ABSENT),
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
	station = harness.facts.bank("Station", {}, False)
	harness.facts.bank("Ancienne", {}, True)
	assert harness.repository.banks_named(["Station", "Ancienne", "Inconnue"]) == {"Station": station}
	assert harness.repository.banks_named([]) == {}


def test_proprietes_dune_banque_et_dun_evenement(harness: Harness) -> None:
	bank = harness.facts.bank("Station", {"essai": {"cible": -23}}, False)
	event = harness.facts.event({"essai": True})
	assert harness.repository.bank_properties(bank) == {"essai": {"cible": -23}}
	assert harness.repository.event_properties(event) == {"essai": True}
	assert (harness.repository.bank_properties(ABSENT), harness.repository.event_properties(ABSENT)) == ({}, {})


def test_duree_dun_sonore_et_aucune_pour_un_stream(harness: Harness) -> None:
	file = harness.facts.sound(timedelta(minutes=3))
	stream = harness.facts.sound(None)
	found = [harness.repository.sound_duration(sound) for sound in (file, stream, ABSENT)]
	assert found == [timedelta(minutes=3), None, None]

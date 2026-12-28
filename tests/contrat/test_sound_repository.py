"""Suite de contrat du dépôt des sonores (https://github.com/dascritch/machincast/issues/772).

Une seule suite, jouée sur les deux adaptateurs : le dépôt en mémoire et PostgresRepository, contre un vrai PostgreSQL
lancé par Testcontainers, avec les migrations et les rôles, et la lecture endossant machincast_player comme en
production. Un poste sans Docker ignore la suite PostgreSQL, avec un message ; jamais un échec.
"""

import uuid
from collections.abc import Callable, Collection, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Protocol, cast

import psycopg
import pytest

from machincast.database import apply_migrations
from machincast.player.airplay_repository import Play
from machincast.player.broadcast_types import WITHOUT_DEFECTS, Parameters
from machincast.player.history import IN_DATABASE, History, PlannedHistory
from machincast.player.rundown import Choice
from machincast.player.sound_postgres import PostgresRepository
from machincast.player.sound_repository import SoundRepository
from machincast.randomness import create_randomness
from tests.doubles.airplay import InMemoryRepository as InMemoryAirplay
from tests.doubles.sound import InMemoryRepository

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat_sounds"
ABSENT = 999_999


class AddSound(Protocol):
	"""Enregistre un sonore ; son emplacement par défaut est /path/<nom>.flac, factice pour la base."""

	def __call__(
		self,
		name: str,
		bank: int | None = None,
		location: str | None = None,
		*,
		duration: timedelta | None = timedelta(seconds=60),
		title: str | None = None,
		deleted: bool = False,
	) -> int: ...


@dataclass
class Harness:
	"""Un adaptateur et les méthodes pour peupler ses données."""

	repository: SoundRepository
	add_sound: AddSound
	add_bank: Callable[[str], int]
	expire: Callable[[int], None]
	"""Le sonore a passé sa fin de diffusion, comme une diffusion close en base."""
	add_event: Callable[[str], int]
	"""Un événement de la grille, sans date : un fil permanent."""
	add_listed_file: Callable[[int, int], None]
	"""Place un sonore dans la liste d'un événement, en dernière position."""
	connection: psycopg.Connection | None = None
	"""La connexion de lecture, pour l'adaptateur PostgreSQL : le chemin par la connexion est comparé à celui des dépôts."""


@pytest.fixture
def memory_harness() -> Iterator[Harness]:
	repository = InMemoryRepository()
	sound_ids = iter(range(1, 1000))
	bank_ids = iter(range(1, 1000))

	def add_sound(
		name: str,
		bank: int | None = None,
		location: str | None = None,
		*,
		duration: timedelta | None = timedelta(seconds=60),
		title: str | None = None,
		deleted: bool = False,
	) -> int:
		sound_id = next(sound_ids)
		path = (location) or (f"/path/{name}.flac")
		repository.add_sound(sound_id, location=path, bank=bank, duration=duration, title=title, deleted=deleted)
		# Ce que la base saurait du sonore : une durée de 60 s, sans crossfade.
		repository.set_play_parameters(
			sound_id,
			Parameters(
				duration=timedelta(seconds=60),
				start_crossfade=timedelta(0),
				end_crossfade=timedelta(0),
				location=path,
			),
			path=path,
		)
		return sound_id

	event_ids = iter(range(1, 1000))

	def add_bank(_name: str) -> int:
		return next(bank_ids)

	def add_event(_name: str) -> int:
		return next(event_ids)

	def add_listed_file(event: int, sound: int) -> None:
		record = repository.file_on_record(sound)
		location = None
		if record is not None:
			location = record.location
		repository.add_listed_file(event, sound, location)

	yield Harness(
		repository=repository,
		add_sound=add_sound,
		add_bank=add_bank,
		expire=repository.expire,
		add_event=add_event,
		add_listed_file=add_listed_file,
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

			def add_bank(name: str) -> int:
				row = owner.execute(
					"INSERT INTO banks (internal_name, mode) VALUES (%s, 'random') RETURNING id",
					(name,),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_sound(
				name: str,
				bank: int | None = None,
				location: str | None = None,
				*,
				duration: timedelta | None = timedelta(seconds=60),
				title: str | None = None,
				deleted: bool = False,
			) -> int:
				row = owner.execute(
					"INSERT INTO sounds (type, location, state, duration, title, deleted_at)"
					" VALUES ('file', %s, 'active', %s, %s, CASE WHEN %s THEN now() END) RETURNING id",
					((location) or (f"/path/{name}.flac"), duration, title, deleted),
				).fetchone()
				assert row is not None
				sound_id = int(row[0])
				if bank is not None:
					owner.execute(
						"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, "
						"(SELECT COALESCE(MAX(position), 0) + 1 FROM bank_sounds WHERE bank_id = %s))",
						(bank, sound_id, bank),
					)
				return sound_id

			def expire(sound: int) -> None:
				owner.execute(
					"UPDATE sounds SET broadcast_start = '2025-01-01', broadcast_end = '2025-06-01' WHERE id = %s",
					(sound,),
				)

			def add_event(name: str) -> int:
				row = owner.execute(
					"INSERT INTO events (internal_name, priority) VALUES (%s, 'background_programming') RETURNING id",
					(name,),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_listed_file(event: int, sound: int) -> None:
				owner.execute(
					"INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, "
					"(SELECT COALESCE(MAX(position), 0) + 1 FROM event_items WHERE event_id = %s), %s)",
					(event, event, sound),
				)

			yield Harness(
				repository=PostgresRepository(player),
				add_sound=add_sound,
				add_bank=add_bank,
				expire=expire,
				add_event=add_event,
				add_listed_file=add_listed_file,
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


def test_sonore_absent_ne_rend_rien(harness: Harness) -> None:
	assert harness.repository.file_on_record(ABSENT) is None
	assert harness.repository.health(ABSENT) is None


def test_duree_dun_sonore(harness: Harness) -> None:
	sound = harness.add_sound("f1")
	long_sound = harness.add_sound("f2", duration=timedelta(seconds=90))
	without_duration = harness.add_sound("f3", duration=None)

	assert harness.repository.sound_duration(sound) == timedelta(seconds=60)
	assert harness.repository.sound_duration(long_sound) == timedelta(seconds=90)
	assert harness.repository.sound_duration(without_duration) is None
	assert harness.repository.sound_duration(ABSENT) is None


def test_les_lectures_ne_laissent_aucune_transaction_ouverte(harness: Harness, tmp_path: Path) -> None:
	"""Une lecture hors transaction laisse la connexion « idle in transaction » : tout ce que la diffusion écrit
	ensuite, passages et log, n'est jamais validé. Chaque lecture ferme donc la sienne. Le dépôt en mémoire n'a pas de
	connexion : rien à vérifier."""
	audio = tmp_path / "f1.flac"
	audio.write_bytes(b"son")
	bank = harness.add_bank("Accroche")
	sound = harness.add_sound("f1", bank=bank, location=str(audio))
	event = harness.add_event("Continue")
	harness.add_listed_file(event, sound)
	choice = cast(Choice, SimpleNamespace(sound=sound, bank=None))
	airplay = InMemoryAirplay()
	instant = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)
	reads: dict[str, Callable[[], object]] = {
		"health": lambda: harness.repository.health(sound),
		"file_on_record": lambda: harness.repository.file_on_record(sound),
		"needs_audit": lambda: harness.repository.needs_audit(sound),
		"sound_properties": lambda: harness.repository.sound_properties(sound),
		"sound_duration": lambda: harness.repository.sound_duration(sound),
		"sound_name": lambda: harness.repository.sound_name(sound),
		"present_sound_name": lambda: harness.repository.present_sound_name(sound),
		"listed_files": lambda: harness.repository.listed_files([event]),
		"playable_sound": lambda: harness.repository.playable_sound(sound, instant, airplay, IN_DATABASE),
		"choose_sound": lambda: harness.repository.choose_sound(
			bank, instant, create_randomness(0), frozenset(), airplay, IN_DATABASE
		),
		"reading_parameters": lambda: harness.repository.reading_parameters(choice, WITHOUT_DEFECTS, None),
		"play_parameters": lambda: harness.repository.play_parameters(choice, WITHOUT_DEFECTS, None, IN_DATABASE),
	}

	for name, read in reads.items():
		read()
		if harness.connection is not None:
			assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE, name


def test_noms_dun_sonore(harness: Harness) -> None:
	titled = harness.add_sound("f1", title="Le titre")
	plain = harness.add_sound("f2")
	deleted = harness.add_sound("f3", title="Ancien titre", deleted=True)

	assert harness.repository.sound_name(titled) == "Le titre"
	assert harness.repository.present_sound_name(titled) == "Le titre"
	assert harness.repository.sound_name(plain) == "/path/f2.flac"
	assert harness.repository.present_sound_name(plain) == "/path/f2.flac"
	assert harness.repository.sound_name(deleted) == "Ancien titre"
	assert harness.repository.present_sound_name(deleted) is None
	assert harness.repository.sound_name(ABSENT) is None
	assert harness.repository.present_sound_name(ABSENT) is None


def test_sonore_enregistre_rend_ses_informations_et_sa_sante(harness: Harness) -> None:
	sound = harness.add_sound("f1")

	file_record = harness.repository.file_on_record(sound)
	assert file_record is not None
	assert file_record.location == "/path/f1.flac"

	health = harness.repository.health(sound)
	assert health is not None
	assert health.sound_type == "file"
	assert health.state == "active"


def test_sonore_jouable_et_choix_dans_banque(harness: Harness) -> None:
	bank = harness.add_bank("Accroche")
	sound = harness.add_sound("f2", bank=bank)
	airplay = InMemoryAirplay()
	instant = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)
	randomness = create_randomness(0)

	assert harness.repository.playable_sound(sound, instant, airplay, IN_DATABASE) is True
	chosen = harness.repository.choose_sound(bank, instant, randomness, frozenset(), airplay, IN_DATABASE)
	assert chosen == sound


def test_sonore_expire_n_est_pas_jouable_ni_choisi(harness: Harness) -> None:
	"""Un sonore dont la fin de diffusion est passée ne passe pas à l'antenne, ni placé dans un événement, ni tiré
	dans une banque. Sans ce cas, le chemin des dépôts le laissait passer."""
	bank = harness.add_bank("Accroche")
	sound = harness.add_sound("f5", bank=bank)
	harness.expire(sound)
	airplay = InMemoryAirplay()
	instant = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)

	assert harness.repository.playable_sound(sound, instant, airplay, IN_DATABASE) is False
	assert (
		harness.repository.choose_sound(bank, instant, create_randomness(0), frozenset(), airplay, IN_DATABASE) is None
	)


def test_lecture_dun_sonore_rend_parametres_et_voie(harness: Harness, tmp_path: Path) -> None:
	"""play_parameters rend les Parameters du choix et le chemin de sa voie ; un fichier présent est joué."""
	audio = tmp_path / "f4.flac"
	audio.write_bytes(b"son")
	sound = harness.add_sound("f4", location=str(audio))
	# read_parameters et play_parameters ne lisent du choix que le sonore et sa banque.
	choice = cast(Choice, SimpleNamespace(sound=sound, bank=None))

	played = harness.repository.play_parameters(choice, WITHOUT_DEFECTS, None, IN_DATABASE)

	assert played is not None
	assert played.parameters.duration == timedelta(seconds=60)
	assert played.parameters.stream is False
	assert played.path is not None
	assert Path(played.path) == audio


def test_reservation_lit_les_parametres_sans_controler_le_fichier(harness: Harness, tmp_path: Path) -> None:
	"""reading_parameters rend les Parameters du choix sans toucher au fichier : un fichier absent ne l'empêche pas."""
	sound = harness.add_sound("f5", location=str(tmp_path / "absent.flac"))
	choice = cast(Choice, SimpleNamespace(sound=sound, bank=None))

	parameters = harness.repository.reading_parameters(choice, WITHOUT_DEFECTS, None)

	assert parameters.duration == timedelta(seconds=60)
	assert parameters.stream is False


def test_fichiers_listes_par_evenement_dans_l_ordre_de_la_liste(harness: Harness) -> None:
	"""listed_files rend, par événement, les sonores placés dans sa liste, dans l'ordre de la liste ; un événement
	sans fichier rend une liste vide."""
	first = harness.add_sound("f1")
	second = harness.add_sound("f2")
	event = harness.add_event("Continue")
	empty = harness.add_event("Vide")
	harness.add_listed_file(event, first)
	harness.add_listed_file(event, second)

	found = harness.repository.listed_files([event, empty])

	assert found[event] == [(first, "/path/f1.flac"), (second, "/path/f2.flac")]
	assert found[empty] == []


def test_fichier_sans_audit_est_a_analyser(harness: Harness) -> None:
	sound = harness.add_sound("f1")
	assert harness.repository.needs_audit(sound) is True


def test_sonore_absent_n_est_pas_a_analyser(harness: Harness) -> None:
	assert harness.repository.needs_audit(ABSENT) is False


def test_transaction_sur_sound_repository(harness: Harness) -> None:
	sound = harness.add_sound("f3")

	with harness.repository.transaction():
		file_record = harness.repository.file_on_record(sound)
		assert file_record is not None
		assert file_record.location == "/path/f3.flac"


class SansHistorique:
	"""Un historique sans aucun passage : la base n'est pas lue, seuls les passages prévus comptent."""

	def plays(self, connection: object, sounds: Collection[int]) -> dict[int, int]:
		return dict.fromkeys(sounds, 0)

	def played_via_bank(self, connection: object, bank: int) -> list[int]:
		return []


def passage_prevu(sound: int, bank: int, instant: datetime) -> Play:
	return Play(id=uuid.uuid4(), sound=sound, bank=bank, event=None, item=None, start=instant)


def test_prevision_sur_deux_creneaux_saute_le_sonore_deja_prevu(harness: Harness) -> None:
	"""Une prévision voit les passages prévus : le second créneau d'une banque ne reprend pas le sonore du premier.
	Sans cela, l'adaptateur gardait l'historique fixé à sa création, et chaque créneau prenait le même sonore."""
	bank = harness.add_bank("Accroche")
	first = harness.add_sound("f6", bank=bank)
	second = harness.add_sound("f7", bank=bank)
	airplay = InMemoryAirplay()
	instant = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)
	prevision = PlannedHistory(
		cast(History, SansHistorique()),
		planned_list=[passage_prevu(first, bank, instant)],
	)

	chosen = harness.repository.choose_sound(bank, instant, create_randomness(0), frozenset(), airplay, prevision)

	assert chosen == second

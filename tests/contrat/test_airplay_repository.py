"""Suite de contrat du dépôt de l'historique de diffusion (https://github.com/dascritch/machincast/issues/772).

Une seule suite, jouée sur les deux adaptateurs : le dépôt en mémoire et PostgresRepository, contre un vrai PostgreSQL
lancé par Testcontainers, avec les migrations et les rôles, et la lecture endossant machincast_player comme en
production. Un poste sans Docker ignore la suite PostgreSQL, avec un message ; jamais un échec.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime

import psycopg
import pytest

from machincast.database import apply_migrations
from machincast.player.airplay_postgres import PostgresRepository
from machincast.player.airplay_repository import AirplayRepository, PlayStart
from tests.doubles.airplay import InMemoryRepository

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat_airplay"


@dataclass
class Harness:
	"""Un adaptateur et les méthodes pour peupler ses données."""

	repository: AirplayRepository
	add_sound: Callable[[str], int]
	add_event: Callable[[str], int]
	add_bank: Callable[[str], int]
	add_item: Callable[[int, int], int]
	add_stream: Callable[[str], int]
	connection: psycopg.Connection | None = None
	"""La connexion de la diffusion, pour l'adaptateur PostgreSQL."""


@pytest.fixture
def memory_harness() -> Iterator[Harness]:
	repository = InMemoryRepository()
	sound_ids = iter(range(1, 1000))
	event_ids = iter(range(1, 1000))
	bank_ids = iter(range(1, 1000))
	item_ids = iter(range(1, 1000))

	def add_sound(_name: str) -> int:
		return next(sound_ids)

	def add_event(_name: str) -> int:
		return next(event_ids)

	def add_bank(_name: str) -> int:
		return next(bank_ids)

	def add_item(_event: int, _sound: int) -> int:
		return next(item_ids)

	def add_stream(name: str) -> int:
		sound = add_sound(name)
		repository.declare_stream(sound)
		return sound

	yield Harness(
		repository=repository,
		add_sound=add_sound,
		add_event=add_event,
		add_bank=add_bank,
		add_item=add_item,
		add_stream=add_stream,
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

			def add_sound(name: str) -> int:
				row = owner.execute(
					"INSERT INTO sounds (type, location, state) VALUES ('file', %s, 'active') RETURNING id",
					(f"/path/{name}.flac",),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_event(name: str) -> int:
				row = owner.execute(
					"INSERT INTO events (internal_name, priority) VALUES (%s, 'background_programming') RETURNING id",
					(name,),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_bank(name: str) -> int:
				row = owner.execute(
					"INSERT INTO banks (internal_name, mode) VALUES (%s, 'random') RETURNING id",
					(name,),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_item(event: int, sound: int) -> int:
				row = owner.execute(
					"INSERT INTO event_items (event_id, sound_id, position) VALUES (%s, %s, 1) RETURNING id",
					(event, sound),
				).fetchone()
				assert row is not None
				return int(row[0])

			def add_stream(address: str) -> int:
				row = owner.execute(
					"INSERT INTO sounds (type, stream_url, state) VALUES ('stream', %s, 'active') RETURNING id",
					(address,),
				).fetchone()
				assert row is not None
				return int(row[0])

			yield Harness(
				repository=PostgresRepository(player),
				add_sound=add_sound,
				add_event=add_event,
				add_bank=add_bank,
				add_item=add_item,
				add_stream=add_stream,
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


def test_historique_vide_ne_rend_aucun_dernier_passage(harness: Harness) -> None:
	assert harness.repository.last_play() is None


def test_commencer_passage_enregistre_dernier_passage(harness: Harness) -> None:
	sound = harness.add_sound("f1")
	event = harness.add_event("Continue")
	item = harness.add_item(event, sound)
	start_time = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)

	start = PlayStart(sound=sound, bank=None, event=event, item=item, instant=start_time)
	play = harness.repository.begin_play(start)
	last = harness.repository.last_play()

	assert last is not None
	assert last.id == play.id
	assert last.event == event
	assert harness.repository.last_item(event, None) == item


def test_dernier_element_saute_un_passage_sans_element(harness: Harness) -> None:
	"""Un flux de feed passe sans élément : le dernier élément joué reste celui du passage précédent (https://github.com/dascritch/machincast/issues/530)."""
	sound = harness.add_sound("f5")
	stream = harness.add_stream("https://flux.example/feed")
	event = harness.add_event("E5")
	item = harness.add_item(event, sound)
	first_time = datetime(2026, 10, 14, 20, 10, 0, tzinfo=UTC)
	second_time = datetime(2026, 10, 14, 20, 11, 0, tzinfo=UTC)

	harness.repository.begin_play(PlayStart(sound=sound, bank=None, event=event, item=item, instant=first_time))
	harness.repository.begin_play(PlayStart(sound=stream, bank=None, event=event, item=None, instant=second_time))

	assert harness.repository.last_item(event, None) == item


def test_fichiers_joues_ne_gardent_pas_les_flux(harness: Harness) -> None:
	"""Seuls les fichiers se rejouent : un flux joué dans la fenêtre n'est pas rendu (https://github.com/dascritch/machincast/issues/692)."""
	sound = harness.add_sound("f6")
	stream = harness.add_stream("https://flux.example/direct")
	event = harness.add_event("E6")
	window_start = datetime(2026, 10, 14, 20, 20, 0, tzinfo=UTC)
	file_time = datetime(2026, 10, 14, 20, 21, 0, tzinfo=UTC)
	stream_time = datetime(2026, 10, 14, 20, 22, 0, tzinfo=UTC)

	harness.repository.begin_play(PlayStart(sound=sound, bank=None, event=event, item=None, instant=file_time))
	harness.repository.begin_play(PlayStart(sound=stream, bank=None, event=event, item=None, instant=stream_time))

	assert harness.repository.played_files(event, window_start, None) == [sound]


def test_terminer_passage_avec_incident(harness: Harness) -> None:
	sound = harness.add_sound("f2")
	event = harness.add_event("Continue")
	start_time = datetime(2026, 10, 14, 20, 1, 0, tzinfo=UTC)
	end_time = datetime(2026, 10, 14, 20, 1, 10, tzinfo=UTC)

	start = PlayStart(sound=sound, bank=None, event=event, item=None, instant=start_time)
	play = harness.repository.begin_play(start)
	harness.repository.finish_play(play, end_time, error="lecture bloquée", kind="lecture bloquée")

	last = harness.repository.last_play()
	assert last is not None
	assert last.id == play.id


def test_compteur_de_lectures_par_sonore(harness: Harness) -> None:
	sound1 = harness.add_sound("s1")
	sound2 = harness.add_sound("s2")
	event = harness.add_event("E1")
	start_time = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)

	harness.repository.begin_play(PlayStart(sound=sound1, bank=None, event=event, item=None, instant=start_time))
	counts = harness.repository.plays([sound1, sound2])

	assert counts[sound1] == 1
	assert counts[sound2] == 0


def test_transaction_annulee_ne_laisse_aucune_ecriture(harness: Harness) -> None:
	sound = harness.add_sound("f3")
	event = harness.add_event("E2")
	start_time = datetime(2026, 10, 14, 20, 2, 0, tzinfo=UTC)
	start = PlayStart(sound=sound, bank=None, event=event, item=None, instant=start_time)

	with pytest.raises(RuntimeError), harness.repository.transaction():
		harness.repository.begin_play(start)
		raise RuntimeError("annulation demandée")

	assert harness.repository.last_play() is None


def test_chaque_operation_laisse_la_connexion_inactive(harness: Harness) -> None:
	"""Lectures comme écritures ferment leur transaction : une connexion laissée « idle in transaction » garde les
	passages et le log de la diffusion sans jamais les valider. Le dépôt en mémoire n'a pas de connexion."""
	sound = harness.add_sound("f4")
	event = harness.add_event("E3")
	bank = harness.add_bank("Accroche")
	start_time = datetime(2026, 10, 14, 20, 3, 0, tzinfo=UTC)
	end_time = datetime(2026, 10, 14, 20, 4, 0, tzinfo=UTC)
	play = harness.repository.begin_play(PlayStart(sound=sound, bank=None, event=event, item=None, instant=start_time))
	operations: dict[str, Callable[[], object]] = {
		"record": lambda: harness.repository.record("info", "test", "message", start_time, sound=sound),
		"finish_play": lambda: harness.repository.finish_play(play, end_time),
		"close_unfinished": lambda: harness.repository.close_unfinished(end_time),
		"expire": lambda: harness.repository.expire(end_time, sound),
		"last_play": lambda: harness.repository.last_play(),
		"last_item": lambda: harness.repository.last_item(event, None),
		"last_play_of_banks": lambda: harness.repository.last_play_of_banks([bank]),
		"plays": lambda: harness.repository.plays([sound]),
		"played_via_bank": lambda: harness.repository.played_via_bank(bank),
		"played_files": lambda: harness.repository.played_files(event, start_time, None),
	}

	if harness.connection is not None:
		assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE, "begin_play"
	for name, operation in operations.items():
		operation()
		if harness.connection is not None:
			assert harness.connection.info.transaction_status == psycopg.pq.TransactionStatus.IDLE, name

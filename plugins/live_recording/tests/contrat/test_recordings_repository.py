"""Suite de contrat du port de l'enregistrement du direct (https://github.com/dascritch/machincast/issues/733).

La même suite se joue sur la doublure en mémoire et sur PostgresRecordings, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, aux rôles de Machin cast et de Machin interface. Un poste sans Docker ignore la
moitié PostgreSQL, avec un message.
"""

import json
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_live_recording.recordings import Settings, Source  # noqa: E402
from machincast_live_recording.recordings_postgres import PostgresRecordings  # noqa: E402
from machincast_live_recording.recordings_repository import RecordingsRepository  # noqa: E402
from recording_doubles import InMemoryRecordings  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared.feed_access import BASIC, HEADER, Authentication, with_authentication  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
KEY = "la clé des secrets de ce contrat"
NOON = datetime(2026, 10, 20, 12, tzinfo=UTC)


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


@dataclass
class Harness:
	repository: RecordingsRepository
	add_feed: Callable[[str], int]
	protect: Callable[[int, Authentication], None]
	add_sound: Callable[[int | None], int]
	add_bank: Callable[[str], None]
	role: Callable[[str], object]
	"""Le binaire qui lit : Machin cast, ou Machin interface."""


def _postgres(connection: psycopg.Connection) -> Harness:
	def one(query: str, *values: object) -> int:
		found = connection.execute(query, values).fetchone()  # type: ignore[call-overload]
		assert found is not None
		return int(found[0])

	def add_feed(name: str) -> int:
		query = "INSERT INTO feeds (name, url, properties) VALUES (%s, %s, '{\"autre\": 1}') RETURNING id"
		return one(query, name, f"https://flux.exemple/{name}")

	def protect(feed: int, authentication: Authentication) -> None:
		properties = with_authentication(connection, {}, authentication, KEY)
		connection.execute("UPDATE feeds SET properties = %s WHERE id = %s", (json.dumps(properties), feed))

	def add_sound(feed: int | None) -> int:
		if feed is None:
			return one("INSERT INTO sounds (type, stream_url) VALUES ('stream', 'https://flux.exemple/x') RETURNING id")
		return one("INSERT INTO sounds (type, feed_id) VALUES ('stream', %s) RETURNING id", feed)

	def add_bank(directory: str) -> None:
		query = "INSERT INTO banks (internal_name, mode) VALUES (%s, 'random') RETURNING id"
		bank = one(query, f"Banque {directory}")
		connection.execute("INSERT INTO bank_directories (bank_id, directory) VALUES (%s, %s)", (bank, directory))

	def role(name: str) -> object:
		return connection.execute(f"SET ROLE machincast_{name}")  # type: ignore[call-overload]

	return Harness(PostgresRecordings(connection, KEY), add_feed, protect, add_sound, add_bank, role)


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		memory = InMemoryRecordings()
		return Harness(memory, memory.add_feed, memory.protect, memory.add_sound, memory.add_bank, lambda _name: None)
	return _postgres(request.getfixturevalue("connection"))


def test_sans_reglage_rien_ne_s_enregistre(harness: Harness) -> None:
	harness.role("cast")

	assert harness.repository.settings() == Settings()
	assert harness.repository.settings().feeds == ()


def test_ce_que_l_interface_regle_machin_cast_le_lit(harness: Harness) -> None:
	chosen = Settings((2, 5), "/srv/enregistrements", ".mp3", 128)
	harness.role("interface")
	harness.repository.write_settings(Settings((1,), "/srv", ".ogg", 256))
	harness.repository.write_settings(chosen)
	harness.role("cast")

	assert harness.repository.settings() == chosen


def test_machin_cast_sait_quel_feed_suit_un_sonore(harness: Harness) -> None:
	studio = harness.add_feed("Studio")
	followed, alone = harness.add_sound(studio), harness.add_sound(None)
	harness.role("cast")

	found = [harness.repository.feed_of(sound) for sound in (followed, alone, 999_999)]
	assert found == [studio, None, None]


def test_machin_cast_lit_le_mot_de_passe_d_un_feed(harness: Harness) -> None:
	studio, relay, free = harness.add_feed("Studio"), harness.add_feed("Relais"), harness.add_feed("Libre")
	account = Authentication(BASIC, "radio", secret="café")
	token = Authentication(HEADER, header="Authorization", secret="Bearer 1234")
	harness.protect(studio, account)
	harness.protect(relay, token)
	harness.role("cast")

	found = [harness.repository.authentication(feed) for feed in (studio, relay, free, 999_999)]
	assert found == [account, token, None, None]


def test_l_interface_propose_les_feeds_par_nom(harness: Harness) -> None:
	studio = harness.add_feed("Studio")
	relay = harness.add_feed("Relais")
	harness.role("interface")

	assert harness.repository.sources() == [Source(relay, "Relais"), Source(studio, "Studio")]


def test_l_interface_lit_les_repertoires_des_banques(harness: Harness) -> None:
	for directory in ("/srv/musique", "/srv/jingles"):
		harness.add_bank(directory)
	harness.role("interface")

	assert harness.repository.bank_directories() == ["/srv/jingles", "/srv/musique"]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_une_autre_cle_ne_donne_pas_le_mot_de_passe(connection: psycopg.Connection) -> None:
	harness = _postgres(connection)
	studio = harness.add_feed("Studio")
	harness.protect(studio, Authentication(BASIC, "radio", secret="café"))
	harness.role("cast")

	for key in (None, "une autre clé"):
		assert PostgresRecordings(connection, key).authentication(studio) == Authentication(BASIC, "radio")


def test_machin_cast_note_un_incident(connection: psycopg.Connection) -> None:
	connection.execute("SET ROLE machincast_cast")
	PostgresRecordings(connection, None).note_incident("« Studio » ne s'enregistre pas", NOON)
	connection.execute("RESET ROLE")

	found = connection.execute("SELECT level::text, kind, message, logged_at FROM log").fetchall()
	assert found == [("incident", "recording failed", "« Studio » ne s'enregistre pas", NOON)]

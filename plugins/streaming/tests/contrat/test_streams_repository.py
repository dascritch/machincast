"""Suite de contrat du port de la diffusion en stream (https://github.com/dascritch/machincast/issues/920).

La même suite se joue sur la doublure en mémoire et sur PostgresStreams, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur ; les derniers tests vérifient les rôles de Machin player et de l'interface.
Un poste sans Docker ignore la moitié PostgreSQL, avec un message.
"""

import sys
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_streaming import states  # noqa: E402
from machincast_streaming.destinations import OGG, VBR, Destination  # noqa: E402
from machincast_streaming.states import State  # noqa: E402
from machincast_streaming.streams_postgres import PostgresStreams  # noqa: E402
from machincast_streaming.streams_repository import PasswordLost, StreamsRepository  # noqa: E402
from streams_doubles import InMemoryStreams  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared.parameters import MissingSecretKey, WrongSecretKey  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
KEY = "clé de test des secrets"
NOON = datetime(2026, 12, 1, 12, tzinfo=UTC)
MAIN = Destination(
	"principal",
	"https://relais.example:8443/radio.ogg",
	"moi",
	"hackme",
	OGG,
	VBR,
	160,
	active=False,
	stream_name="Radio É",
	latin1_titles=True,
	output_url="https://ecoute.example/radio",
	retry_delay=5,
	max_attempts=7,
	alert=False,
	outage_delay=90,
)
OPEN = Destination("ouvert", "http://relais.example/radio.mp3")
"""Une destination sans mot de passe."""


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


@pytest.fixture(params=["memoire", "postgresql"])
def repository(request: pytest.FixtureRequest) -> StreamsRepository:
	if request.param == "memoire":
		return InMemoryStreams()
	return PostgresStreams(request.getfixturevalue("connection"))


def test_les_destinations_se_relisent_par_nom(repository: StreamsRepository) -> None:
	assert repository.destinations(KEY) == []
	repository.save(MAIN, KEY)
	repository.save(OPEN, KEY)

	assert repository.destinations(KEY) == [OPEN, MAIN]


def test_sans_cle_les_mots_de_passe_ne_se_lisent_pas(repository: StreamsRepository) -> None:
	repository.save(MAIN, KEY)

	assert repository.destinations(None) == [replace(MAIN, password="")]
	assert (repository.password("principal", KEY), repository.password("principal", None)) == ("hackme", "")


def test_une_destination_sans_mot_de_passe_ou_inconnue_n_en_donne_pas(repository: StreamsRepository) -> None:
	repository.save(OPEN, None)

	assert (repository.password("ouvert", KEY), repository.password("inconnue", KEY)) == ("", "")


@pytest.mark.parametrize("key", [KEY, None])
def test_un_mot_de_passe_vide_garde_celui_enregistre(repository: StreamsRepository, key: str | None) -> None:
	repository.save(MAIN, KEY)

	repository.save(replace(MAIN, bitrate=96, password=""), key)

	assert repository.destinations(KEY) == [replace(MAIN, bitrate=96)]


def test_un_mot_de_passe_retape_remplace_l_ancien(repository: StreamsRepository) -> None:
	repository.save(MAIN, KEY)

	repository.save(replace(MAIN, password="nouveau"), KEY)

	assert repository.password("principal", KEY) == "nouveau"


@pytest.mark.parametrize("typed", ["", "nouveau"])
def test_une_destination_renommee_garde_son_mot_de_passe_ou_en_change(
	repository: StreamsRepository, typed: str
) -> None:
	repository.save(MAIN, KEY)
	repository.save(OPEN, KEY)

	repository.save(replace(MAIN, name="direct", password=typed), KEY, "principal")

	assert repository.destinations(KEY) == [replace(MAIN, name="direct", password=(typed) or ("hackme")), OPEN]


def test_renommee_sans_cle_son_mot_de_passe_serait_perdu(repository: StreamsRepository) -> None:
	repository.save(MAIN, KEY)
	repository.save(OPEN, None)

	with pytest.raises(PasswordLost):
		repository.save(replace(MAIN, name="direct", password=""), None, "principal")
	repository.save(replace(OPEN, name="libre"), None, "ouvert")

	assert repository.destinations(KEY) == [replace(OPEN, name="libre"), MAIN]


def test_un_mot_de_passe_ne_s_ecrit_pas_sans_cle(repository: StreamsRepository) -> None:
	with pytest.raises(MissingSecretKey):
		repository.save(MAIN, None)

	assert repository.destinations(None) == []


def test_une_autre_cle_ne_dechiffre_pas(repository: StreamsRepository) -> None:
	repository.save(MAIN, KEY)

	with pytest.raises(WrongSecretKey):
		repository.destinations("une autre clé")
	with pytest.raises(WrongSecretKey):
		repository.password("principal", "une autre clé")

	assert repository.destinations(KEY) == [MAIN]


def test_une_destination_retiree_part_seule(repository: StreamsRepository) -> None:
	repository.save(MAIN, KEY)
	repository.save(OPEN, KEY)

	repository.remove("principal")
	repository.remove("inconnue")

	assert repository.destinations(KEY) == [OPEN]


def test_l_etat_d_un_flux_remplace_le_precedent(repository: StreamsRepository) -> None:
	assert repository.states() == {}
	retry = State("principal", states.RETRY, 2, 3, "refusé", NOON + timedelta(seconds=5), alert=False, at=NOON)
	repository.write_state(State("principal", states.LIVE))
	repository.write_state(retry)
	repository.write_state(State("secours", states.LIVE, at=NOON))

	assert repository.states() == {"principal": retry, "secours": State("secours", states.LIVE, at=NOON)}
	assert repository.destinations(KEY) == []


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def _incidents(connection: psycopg.Connection) -> list[tuple[object, ...]]:
	return connection.execute("SELECT kind, message FROM log WHERE level = 'incident'").fetchall()


def test_un_mot_de_passe_est_chiffre_en_base(connection: psycopg.Connection) -> None:
	PostgresStreams(connection).save(MAIN, KEY)

	row = connection.execute("SELECT p::text FROM parameters p").fetchone()
	assert row is not None
	assert ("hackme" not in row[0]) and (b"hackme".hex() not in row[0])


def test_machin_player_lit_les_destinations_et_ecrit_etats_et_incidents(connection: psycopg.Connection) -> None:
	PostgresStreams(connection).save(MAIN, KEY)
	connection.execute("SET ROLE machincast_player")
	repository = PostgresStreams(connection)

	assert repository.destinations(KEY) == [MAIN]
	repository.write_state(State("principal", states.LIVE, at=NOON))
	repository.write_state(State("principal", states.STOPPED, at=NOON))
	repository.note_incident("stream failed", "« principal » : refusé", NOON)

	assert repository.states()["principal"].state == states.STOPPED
	connection.execute("RESET ROLE")
	assert _incidents(connection) == [("stream failed", "« principal » : refusé")]


def test_l_interface_regle_les_destinations_a_son_role(connection: psycopg.Connection) -> None:
	connection.execute("SET ROLE machincast_interface")
	repository = PostgresStreams(connection)

	repository.save(MAIN, KEY)
	repository.save(replace(MAIN, name="direct", password=""), KEY, "principal")
	assert (repository.password("direct", KEY), repository.states()) == ("hackme", {})
	repository.remove("direct")

	assert repository.destinations(KEY) == []

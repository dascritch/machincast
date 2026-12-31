"""Suite de contrat du port du genre des fichiers (https://github.com/dascritch/machincast/issues/1100).

La même suite se joue sur la doublure en mémoire et sur PostgresFileGenres, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur. L'option et les étiquettes posées à la main s'écrivent au rôle de Machin
interface, le genre des fichiers à celui de Machin indexer. Un poste sans Docker ignore la moitié PostgreSQL, avec un
message.
"""

import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Protocol

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from machincast_tags.file_genres_postgres import PostgresFileGenres  # noqa: E402
from machincast_tags.file_genres_repository import FileGenresRepository  # noqa: E402
from machincast_tags.sound_tags_postgres import PostgresSoundTags  # noqa: E402
from machincast_tags.tag import Kind, Tag  # noqa: E402
from machincast_tags.vocabulary_postgres import PostgresVocabulary  # noqa: E402
from tag_doubles import InMemoryVocabulary  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
CALM, ROCK, JAZZ, POLKA = Tag("calme", "Ambiance"), Tag("Rock", "Genre"), Tag("Jazz", "Genre"), Tag("polka", "Genre")


class Maker(Protocol):
	"""Ce que fait Machin interface : l'option, et les étiquettes posées à la main."""

	def tagged(self, *tags: Tag) -> int:
		"""Un nouveau sonore, avec ces étiquettes."""
		...

	def write(self, sound: int, *tags: Tag) -> None: ...

	def tags_of(self, sound: int) -> list[Tag]: ...

	def follow(self, *, on: bool) -> None: ...

	def rule(self, kind: Kind) -> None:
		"""Donne ses règles à un type qui existe."""
		...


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
		apply_migrations(f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}")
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


class InMemory:
	def __init__(self) -> None:
		self.stored = InMemoryVocabulary()
		self.last = 0

	def tagged(self, *tags: Tag) -> int:
		self.last += 1
		self.write(self.last, *tags)
		return self.last

	def write(self, sound: int, *tags: Tag) -> None:
		self.stored.write(sound, tags)

	def tags_of(self, sound: int) -> list[Tag]:
		return self.stored.tags_of(sound)

	def follow(self, *, on: bool) -> None:
		self.stored.tag_file_genres(on=on)

	def rule(self, kind: Kind) -> None:
		self.stored.add_kind(kind)


class Base:
	"""Les mêmes, en base, au rôle de Machin interface."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection

	def _run(self, query: str, values: tuple[Any, ...]) -> psycopg.Cursor:
		self.connection.execute("SET ROLE machincast_interface")
		done = self.connection.execute(query, values)
		self.connection.execute("SET ROLE machincast_indexer")
		return done

	def tagged(self, *tags: Tag) -> int:
		row = self._run(
			"INSERT INTO sounds (type, location, state) VALUES ('file', gen_random_uuid()::text, 'active') RETURNING id",
			(),
		).fetchone()
		assert row is not None
		self.write(int(row[0]), *tags)
		return int(row[0])

	def write(self, sound: int, *tags: Tag) -> None:
		self.connection.execute("SET ROLE machincast_interface")
		PostgresSoundTags(self.connection).write(sound, tags)
		self.connection.execute("SET ROLE machincast_indexer")

	def tags_of(self, sound: int) -> list[Tag]:
		return PostgresSoundTags(self.connection).tags_of(sound)

	def follow(self, *, on: bool) -> None:
		self.connection.execute("SET ROLE machincast_interface")
		PostgresVocabulary(self.connection).tag_file_genres(on=on)
		self.connection.execute("SET ROLE machincast_indexer")

	def rule(self, kind: Kind) -> None:
		self._run(
			"UPDATE tag_types SET single = %s, plugin = nullif(%s, ''), exclusive = %s WHERE name = %s",
			(kind.single, kind.owner, kind.owner != "", kind.name),
		)


@pytest.fixture
def base(connection: psycopg.Connection) -> Base:
	connection.execute("SET ROLE machincast_indexer")
	return Base(connection)


Harness = tuple[FileGenresRepository, Maker]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	"""L'option est cochée."""
	made: InMemory | Base = InMemory()
	if request.param == "postgresql":
		made = request.getfixturevalue("base")
	made.follow(on=True)
	if isinstance(made, Base):
		return PostgresFileGenres(made.connection), made
	return made.stored, made


def test_le_genre_d_un_fichier_est_pose_et_retenu(harness: Harness) -> None:
	repository, maker = harness
	sound, other = maker.tagged(CALM), maker.tagged()
	assert repository.taken(sound) is None

	repository.take(sound, "Rock")

	assert (repository.taken(sound), repository.taken(other)) == ("Rock", None)
	assert (maker.tags_of(sound), maker.tags_of(other)) == ([CALM, ROCK], [])


def test_l_etiquette_qui_existe_sert_sans_ses_majuscules(harness: Harness) -> None:
	repository, maker = harness
	maker.tagged(POLKA)
	sound = maker.tagged()

	repository.take(sound, "POLKA")
	assert maker.tags_of(sound) == [POLKA]

	repository.take(sound, "Jazz")
	assert maker.tags_of(sound) == [JAZZ]


def test_un_autre_genre_remplace_le_precedent_et_laisse_les_autres(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM)
	repository.take(sound, "Rock")
	maker.write(sound, CALM, POLKA, ROCK)

	repository.take(sound, "Jazz")

	assert repository.taken(sound) == "Jazz"
	assert maker.tags_of(sound) == [CALM, JAZZ, POLKA]


def test_un_genre_deja_pose_a_la_main_ne_se_double_pas(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(ROCK)

	repository.take(sound, "Rock")

	assert (repository.taken(sound), maker.tags_of(sound)) == ("Rock", [ROCK])


def test_celui_choisi_a_la_main_reste_si_le_type_n_en_accepte_qu_un(harness: Harness) -> None:
	repository, maker = harness
	maker.rule(Kind("Genre", single=True))
	chosen, free = maker.tagged(POLKA), maker.tagged(CALM)

	for sound in (chosen, free):
		repository.take(sound, "Rock")
	assert (maker.tags_of(chosen), maker.tags_of(free)) == ([POLKA], [CALM, ROCK])

	for sound in (chosen, free):
		repository.take(sound, "Jazz")
	assert (maker.tags_of(chosen), maker.tags_of(free)) == ([POLKA], [CALM, JAZZ])


def test_sans_l_option_rien_n_est_pose_ni_retenu(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM)
	maker.follow(on=False)

	repository.take(sound, "Rock")

	assert (repository.taken(sound), maker.tags_of(sound)) == (None, [CALM])


def test_un_type_reserve_depuis_a_un_plugin_ne_recoit_rien(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM)
	maker.rule(Kind("Genre", owner="quotas"))

	repository.take(sound, "Rock")

	assert (repository.taken(sound), maker.tags_of(sound)) == (None, [CALM])


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_les_autres_proprietes_du_sonore_restent(base: Base) -> None:
	base.follow(on=True)
	sound = base.tagged()
	base.connection.execute('UPDATE sounds SET properties = \'{"loudness": {"peak": -1}}\' WHERE id = %s', (sound,))

	PostgresFileGenres(base.connection).take(sound, "Rock")

	row = base.connection.execute("SELECT properties FROM sounds WHERE id = %s", (sound,)).fetchone()
	assert row == ({"loudness": {"peak": -1}, "tags": {"genre": "Rock"}},)


def test_un_sonore_efface_entre_temps_est_laisse(base: Base) -> None:
	base.follow(on=True)
	repository = PostgresFileGenres(base.connection)

	repository.take(404, "Rock")

	assert repository.taken(404) is None

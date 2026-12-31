"""Suite de contrat du port des types et des étiquettes (https://github.com/dascritch/machincast/issues/1098).

La même suite se joue sur la doublure en mémoire et sur PostgresVocabulary, contre un vrai PostgreSQL lancé par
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

from machincast_tags.sound_tags_postgres import PostgresSoundTags  # noqa: E402
from machincast_tags.tag import Kind, Tag  # noqa: E402
from machincast_tags.vocabulary_postgres import PostgresVocabulary  # noqa: E402
from machincast_tags.vocabulary_repository import (  # noqa: E402
	KindUse,
	NameTaken,
	SeveralTags,
	VocabularyRepository,
)
from tag_doubles import InMemoryVocabulary  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402
from machincast.shared.result import Err, Ok  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
CALM, FESTIVE, POLKA = Tag("calme", "Ambiance"), Tag("festif", "Ambiance"), Tag("polka", "Genre")
MOOD, GENRE = Kind("Ambiance"), Kind("Genre")


class Maker(Protocol):
	"""De quoi créer les types et les sonores étiquetés que lit le port."""

	def tagged(self, *tags: Tag) -> int:
		"""Un nouveau sonore, avec ces étiquettes."""
		...

	def tags_of(self, sound: int) -> list[Tag]: ...

	def add_kind(self, kind: Kind) -> None:
		"""Un type, ou ses nouvelles règles."""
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


class InMemory(InMemoryVocabulary):
	def tagged(self, *tags: Tag) -> int:
		sound = len(self._sounds) + 1
		self.write(sound, tags)
		return sound


class Base:
	"""Les mêmes créations, en base."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection
		self.sound_tags = PostgresSoundTags(connection)

	def tagged(self, *tags: Tag) -> int:
		row = self.connection.execute(
			"INSERT INTO sounds (type, location, state) VALUES ('file', gen_random_uuid()::text, 'active') RETURNING id"
		).fetchone()
		assert row is not None
		self.sound_tags.write(int(row[0]), tags)
		return int(row[0])

	def tags_of(self, sound: int) -> list[Tag]:
		return self.sound_tags.tags_of(sound)

	def add_kind(self, kind: Kind) -> None:
		self.connection.execute(
			"INSERT INTO tag_types (name, single, plugin, exclusive) VALUES (%s, %s, nullif(%s, ''), %s)"
			" ON CONFLICT (lower(name)) DO UPDATE"
			" SET single = excluded.single, plugin = excluded.plugin, exclusive = excluded.exclusive",
			(kind.name, kind.single, kind.owner, kind.owner != ""),
		)


@pytest.fixture
def base(connection: psycopg.Connection) -> Base:
	connection.execute("SET ROLE machincast_interface")
	return Base(connection)


Harness = tuple[VocabularyRepository, Maker]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemory()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresVocabulary(base.connection), base


def test_chaque_type_a_ses_etiquettes_et_leur_nombre_de_sonores(harness: Harness) -> None:
	repository, maker = harness
	assert repository.vocabulary() == []
	maker.tagged(CALM, POLKA)
	festive = maker.tagged(CALM, FESTIVE)
	maker.add_kind(Kind("Tempo", single=True, owner="quotas"))

	assert repository.vocabulary() == [
		KindUse(MOOD, ((CALM, 2), (FESTIVE, 1))),
		KindUse(GENRE, ((POLKA, 1),)),
		KindUse(Kind("Tempo", single=True, owner="quotas")),
	]
	assert maker.tags_of(festive) == [CALM, FESTIVE]


def test_une_etiquette_renommee_reste_sur_ses_sonores(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM, POLKA)

	repository.rename(CALM, "Paisible")
	assert maker.tags_of(sound) == [Tag("Paisible", "Ambiance"), POLKA]

	repository.rename(Tag("Paisible", "Ambiance"), "paisible")
	assert maker.tags_of(sound) == [Tag("paisible", "Ambiance"), POLKA]


def test_deux_etiquettes_se_reunissent_sans_doublon(harness: Harness) -> None:
	repository, maker = harness
	both, festive, calm = maker.tagged(CALM, FESTIVE), maker.tagged(FESTIVE, POLKA), maker.tagged(CALM)

	repository.merge(FESTIVE, CALM)

	assert [maker.tags_of(sound) for sound in (both, festive, calm)] == [[CALM], [CALM, POLKA], [CALM]]
	assert repository.vocabulary() == [KindUse(MOOD, ((CALM, 3),)), KindUse(GENRE, ((POLKA, 1),))]


def test_une_etiquette_supprimee_quitte_ses_sonores(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM, POLKA)

	repository.delete(CALM)

	assert maker.tags_of(sound) == [POLKA]
	assert repository.vocabulary() == [KindUse(MOOD), KindUse(GENRE, ((POLKA, 1),))]


def test_un_type_se_renomme_avec_ses_etiquettes(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM, POLKA)

	assert repository.save_kind("Ambiance", Kind("Humeur")) == Ok(None)
	assert repository.save_kind("Genre", Kind("genre")) == Ok(None)

	assert maker.tags_of(sound) == [Tag("polka", "genre"), Tag("calme", "Humeur")]


def test_deux_types_ne_portent_pas_le_meme_nom(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM, POLKA)

	assert repository.save_kind("Ambiance", Kind("GENRE")) == Err(NameTaken())

	assert maker.tags_of(sound) == [CALM, POLKA]


def test_un_type_n_accepte_plus_qu_une_etiquette_si_aucun_sonore_n_en_porte_plusieurs(harness: Harness) -> None:
	repository, maker = harness
	maker.tagged(CALM, FESTIVE, POLKA)
	maker.tagged(CALM)

	assert repository.save_kind("Ambiance", Kind("Ambiance", single=True)) == Err(SeveralTags(1))
	assert repository.save_kind("Genre", Kind("Genre", single=True)) == Ok(None)
	assert [use.kind for use in repository.vocabulary()] == [MOOD, Kind("Genre", single=True)]

	repository.delete(FESTIVE)
	assert repository.save_kind("Ambiance", Kind("Ambiance", single=True)) == Ok(None)
	assert repository.save_kind("Ambiance", MOOD) == Ok(None)
	assert [use.kind for use in repository.vocabulary()] == [MOOD, Kind("Genre", single=True)]


def test_un_type_ne_se_supprime_que_sans_etiquette(harness: Harness) -> None:
	repository, maker = harness
	maker.tagged(CALM)
	maker.add_kind(GENRE)

	repository.delete_kind("Ambiance")
	repository.delete_kind("Genre")

	assert repository.vocabulary() == [KindUse(MOOD, ((CALM, 1),))]


def test_un_type_reserve_a_un_plugin_ne_change_pas(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.tagged(CALM, FESTIVE)
	owned, empty = Kind("Ambiance", owner="quotas"), Kind("Genre", owner="quotas")
	for kind in (owned, empty):
		maker.add_kind(kind)

	repository.rename(CALM, "paisible")
	repository.merge(FESTIVE, CALM)
	repository.delete(FESTIVE)
	repository.save_kind("Ambiance", Kind("Humeur"))
	repository.delete_kind("Genre")

	assert maker.tags_of(sound) == [CALM, FESTIVE]
	assert repository.vocabulary() == [KindUse(owned, ((CALM, 1), (FESTIVE, 1))), KindUse(empty)]


def test_le_type_genre_est_cree_pour_le_genre_des_fichiers(harness: Harness) -> None:
	repository, _maker = harness
	assert repository.file_genres_kind() == ""

	repository.tag_file_genres(on=True)
	repository.tag_file_genres(on=True)
	assert repository.file_genres_kind() == "Genre"
	assert repository.vocabulary() == [KindUse(GENRE)]

	repository.tag_file_genres(on=False)
	assert repository.file_genres_kind() == ""
	assert repository.vocabulary() == [KindUse(GENRE)]


def test_un_type_genre_qui_existe_recoit_le_genre_des_fichiers_meme_renomme(harness: Harness) -> None:
	repository, maker = harness
	maker.tagged(Tag("polka", "genre"), CALM)

	repository.tag_file_genres(on=True)
	assert repository.file_genres_kind() == "genre"

	assert repository.save_kind("genre", Kind("Style", single=True)) == Ok(None)
	assert repository.file_genres_kind() == "Style"


def test_un_type_supprime_ne_recoit_plus_le_genre_des_fichiers(harness: Harness) -> None:
	repository, _maker = harness
	repository.tag_file_genres(on=True)

	repository.delete_kind("Genre")

	assert (repository.file_genres_kind(), repository.vocabulary()) == ("", [])


def test_un_type_genre_reserve_a_un_plugin_ne_recoit_pas_le_genre_des_fichiers(harness: Harness) -> None:
	repository, maker = harness
	maker.add_kind(Kind("Genre", owner="quotas"))

	repository.tag_file_genres(on=True)

	assert repository.file_genres_kind() == ""


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_un_sonore_supprime_ne_compte_pas(base: Base) -> None:
	sound = base.tagged(CALM, FESTIVE)
	base.connection.execute("UPDATE sounds SET deleted_at = now() WHERE id = %s", (sound,))
	repository = PostgresVocabulary(base.connection)

	assert repository.vocabulary() == [KindUse(MOOD, ((CALM, 0), (FESTIVE, 0)))]
	assert repository.save_kind("Ambiance", Kind("Ambiance", single=True)) == Ok(None)

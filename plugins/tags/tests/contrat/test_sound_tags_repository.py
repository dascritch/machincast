"""Suite de contrat des ports des étiquettes : celui d'un sonore (https://github.com/dascritch/machincast/issues/1096), et
celui de plusieurs à la fois (https://github.com/dascritch/machincast/issues/1097).

La même suite se joue sur la doublure en mémoire et sur PostgresSoundTags, qui les réalisent tous deux, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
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

from machincast_tags.sound_tags_postgres import PostgresSoundTags  # noqa: E402
from machincast_tags.sound_tags_repository import SelectionTagsRepository, SoundTagsRepository  # noqa: E402
from machincast_tags.tag import Kind, Tag  # noqa: E402
from tag_doubles import InMemorySoundTags  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
CALM, FESTIVE = Tag("calme", "Ambiance"), Tag("festif", "Ambiance")
POLKA, CALM_TEMPO = Tag("polka", "Genre"), Tag("calme", "Tempo")


class Maker(Protocol):
	"""De quoi créer les sonores et les types que lit le port."""

	def add_sound(self) -> int: ...

	def add_kind(self, kind: Kind) -> None: ...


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


class InMemory(InMemorySoundTags):
	def __init__(self) -> None:
		super().__init__()
		self._last_sound = 0

	def add_sound(self) -> int:
		self._last_sound += 1
		return self._last_sound


class Base:
	"""Les mêmes créations, en base."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection

	def add_sound(self) -> int:
		row = self.connection.execute(
			"INSERT INTO sounds (type, location, state) VALUES ('file', gen_random_uuid()::text, 'active') RETURNING id"
		).fetchone()
		assert row is not None
		return int(row[0])

	def add_kind(self, kind: Kind) -> None:
		"""Un type, ou ses nouvelles règles."""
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


class Repository(SoundTagsRepository, SelectionTagsRepository, Protocol):
	"""Les deux ports, que réalise le même dépôt."""


Harness = tuple[Repository, Maker]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemory()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresSoundTags(base.connection), base


def test_une_base_neuve_n_a_ni_type_ni_etiquette(harness: Harness) -> None:
	repository, maker = harness

	assert (repository.kinds(), repository.tags(), repository.tags_of(maker.add_sound())) == ([], [], [])


def test_les_etiquettes_d_un_sonore_s_ecrivent_avec_leurs_types(harness: Harness) -> None:
	repository, maker = harness
	sound, other = maker.add_sound(), maker.add_sound()

	repository.write(sound, [POLKA, FESTIVE, CALM])

	assert repository.tags_of(sound) == [CALM, FESTIVE, POLKA]
	assert repository.tags_of(other) == []
	assert (repository.kinds(), repository.tags()) == ([Kind("Ambiance"), Kind("Genre")], [CALM, FESTIVE, POLKA])


def test_ecrire_remplace_celles_du_sonore_et_garde_le_vocabulaire(harness: Harness) -> None:
	repository, maker = harness
	sound, other = maker.add_sound(), maker.add_sound()
	repository.write(sound, [CALM, POLKA])
	repository.write(other, [CALM])

	repository.write(sound, [FESTIVE])
	assert (repository.tags_of(sound), repository.tags_of(other)) == ([FESTIVE], [CALM])

	repository.write(sound, [])
	assert (repository.tags_of(sound), repository.tags_of(other)) == ([], [CALM])
	assert repository.tags() == [CALM, FESTIVE, POLKA]


def test_un_nom_se_compare_sans_majuscules_et_garde_sa_premiere_ecriture(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.add_sound()
	repository.write(maker.add_sound(), [CALM])

	repository.write(sound, [Tag("CALME", "ambiance"), Tag("Festif", "AMBIANCE")])

	assert repository.tags_of(sound) == [CALM, Tag("Festif", "Ambiance")]
	assert repository.kinds() == [Kind("Ambiance")]


def test_la_meme_etiquette_deux_fois_ne_compte_qu_une(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.add_sound()

	repository.write(sound, [CALM, Tag("Calme", "Ambiance")])

	assert len(repository.tags_of(sound)) == 1


def test_deux_types_ont_chacun_leur_etiquette_du_meme_nom(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.add_sound()

	repository.write(sound, [CALM_TEMPO, CALM])
	assert repository.tags_of(sound) == [CALM, CALM_TEMPO]

	repository.write(sound, [CALM_TEMPO])
	assert repository.tags_of(sound) == [CALM_TEMPO]


def test_chaque_etiquette_a_son_identifiant_qui_reste(harness: Harness) -> None:
	"""https://github.com/dascritch/machincast/issues/1099 : la recherche désigne une étiquette par lui."""
	repository, maker = harness
	repository.write(maker.add_sound(), [CALM, POLKA])
	before = {tag.name: tag.identifier for tag in repository.tags()}

	repository.write(maker.add_sound(), [CALM, FESTIVE])

	after = {tag.name: tag.identifier for tag in repository.tags()}
	assert None not in after.values()
	assert len(set(after.values())) == 3
	assert {name: after[name] for name in before} == before


def test_un_type_sans_etiquette_se_lit_aussi(harness: Harness) -> None:
	repository, maker = harness
	maker.add_kind(Kind("Tempo", single=True))
	maker.add_kind(Kind("ambiance"))

	assert (repository.kinds(), repository.tags()) == ([Kind("ambiance"), Kind("Tempo", single=True)], [])


# ─── Plusieurs sonores à la fois ────────────────────────────


def test_les_etiquettes_portees_se_comptent(harness: Harness) -> None:
	repository, maker = harness
	first, second, other = maker.add_sound(), maker.add_sound(), maker.add_sound()
	repository.write(first, [POLKA, CALM])
	repository.write(second, [CALM])
	repository.write(other, [CALM, FESTIVE])

	assert repository.carried([first, second]) == [(CALM, 2), (POLKA, 1)]
	assert repository.carried([]) == []


def test_ajouter_ne_compte_que_les_sonores_qui_ne_l_avaient_pas(harness: Harness) -> None:
	repository, maker = harness
	first, second, other = maker.add_sound(), maker.add_sound(), maker.add_sound()
	repository.write(first, [CALM, POLKA])

	assert repository.add([first, second], Tag("CALME", "ambiance")) == 1
	assert repository.add([first, second], CALM) == 0

	assert (repository.tags_of(first), repository.tags_of(second)) == ([CALM, POLKA], [CALM])
	assert repository.tags_of(other) == []


def test_ajouter_cree_l_etiquette_et_le_type_qui_manquent(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.add_sound()

	assert repository.add([sound], CALM_TEMPO) == 1

	assert (repository.kinds(), repository.tags_of(sound)) == ([Kind("Tempo")], [CALM_TEMPO])


def test_retirer_ne_touche_que_cette_etiquette_et_ces_sonores(harness: Harness) -> None:
	repository, maker = harness
	first, second, other = maker.add_sound(), maker.add_sound(), maker.add_sound()
	for sound in (first, other):
		repository.write(sound, [CALM, CALM_TEMPO])

	assert repository.remove([first, second], CALM) == 1
	assert repository.remove([first, second], CALM) == 0

	assert (repository.tags_of(first), repository.tags_of(other)) == ([CALM_TEMPO], [CALM, CALM_TEMPO])
	assert repository.tags() == [CALM, CALM_TEMPO]


# ─── Les règles d'un type (https://github.com/dascritch/machincast/issues/1098) ───


def test_un_type_qui_n_accepte_qu_une_etiquette_garde_la_derniere(harness: Harness) -> None:
	repository, maker = harness
	maker.add_kind(Kind("Ambiance", single=True))
	sound, other = maker.add_sound(), maker.add_sound()

	repository.write(sound, [CALM, POLKA, FESTIVE])
	repository.write(other, [CALM])
	assert repository.tags_of(sound) == [FESTIVE, POLKA]

	assert repository.add([sound, other], CALM) == 1
	assert (repository.tags_of(sound), repository.tags_of(other)) == ([CALM, POLKA], [CALM])


def test_un_type_reserve_a_un_plugin_se_lit_sans_changer(harness: Harness) -> None:
	repository, maker = harness
	sound, other = maker.add_sound(), maker.add_sound()
	repository.write(sound, [CALM, POLKA])
	maker.add_kind(Kind("Ambiance", owner="quotas"))

	repository.write(sound, [])
	assert repository.tags_of(sound) == [CALM]

	repository.write(other, [CALM, POLKA])
	assert repository.tags_of(other) == [POLKA]

	assert repository.add([other], CALM) == 0
	assert repository.add([other], Tag("planant", "Ambiance")) == 0
	assert repository.remove([sound], CALM) == 0
	assert repository.carried([sound, other]) == [(POLKA, 1)]
	assert (repository.tags_of(sound), repository.tags()) == ([CALM], [CALM, POLKA])
	assert repository.kinds() == [Kind("Ambiance", owner="quotas"), Kind("Genre")]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


class Counted:
	"""La connexion, qui compte ses requêtes."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection
		self.queries = 0

	def execute(self, query: Any, parameters: Any = None) -> Any:
		self.queries += 1
		return self.connection.execute(query, parameters)


def test_ecrire_ne_coute_pas_une_requete_par_etiquette(base: Base) -> None:
	"""https://github.com/dascritch/machincast/issues/390 : dix étiquettes coûtent autant de requêtes qu'une seule."""
	one, ten = Counted(base.connection), Counted(base.connection)

	PostgresSoundTags(one).write(base.add_sound(), [CALM])
	PostgresSoundTags(ten).write(base.add_sound(), [Tag(f"n{rank}", "Genre") for rank in range(10)])

	assert one.queries == ten.queries


def test_plusieurs_sonores_ne_coutent_pas_une_requete_chacun(base: Base) -> None:
	one, many = Counted(base.connection), Counted(base.connection)
	sounds = [base.add_sound() for _rank in range(10)]

	for counted, chosen in ((one, sounds[:1]), (many, sounds)):
		repository = PostgresSoundTags(counted)
		repository.add(chosen, CALM)
		repository.carried(chosen)
		repository.remove(chosen, CALM)

	assert one.queries == many.queries


def test_un_sonore_efface_entre_temps_est_laisse(base: Base) -> None:
	sound = base.add_sound()

	assert PostgresSoundTags(base.connection).add([sound, 999_999], CALM) == 1


def test_les_etiquettes_deja_posees_ne_sont_pas_reecrites(base: Base) -> None:
	"""La ligne garde sa place dans la table (ctid)."""
	sound = base.add_sound()
	repository = PostgresSoundTags(base.connection)
	repository.write(sound, [CALM])

	def places() -> list[str]:
		rows = base.connection.execute(
			"SELECT ctid::text FROM sound_tags WHERE sound_id = %s ORDER BY tag_id", (sound,)
		)
		return [str(place) for (place,) in rows.fetchall()]

	before = places()
	repository.write(sound, [CALM, POLKA])

	assert places()[:1] == before

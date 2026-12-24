"""Suite de contrat du port de la recherche (https://github.com/dascritch/machincast/issues/1005).

Une seule suite, jouée sur les deux adaptateurs : la recherche en mémoire et PostgresSearch, sous le rôle de l'interface
comme en production. PostgresSearch lit la base de test du poste (fixture empty_database) ; en CI, sans tests/conftest.py,
un PostgreSQL jetable lancé par Testcontainers. Sans l'un ni l'autre, cette moitié est ignorée, avec un message.
"""

import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from typing import Any

import psycopg
import pytest

from machincast.database import apply_migrations
from machincast.interface.search_postgres import PostgresSearch
from machincast.interface.search_repository import (
	After,
	Column,
	Criteria,
	Found,
	FoundPage,
	SearchRepository,
	Words,
)
from machincast.shared.result import Err, Ok
from tests.doubles.search import InMemorySearch

Connect = Callable[[], psycopg.Connection[Any]]
POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat_search"
NEVER = threading.Event()
"""Un arrêt que personne ne demande."""

STATES = {
	"preview": "aperçu",
	"scheduled": "programmé",
	"active": "actif",
	"disabled": "désactivé",
	"expired": "expiré",
	"corrupt": "erroné",
	"unsupported": "non supporté",
	"missing": "manquant",
}
SIGN = "⚠️"


def _states() -> dict[tuple[str, bool], tuple[str, ...]]:
	words: dict[tuple[str, bool], tuple[str, ...]] = {}
	for state, text in STATES.items():
		sign: tuple[str, ...] = ()
		if state in ("corrupt", "unsupported"):
			sign = (SIGN,)
		words[(state, False)] = (text, *sign)
		words[(state, True)] = (f"{text}, audit demandé", *sign)
	return words


WORDS = Words({"file": ("fichier",), "stream": ("stream", "inconnue")}, _states())


def sound(identifier: int, artist: str, title: str, address: str, state: str = "active", seconds: int = 60) -> Found:
	"""Un fichier ; name est ce qu'en montre l'onglet Recherche."""
	name = " – ".join(text for text in (artist, title) if text)
	duration = timedelta(seconds=seconds)
	return Found("sound", identifier, name, "", artist, title, "file", state, False, duration, address)


STREAM = replace(sound(9, "", "Direct", "https://flux.exemple/été"), sound_type="stream", duration=None)
ELEMENTS = [
	Found("event", 5, "Café du matin"),
	Found("event", 4, "Matinale", "Le petit CAFÉ"),
	Found("sequence", 3, "Générique du café"),
	Found("bank", 2, "Habillage", "Radio Thune"),
	Found("bank", 1, "Tubes", "Au café"),
	sound(3, "Zed", "Café noir", "/srv/noir.flac", "corrupt", 3725),
	sound(1, "Aube", "Matin clair", "/srv/Mélodies/matin.flac", "disabled", 214),
	replace(sound(2, "Aube", "Avril", "/srv/avril.flac", "preview"), duration=None),
	replace(sound(4, "", "Jingle", "/srv/jingle.flac", "active", 5), audit_requested=True),
	STREAM,
]


@dataclass
class Harness:
	"""Un adaptateur, et de quoi peupler et vider ce qu'il lit."""

	repository: SearchRepository
	add: Callable[[Found], None]
	remove: Callable[[str, int], None]

	def page(self, criteria: Criteria, limit: int | None = None, after: After | None = None) -> FoundPage:
		match self.repository.page(criteria, limit, after, NEVER):
			case Ok(value=page):
				return page
			case Err(error=reason):
				raise AssertionError(reason)


TABLES = {"event": "events", "sequence": "sequences", "bank": "banks", "sound": "sounds"}


def _insert(owner: psycopg.Connection[Any], found: Found) -> None:
	names = (found.identifier, found.name, (found.public_name) or (None))
	match found.category:
		case "event":
			owner.execute(
				"INSERT INTO events (id, internal_name, public_name, priority) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, 'background_programming')",
				names,
			)
		case "sequence":
			owner.execute(
				"INSERT INTO sequences (id, internal_name, public_name) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
				names,
			)
		case "bank":
			owner.execute(
				"INSERT INTO banks (id, internal_name, public_name, mode) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, 'random')",
				names,
			)
		case _:
			place = {"file": "location", "stream": "stream_url"}[found.sound_type]
			owner.execute(
				f"INSERT INTO sounds (id, type, {place}, artist, title, state, audit_requested, duration)"
				" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
				(
					found.identifier,
					found.sound_type,
					found.address,
					(found.artist) or (None),
					(found.title) or (None),
					found.state,
					found.audit_requested,
					found.duration,
				),
			)


@pytest.fixture(scope="module")
def container() -> Iterator[Connect]:
	"""Un PostgreSQL jetable, aux migrations passées ; ignoré sans Docker."""
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		server = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		server.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host, port = server.get_container_host_ip(), int(server.get_exposed_port(5432))
		apply_migrations(f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}")
		yield partial(psycopg.connect, host=host, port=port, user="test", password="test", dbname=DATABASE)
	finally:
		server.stop()


@pytest.fixture
def connect(request: pytest.FixtureRequest) -> Connect:
	"""Ouvre une connexion à une base vide."""
	try:
		request.getfixturevalue("empty_database")
	except pytest.FixtureLookupError:
		opened: Connect = request.getfixturevalue("container")
		with opened() as connection:
			for table in TABLES.values():
				connection.execute(f"DELETE FROM {table}")
		return opened
	from tests.database_fixtures import sample_database_parameters

	socket, database = sample_database_parameters()
	return partial(psycopg.connect, host=str(socket), dbname=database)


@pytest.fixture
def postgresql(connect: Connect) -> Iterator[Harness]:
	def as_interface() -> psycopg.Connection[Any]:
		connection = connect()
		connection.execute("SET ROLE machincast_interface")
		connection.commit()
		return connection

	with connect() as owner:
		owner.autocommit = True
		yield Harness(
			PostgresSearch(as_interface, WORDS),
			partial(_insert, owner),
			lambda category, identifier: owner.execute(
				f"UPDATE {TABLES[category]} SET deleted_at = clock_timestamp() WHERE id = %s", (identifier,)
			),
		)


@pytest.fixture
def memoire() -> Harness:
	repository = InMemorySearch(WORDS)
	return Harness(repository, repository.elements.append, repository.remove)


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	found: Harness = request.getfixturevalue(request.param)
	for element in ELEMENTS:
		found.add(element)
	return found


class Held:
	"""Une base occupée : la recherche attend un verrou, ou que la doublure la rende."""

	def __init__(self, repository: SearchRepository) -> None:
		self.repository = repository
		self.locking: psycopg.Connection[Any] | None = None

	def __enter__(self) -> None:
		if isinstance(self.repository, InMemorySearch):
			self.repository.free.clear()
			return
		assert isinstance(self.repository, PostgresSearch)
		self.locking = self.repository.connect()
		self.locking.execute("RESET ROLE")
		self.locking.execute("LOCK TABLE sounds IN ACCESS EXCLUSIVE MODE")

	def __exit__(self, *_error: object) -> None:
		if self.locking is not None:
			self.locking.rollback()
			self.locking.close()


def _identifiers(page: FoundPage) -> list[int]:
	return [found.identifier for found in page.results]


def _names(page: FoundPage) -> list[str]:
	return [found.name for found in page.results]


@pytest.mark.parametrize("text", ["cafe", "CAFÉ", "Çafé"])
def test_un_nom_se_trouve_sans_ses_accents_ni_ses_majuscules_par_genre_puis_par_nom(
	harness: Harness, text: str
) -> None:
	page = harness.page(Criteria(text))

	assert _names(page) == ["Café du matin", "Matinale", "Générique du café", "Tubes", "Zed – Café noir"]
	assert (page.total, page.overall) == (5, 0)


def test_un_element_trouve_est_rendu_en_entier(harness: Harness) -> None:
	"""L'onglet Recherche n'en montre que les noms et l'état, le tableau des sonores toutes les colonnes."""
	(everywhere,) = harness.page(Criteria("matin clair")).results
	(among_sounds,) = harness.page(Criteria("matin clair", "sound")).results
	(event,) = harness.page(Criteria("petit cafe")).results

	expected = next(found for found in ELEMENTS if found.title == "Matin clair")
	assert (everywhere, among_sounds) == (expected, expected)
	assert event == Found("event", 4, "Matinale", "Le petit CAFÉ")


@pytest.mark.parametrize(
	("text", "identifiers"),
	[
		("", [2, 1, 3, 9, 4]),
		("aube", [2, 1]),
		("melodies", [1]),
		("jingle.flac", [4]),
		("ficHIER", [2, 1, 3, 4]),
		("stream", [9]),
		("inconnue", [9]),
		("actif", [9, 4]),
		("actif, audit", [4]),
		("⚠️", [3]),
		("3:34", [1]),
		(":", [1, 3, 9, 4]),
		("rien de tel", []),
	],
)
def test_le_tableau_des_sonores_se_cherche_dans_tout_ce_qu_il_montre(
	harness: Harness, text: str, identifiers: list[int]
) -> None:
	page = harness.page(Criteria(text, "sound"))

	assert _identifiers(page) == identifiers
	assert (page.total, page.overall) == (len(identifiers), 5)
	assert page.anomalies == int(3 in identifiers)


def test_l_onglet_recherche_ne_cherche_pas_l_adresse_d_un_sonore(harness: Harness) -> None:
	assert harness.page(Criteria("jingle.flac")).results == []


def test_un_texte_a_cheval_sur_l_artiste_et_le_titre_ne_se_trouve_pas(harness: Harness) -> None:
	assert harness.page(Criteria("aube – matin")).results == []


@pytest.mark.parametrize("text", ["%", "_", "\\", ".", "[", "^", "a.c", "(", "*"])
def test_un_caractere_special_se_cherche_tel_quel(harness: Harness, text: str) -> None:
	harness.add(sound(20, "", f"ab{text}cd", "/srv/special"))

	assert _names(harness.page(Criteria(f"b{text}c"))) == [f"ab{text}cd"]


@pytest.mark.parametrize(
	("sort", "ascending", "descending"),
	[
		(Column.CATEGORY, [5, 4, 3, 1, 3], [3, 1, 3, 5, 4]),
		(Column.NAME, [5, 3, 4, 1, 3], [3, 1, 4, 3, 5]),
		(Column.PUBLIC_NAME, [1, 4, 5, 3, 3], [4, 1, 5, 3, 3]),
		(Column.STATE, [3, 5, 4, 3, 1], [3, 5, 4, 3, 1]),
	],
)
def test_l_onglet_recherche_se_trie_par_chaque_colonne(
	harness: Harness, sort: Column, ascending: list[int], descending: list[int]
) -> None:
	"""Un élément sans nom public ou sans état reste à la fin, dans les deux sens."""
	assert _identifiers(harness.page(Criteria("cafe", sort=sort))) == ascending
	assert _identifiers(harness.page(Criteria("cafe", sort=sort, descending=True))) == descending


@pytest.mark.parametrize(
	("sort", "ascending", "descending"),
	[
		(Column.ANOMALY, [2, 1, 9, 4, 3], [3, 2, 1, 9, 4]),
		(Column.ARTIST, [9, 4, 2, 1, 3], [3, 2, 1, 9, 4]),
		(Column.TITLE, [2, 3, 9, 4, 1], [1, 4, 9, 3, 2]),
		(Column.TYPE, [2, 1, 3, 4, 9], [9, 2, 1, 3, 4]),
		(Column.STATE, [9, 4, 2, 1, 3], [3, 1, 2, 4, 9]),
		(Column.DURATION, [4, 1, 3, 2, 9], [9, 2, 3, 1, 4]),
		(Column.ADDRESS, [2, 4, 1, 3, 9], [9, 3, 1, 4, 2]),
	],
)
def test_le_tableau_des_sonores_se_trie_par_chaque_colonne(
	harness: Harness, sort: Column, ascending: list[int], descending: list[int]
) -> None:
	assert _identifiers(harness.page(Criteria("", "sound", sort))) == ascending
	assert _identifiers(harness.page(Criteria("", "sound", sort, descending=True))) == descending


def test_les_pages_se_suivent_apres_le_dernier_element_lu(harness: Harness) -> None:
	first = harness.page(Criteria("cafe"), 2)
	last = first.results[-1]
	second = harness.page(Criteria("cafe"), 2, After(last.category, last.identifier, 2))
	last = second.results[-1]
	third = harness.page(Criteria("cafe"), 2, After(last.category, last.identifier, 4))
	last = third.results[-1]
	fourth = harness.page(Criteria("cafe"), 2, After(last.category, last.identifier, 5))

	names = [*_names(first), *_names(second), *_names(third)]
	assert names == ["Café du matin", "Matinale", "Générique du café", "Tubes", "Zed – Café noir"]
	assert (first.total, second.total, third.total) == (5, 5, 5)
	assert fourth.results == []


def test_un_element_retire_entre_deux_pages_n_en_fait_sauter_aucun(harness: Harness) -> None:
	"""https://github.com/dascritch/machincast/issues/567"""
	last = harness.page(Criteria("cafe"), 2).results[-1]
	harness.remove("event", 5)

	page = harness.page(Criteria("cafe"), 2, After(last.category, last.identifier, 2))

	assert _names(page) == ["Générique du café", "Tubes"]


def test_apres_un_dernier_element_retire_la_page_suit_le_nombre_d_elements_lus(harness: Harness) -> None:
	last = harness.page(Criteria("cafe"), 2).results[-1]
	harness.remove(last.category, last.identifier)

	page = harness.page(Criteria("cafe"), 2, After(last.category, last.identifier, 2))

	assert _names(page) == ["Tubes", "Zed – Café noir"]


def test_un_element_supprime_ne_se_trouve_plus_ni_ne_se_compte(harness: Harness) -> None:
	harness.remove("sound", 3)

	assert "Zed – Café noir" not in _names(harness.page(Criteria("cafe")))
	assert harness.page(Criteria("", "sound")).overall == 4


def test_une_recherche_arretee_rend_une_erreur(harness: Harness) -> None:
	"""Tenue par une base occupée, elle s'arrête sans attendre qu'elle se libère."""
	stop = threading.Event()
	with Held(harness.repository):
		threading.Timer(0.05, stop.set).start()
		start = time.monotonic()
		answer = harness.repository.page(Criteria("cafe"), 2, None, stop)
	assert isinstance(answer, Err), answer
	assert time.monotonic() - start < 2

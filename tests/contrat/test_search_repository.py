"""Suite de contrat du port de la recherche (https://github.com/dascritch/machincast/issues/1005), et de ce qu'elle rend à
chaque liste (https://github.com/dascritch/machincast/issues/1009).

Une seule suite, jouée sur les deux adaptateurs : la recherche en mémoire et PostgresSearch, sous le rôle de l'interface
comme en production. PostgresSearch lit la base de test du poste (fixture empty_database) ; en CI, sans tests/conftest.py,
un PostgreSQL jetable lancé par Testcontainers. Sans l'un ni l'autre, cette moitié est ignorée, avec un message.
"""

import threading
import time
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from functools import partial
from typing import Any

import psycopg
import pytest

from machincast.database import apply_migrations
from machincast.interface.filters import Filter, Operator
from machincast.interface.search_postgres import PostgresSearch
from machincast.interface.search_repository import (
	After,
	Column,
	Criteria,
	Found,
	FoundBank,
	FoundEvent,
	FoundFeed,
	FoundPage,
	FoundSound,
	Note,
	SearchRepository,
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


def _states() -> dict[str, tuple[str, ...]]:
	words: dict[str, tuple[str, ...]] = {}
	for state, text in STATES.items():
		sign: tuple[str, ...] = ()
		if state in ("corrupt", "unsupported"):
			sign = (SIGN,)
		words[f"state {state} false"] = (text, *sign)
		words[f"state {state} true"] = (f"{text}, audit demandé", *sign)
	return words


WORDS = {
	"type file": ("fichier",),
	"type stream": ("stream", "inconnue"),
	"mode random": ("aléatoire",),
	"mode sequential": ("ordre descendant",),
	"mode filename_ascending": ("A→Z du nom",),
	"no_repeat true": ("oui",),
	"no_repeat false": ("non",),
	"priority special": ("spécial",),
	"priority show": ("émission",),
	"priority background_programming": ("fil musical",),
	"priority fallback": ("secours",),
	"problem without_active_sound": (SIGN,),
	"problem refused_sounds": (SIGN,),
	"problem empty_sequence": ("séquence vide", SIGN),
	"problem empty_event": ("événement vide", SIGN),
	"problem fallback_not_local": ("secours non local", SIGN),
	**_states(),
}
DAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
ON_AIR = "à l'antenne"
ZONE = "Europe/Paris"


def sound(
	identifier: int, artist: str, title: str, address: str, state: str = "active", seconds: int = 60
) -> FoundSound:
	"""Un fichier ; name est ce qu'en montre l'onglet Recherche."""
	name = " – ".join(text for text in (artist, title) if text)
	problem = ""
	if state in ("corrupt", "unsupported"):
		problem = state
	return FoundSound(
		"sound",
		identifier,
		name,
		problem=problem,
		state=state,
		artist=artist,
		title=title,
		sound_type="file",
		duration=timedelta(seconds=seconds),
		address=address,
		plays=0,
	)


STREAM = replace(sound(9, "", "Direct", "https://flux.exemple/été"), sound_type="stream", duration=None)
ELEMENTS = [
	Found("event", 5, "Café du matin"),
	Found("event", 4, "Matinale", "Le petit CAFÉ"),
	# Vide : un sonore de plus irait dans la liste des sonores.
	Found("sequence", 3, "Générique du café", problem="empty_sequence"),
	Found("bank", 2, "Habillage", "Radio Thune"),
	Found("bank", 1, "Tubes", "Au café"),
	sound(3, "Zed", "Café noir", "/srv/noir.flac", "corrupt", 3725),
	sound(1, "Aube", "Matin clair", "/srv/Mélodies/matin.flac", "disabled", 214),
	replace(sound(2, "Aube", "Avril", "/srv/avril.flac", "preview"), duration=None),
	replace(sound(4, "", "Jingle", "/srv/jingle.flac", "active", 5), audit_requested=True),
	STREAM,
]
"""Un peu de chaque genre, pour l'onglet Recherche et la liste des sonores."""
LISTED: dict[str, list[Found]] = {
	"bank": [
		FoundBank("bank", 21, "Automne", columns=("rouge", "b"), mode="random"),
		FoundBank(
			"bank",
			22,
			"Jingles",
			"Radio Thuné",
			columns=("Bleu", "c"),
			mode="sequential",
			no_repeat=True,
			directory="/srv/jingles",
		),
		FoundBank("bank", 23, "Projets", "bientôt", "without_active_sound", mode="random", directory="/srv/projets"),
		FoundBank(
			"bank", 24, "Spots", problem="refused_sounds", columns=("", "a"), mode="filename_ascending", refused=2
		),
	],
	"sequence": [
		Found("sequence", 31, "Brouillon", problem="empty_sequence"),
		Found("sequence", 32, "Habillage", "Entre deux"),
		Found("sequence", 33, "Passage pub", "Vous écoutez"),
	],
	"event": [
		FoundEvent(
			"event",
			45,
			"Reprise",
			priority="special",
			start="2026-12-24 01:00",
			end="2026-12-24 02:00",
			recurrence="Rediffusion de « Magazine »",
		),
		FoundEvent(
			"event",
			42,
			"Journal",
			"Infos",
			"empty_event",
			priority="show",
			start="2026-10-21 12:00",
			end="2026-10-21 12:30",
			next_broadcast="2026-10-21 12:00",
		),
		FoundEvent(
			"event",
			43,
			"Magazine",
			priority="show",
			start="20:00",
			end="21:00",
			recurrence="lundi, mercredi",
			next_broadcast="2026-10-19 20:00",
		),
		FoundEvent(
			"event",
			44,
			"Nocturne",
			"Nuit",
			priority="show",
			start="05:00",
			end="06:00",
			recurrence="mardi",
			next_broadcast="2026-10-20 05:00",
		),
		FoundEvent("event", 41, "Continue", priority="background_programming", next_broadcast=ON_AIR),
		FoundEvent("event", 46, "Secours", problem="fallback_not_local", priority="fallback"),
	],
	"feed": [
		FoundFeed("feed", 51, "Beaucoup", address="https://flux.exemple/b", streams=10),
		FoundFeed("feed", 52, "Peu", address="https://direct.exemple/Été", streams=2),
	],
}
"""Ce que rend la liste de chaque genre, dans l'ordre d'avant tout clic."""
ENDLESS = 47
DATES: dict[int, tuple[str, str | None, list[str]]] = {
	42: ("2026-10-21T10:00Z", "2026-10-21T10:30Z", []),
	43: ("2026-10-12T18:00Z", "2026-10-12T19:00Z", ["wednesday", "monday"]),
	44: ("2026-10-13T03:00Z", "2026-10-13T04:00Z", ["tuesday"]),
	45: ("2026-12-24T00:00Z", "2026-12-24T01:00Z", []),
	ENDLESS: ("2026-10-12T05:00Z", None, ["monday"]),
}
"""Le début, la fin et les jours des événements, tels que la base les garde : à Paris, une heure de décalage l'hiver, deux
l'été."""
PLAYED_BY_A_PLUGIN = 44
"""L'événement sans liste qu'un plugin joue : il n'est pas en anomalie."""


@dataclass
class Harness:
	"""Un adaptateur, et de quoi peupler et vider ce qu'il lit."""

	repository: SearchRepository
	add: Callable[[Found], None]
	remove: Callable[[str, int], None]
	tag: Callable[[int, int], None]
	"""Pose à ce sonore l'étiquette de cet identifiant."""
	notes: dict[int, Note] = field(default_factory=dict)
	"""Ce que la base ne sait pas des éléments, pour l'adaptateur qui la lit."""

	def fill(self, category: str) -> None:
		"""La liste de ce genre, avec ses éléments."""
		for found in LISTED[category]:
			self.add(found)
			self.notes[found.identifier] = _note(found)

	def page(self, criteria: Criteria, limit: int | None = None, after: After | None = None) -> FoundPage:
		match self.repository.page(criteria, limit, after, NEVER):
			case Ok(value=page):
				return page
			case Err(error=reason):
				raise AssertionError(reason)


def _note(found: Found) -> Note:
	"""Ce que l'interface donne d'un élément à la recherche ; les jours se trient par leur rang dans la semaine."""
	if not isinstance(found, FoundEvent):
		return Note(columns=found.columns)
	key = found.recurrence
	if found.identifier in DATES:
		key = ("".join(str(rank) for rank, day in enumerate(DAYS) if day in found.recurrence)) or (
			f"~{found.recurrence}"
		)
	next_key = found.next_broadcast
	if next_key == ON_AIR:
		next_key = "0"
	replaces = found.identifier == PLAYED_BY_A_PLUGIN
	return Note(found.recurrence, key.removesuffix("~"), found.next_broadcast, next_key, replaces, found.columns)


TABLES = {"event": "events", "sequence": "sequences", "bank": "banks", "sound": "sounds", "feed": "feeds"}


def _insert(owner: psycopg.Connection[Any], found: Found) -> None:
	"""Écrit cet élément, et ce qui lui faut pour être tel."""
	names = (found.identifier, found.name, (found.public_name) or (None))
	match found:
		case FoundSound():
			_insert_sound(owner, found)
		case FoundBank():
			owner.execute(
				"INSERT INTO banks (id, internal_name, public_name, mode, no_repeat) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, %s, %s)",
				(*names, found.mode, found.no_repeat),
			)
			_fill_bank(owner, found)
		case FoundEvent():
			start, end, days = DATES.get(found.identifier, (None, None, []))
			owner.execute(
				"INSERT INTO events (id, internal_name, public_name, priority, starts_at, ends_at, recurrence_days)"
				" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s, %s::weekday[])",
				(*names, found.priority, start, end, days),
			)
			_fill_event(owner, found)
		case FoundFeed():
			owner.execute(
				"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
				(found.identifier, found.name, found.address),
			)
			owner.execute(
				"INSERT INTO sounds (type, feed_id) SELECT 'stream', %s FROM generate_series(1, %s)",
				(found.identifier, found.streams),
			)
		case Found(category="event"):
			owner.execute(
				"INSERT INTO events (id, internal_name, public_name, priority) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, 'background_programming')",
				names,
			)
		case Found(category="bank"):
			owner.execute(
				"INSERT INTO banks (id, internal_name, public_name, mode) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, 'random')",
				names,
			)
		case _:
			owner.execute(
				"INSERT INTO sequences (id, internal_name, public_name) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
				names,
			)
			if found.problem == "":
				owner.execute(
					"INSERT INTO sequence_items (sequence_id, position, sound_id) VALUES (%s, 1, %s)",
					(found.identifier, _any_sound(owner, "active")),
				)


def _insert_sound(owner: psycopg.Connection[Any], found: FoundSound) -> None:
	place = {"file": "location", "stream": "stream_url"}[found.sound_type]
	owner.execute(
		f"INSERT INTO sounds (id, type, {place}, artist, title, state, audit_requested, duration, created_at, plays)"
		" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
		(
			found.identifier,
			found.sound_type,
			found.address,
			(found.artist) or (None),
			(found.title) or (None),
			found.state,
			found.audit_requested,
			found.duration,
			found.created_at,
			found.plays,
		),
	)
	owner.execute(
		"INSERT INTO bank_sounds (bank_id, sound_id, position) SELECT id, %s, %s FROM banks WHERE internal_name = ANY(%s)",
		(found.identifier, found.identifier, found.banks.split(", ")),
	)


def _any_sound(owner: psycopg.Connection[Any], state: str) -> int:
	"""Un fichier dans cet état, pour ce qui l'appelle, d'un identifiant que n'a aucun sonore de ELEMENTS."""
	created = owner.execute(
		"INSERT INTO sounds (id, type, location, state) OVERRIDING SYSTEM VALUE"
		" SELECT COALESCE(max(id), 0) + 1000, 'file', '/srv/' || gen_random_uuid(), %s FROM sounds RETURNING id",
		(state,),
	).fetchone()
	assert created is not None
	return int(created[0])


def _fill_bank(owner: psycopg.Connection[Any], bank: FoundBank) -> None:
	"""Ses sonores, selon son anomalie, et ses répertoires : la liste n'en montre que le premier."""
	states = ["disabled", *(["corrupt"] * bank.refused)]
	if bank.problem != "without_active_sound":
		states.append("active")
	for position, state in enumerate(states, start=1):
		owner.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)",
			(bank.identifier, _any_sound(owner, state), position),
		)
	if bank.directory != "":
		owner.execute(
			"INSERT INTO bank_directories (bank_id, directory) VALUES (%s, %s), (%s, %s)",
			(bank.identifier, f"{bank.directory}/suite", bank.identifier, bank.directory),
		)


def _fill_event(owner: psycopg.Connection[Any], event: FoundEvent) -> None:
	"""Un sonore, rien, ou, pour un secours qui n'est pas local, un stream d'une banque d'une séquence."""
	if (event.problem == "empty_event") or (event.identifier == PLAYED_BY_A_PLUGIN):
		return
	if event.problem == "":
		owner.execute(
			"INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, 1, %s)",
			(event.identifier, _any_sound(owner, "active")),
		)
		return
	owner.execute(
		"WITH stream AS (INSERT INTO sounds (type, stream_url) VALUES ('stream', 'https://flux.exemple/r') RETURNING id),"
		" bank AS (INSERT INTO banks (internal_name, mode) VALUES ('Relais', 'random') RETURNING id),"
		" sequence AS (INSERT INTO sequences (internal_name) VALUES ('Relève') RETURNING id),"
		" drawn AS (INSERT INTO bank_sounds (bank_id, sound_id, position) SELECT bank.id, stream.id, 1"
		" FROM bank CROSS JOIN stream),"
		" chained AS (INSERT INTO sequence_items (sequence_id, bank_id, position)"
		" SELECT sequence.id, bank.id, 1 FROM sequence CROSS JOIN bank)"
		" INSERT INTO event_items (event_id, sequence_id, position) SELECT %s, sequence.id, 1 FROM sequence",
		(event.identifier,),
	)


def _erase(owner: psycopg.Connection[Any], category: str, identifier: int) -> None:
	"""Comme l'interface : un élément se marque supprimé ; un feed s'efface, une fois que plus aucun stream ne le suit."""
	if category == "feed":
		owner.execute("DELETE FROM sounds WHERE feed_id = %s", (identifier,))
		owner.execute("DELETE FROM feeds WHERE id = %s", (identifier,))
		return
	owner.execute(f"UPDATE {TABLES[category]} SET deleted_at = clock_timestamp() WHERE id = %s", (identifier,))


def _tag(owner: psycopg.Connection[Any], sound: int, tag: int) -> None:
	owner.execute("INSERT INTO tag_types (name) VALUES ('Ambiance') ON CONFLICT DO NOTHING")
	owner.execute(
		"INSERT INTO tags (id, tag_type_id, name) OVERRIDING SYSTEM VALUE"
		" SELECT %s, id, %s FROM tag_types WHERE name = 'Ambiance' ON CONFLICT DO NOTHING",
		(tag, f"n° {tag}"),
	)
	owner.execute("INSERT INTO sound_tags (sound_id, tag_id) VALUES (%s, %s)", (sound, tag))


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

	notes: dict[int, Note] = {}
	with connect() as owner:
		owner.autocommit = True
		yield Harness(
			PostgresSearch(as_interface, WORDS, ZONE, lambda _connection: notes),
			partial(_insert, owner),
			partial(_erase, owner),
			partial(_tag, owner),
			notes,
		)


@pytest.fixture
def memoire() -> Harness:
	repository = InMemorySearch(WORDS, DAYS, ON_AIR)
	return Harness(repository, repository.elements.append, repository.remove, repository.tag)


@pytest.fixture(params=["memoire", "postgresql"])
def empty(request: pytest.FixtureRequest) -> Harness:
	found: Harness = request.getfixturevalue(request.param)
	return found


@pytest.fixture
def harness(empty: Harness) -> Harness:
	for element in ELEMENTS:
		empty.add(element)
	return empty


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

	assert everywhere == Found(
		"sound", 1, "Aube – Matin clair", state="disabled", plays=0, artist="Aube", title="Matin clair"
	)
	assert among_sounds == next(found for found in ELEMENTS if (found.category, found.identifier) == ("sound", 1))
	assert event == Found("event", 4, "Matinale", "Le petit CAFÉ")


CREATED = datetime(2026, 10, 1, 8, 30, tzinfo=UTC)
DESCRIBED: list[Found] = [
	Found("bank", 1, "jour"),
	Found("bank", 2, "Nuit"),
	Found("bank", 3, "Matin"),
	replace(sound(1, "Aube", "Un", "/srv/1.flac"), created_at=CREATED, banks="jour, Nuit", plays=12),
	replace(sound(2, "Aube", "Deux", "/srv/2.flac"), created_at=CREATED + timedelta(days=1), banks="Matin", plays=2),
	sound(3, "Aube", "Trois", "/srv/3.flac"),
]
"""Des sonores dans des banques, l'un sans rien (https://github.com/dascritch/machincast/issues/1031)."""


@pytest.fixture
def described(empty: Harness) -> Harness:
	for element in DESCRIBED:
		empty.add(element)
	return empty


def test_un_sonore_dit_sa_creation_ses_banques_et_ses_diffusions(described: Harness) -> None:
	among_sounds = {found.identifier: found for found in described.page(Criteria("", "sound")).results}
	everywhere = {found.name: found for found in described.page(Criteria("aube")).results}

	assert among_sounds == {found.identifier: found for found in DESCRIBED if found.category == "sound"}
	for found in among_sounds.values():
		shown = everywhere[found.name]
		assert (shown.created_at, shown.banks, shown.plays) == (found.created_at, found.banks, found.plays)


def test_un_element_qui_n_est_pas_un_sonore_n_a_ni_creation_ni_banques_ni_diffusions(described: Harness) -> None:
	assert described.page(Criteria("nuit")).results == [Found("bank", 2, "Nuit")]


@pytest.mark.parametrize("category", [None, "sound"])
@pytest.mark.parametrize(
	("filters", "expected"),
	[
		((Filter("plays", "2", operator=Operator.MORE),), ["Un"]),
		((Filter("plays", "2", operator=Operator.LESS),), ["Trois"]),
		((Filter("plays", "2", keeps=False, operator=Operator.LESS),), ["Deux", "Un"]),
		((Filter("plays", "9", operator=Operator.LESS), Filter("plays", "1", operator=Operator.MORE)), ["Deux"]),
		((Filter("created", "2026-10-01", operator=Operator.MORE),), ["Deux"]),
		((Filter("created", "2026-10-02", operator=Operator.LESS),), ["Un"]),
		((Filter("created", "2026-10-02", keeps=False, operator=Operator.LESS),), ["Deux", "Trois"]),
	],
)
def test_les_diffusions_et_la_creation_d_un_sonore_le_filtrent(
	described: Harness, category: str | None, filters: tuple[Filter, ...], expected: list[str]
) -> None:
	"""https://github.com/dascritch/machincast/issues/827 : ni après ni avant ce jour, qui n'en est pas. Un sonore sans
	date de création ne répond à aucun."""
	page = described.page(Criteria("aube", category, filters=filters))

	assert sorted(name.removeprefix("Aube – ") for name in _names(page)) == expected


def test_un_element_qui_n_est_pas_un_sonore_ne_repond_a_aucun_filtre_de_sonore(described: Harness) -> None:
	few = Filter("plays", "5", operator=Operator.LESS)
	assert "jour" not in _names(described.page(Criteria(filters=(few,))))
	assert "jour" in _names(described.page(Criteria(filters=(replace(few, keeps=False),))))


@pytest.mark.parametrize("category", [None, "sound"])
@pytest.mark.parametrize(
	("column", "ascending", "descending"),
	[
		(Column.CREATED, ["Un", "Deux", "Trois"], ["Deux", "Un", "Trois"]),
		(Column.BANKS, ["Un", "Deux", "Trois"], ["Deux", "Un", "Trois"]),
		(Column.PLAYS, ["Trois", "Deux", "Un"], ["Un", "Deux", "Trois"]),
	],
)
def test_ces_colonnes_trient_et_ce_qui_n_a_rien_reste_a_la_fin(
	described: Harness, category: str | None, column: Column, ascending: list[str], descending: list[str]
) -> None:
	for wanted, reverse in ((ascending, False), (descending, True)):
		page = described.page(Criteria("aube", category, column, reverse))
		assert [name.removeprefix("Aube – ") for name in _names(page)] == wanted

		last = page.results[0]
		following = described.page(
			Criteria("aube", category, column, reverse), after=After(last.category, last.identifier, 1)
		)
		assert [name.removeprefix("Aube – ") for name in _names(following)] == wanted[1:]


def test_le_texte_ne_se_cherche_pas_dans_ces_colonnes(described: Harness) -> None:
	assert described.page(Criteria("matin", "sound")).results == []
	assert described.page(Criteria("2026-10", "sound")).results == []


def test_une_banque_supprimee_n_est_plus_dite(described: Harness) -> None:
	if isinstance(described.repository, InMemorySearch):
		pytest.skip("la doublure reçoit les banques d'un sonore toutes faites")
	described.remove("bank", 2)

	(found,) = [found for found in described.page(Criteria("", "sound")).results if found.identifier == 1]
	assert found.banks == "jour"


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


# ─── Les filtres d'une colonne (https://github.com/dascritch/machincast/issues/827) ───


@pytest.mark.parametrize(
	("text", "category", "filters", "expected"),
	[
		("", None, [Filter("artist", "Aube")], ["Aube – Avril", "Aube – Matin clair"]),
		("", None, [Filter("artist", "aube")], []),
		("", None, [Filter("artist", "")], ["Direct", "Jingle"]),
		("", "sound", [Filter("artist", "", keeps=False), Filter("title", "Avril", keeps=False)], ["Aube – Matin clair", "Zed – Café noir"]),
		("cafe", None, [Filter("category", "sound", keeps=False)], ["Café du matin", "Matinale", "Générique du café", "Tubes"]),
		("cafe", None, [Filter("artist", "Zed", keeps=False)], ["Café du matin", "Matinale", "Générique du café", "Tubes"]),
		("cafe", None, [Filter("public_name", "")], ["Café du matin", "Générique du café", "Zed – Café noir"]),
		("cafe", None, [Filter("public_name", "", keeps=False)], ["Matinale", "Tubes"]),
		("", "sound", [Filter("state", "active")], ["Jingle", "Direct"]),
		("", "sound", [Filter("type", "stream")], ["Direct"]),
		("", "sound", [Filter("location", "/srv/Mélodies/", operator=Operator.INSIDE)], ["Aube – Matin clair"]),
		("", "sound", [Filter("location", "/srv/", keeps=False, operator=Operator.INSIDE)], ["Direct"]),
		("avril", "sound", [Filter("artist", "Aube")], ["Aube – Avril"]),
	],
)  # fmt: skip
def test_un_element_repond_a_tous_les_filtres(
	harness: Harness, text: str, category: str | None, filters: list[Filter], expected: list[str]
) -> None:
	page = harness.page(Criteria(text, category, filters=tuple(filters)))

	assert sorted(_names(page)) == sorted(expected)
	assert page.total == len(expected)


def test_les_pages_d_un_filtre_se_suivent(harness: Harness) -> None:
	criteria = Criteria(filters=(Filter("artist", "Aube"),))

	first = harness.page(criteria, 1)
	last = first.results[-1]
	second = harness.page(criteria, 1, After(last.category, last.identifier, 1))

	assert (_names(first), _names(second), first.total) == (["Aube – Avril"], ["Aube – Matin clair"], 2)


@pytest.mark.parametrize(
	("category", "filter_", "expected"),
	[
		("bank", Filter("mode", "random"), ["Automne", "Projets"]),
		("bank", Filter("public_name", "", keeps=False), ["Jingles", "Projets"]),
		("sequence", Filter("public_name", ""), ["Brouillon"]),
		("event", Filter("priority", "show"), ["Journal", "Magazine", "Nocturne"]),
	],
)
def test_une_liste_se_filtre_par_ses_colonnes(
	empty: Harness, category: str, filter_: Filter, expected: list[str]
) -> None:
	empty.fill(category)

	page = empty.page(Criteria("", category, filters=(filter_,)))

	assert (sorted(_names(page)), page.overall) == (expected, len(LISTED[category]))


# ─── Les filtres d'un sonore (https://github.com/dascritch/machincast/issues/827) ───


def _carrying(tag: str, *, keeps: bool = True) -> Filter:
	return Filter("tag", tag, keeps, Operator.CARRIES)


def _tagged(harness: Harness) -> None:
	"""« Matin clair » et « Café noir » portent l'étiquette 7 ; « Café noir » et « Jingle », la 8."""
	for tagged, tag in ((1, 7), (3, 7), (3, 8), (4, 8)):
		harness.tag(tagged, tag)


@pytest.mark.parametrize(
	("text", "filters", "expected"),
	[
		("", (_carrying("7"),), ["Aube – Matin clair", "Zed – Café noir"]),
		("", (_carrying("7"), _carrying("8")), ["Zed – Café noir"]),
		("", (_carrying("7"), _carrying("8", keeps=False)), ["Aube – Matin clair"]),
		("", (_carrying(""),), ["Aube – Avril", "Direct"]),
		("café", (_carrying("7"),), ["Zed – Café noir"]),
		("café", (_carrying("7", keeps=False),), ["Café du matin", "Matinale", "Générique du café", "Tubes"]),
		("café", (_carrying("9"),), []),
	],
)
def test_une_etiquette_ne_trouve_que_ses_sonores(
	harness: Harness, text: str, filters: tuple[Filter, ...], expected: list[str]
) -> None:
	"""https://github.com/dascritch/machincast/issues/1099 ; une banque n'est pas un sonore sans étiquette."""
	_tagged(harness)

	page = harness.page(Criteria(text, filters=filters))

	assert (sorted(_names(page)), page.total) == (sorted(expected), len(expected))


def test_les_pages_d_une_etiquette_se_suivent(harness: Harness) -> None:
	_tagged(harness)
	criteria = Criteria(filters=(_carrying("8"),), sort=Column.NAME, descending=True)

	first = harness.page(criteria, 1)
	last = first.results[-1]
	second = harness.page(criteria, 1, After(last.category, last.identifier, 1))

	assert (_names(first), _names(second), first.total) == (["Zed – Café noir"], ["Jingle"], 2)


def test_un_element_supprime_ne_se_trouve_plus_ni_ne_se_compte(harness: Harness) -> None:
	harness.remove("sound", 3)

	assert "Zed – Café noir" not in _names(harness.page(Criteria("cafe")))
	assert harness.page(Criteria("", "sound")).overall == 4


@pytest.mark.parametrize("category", list(LISTED))
def test_une_liste_rend_ses_elements_en_entier(empty: Harness, category: str) -> None:
	"""https://github.com/dascritch/machincast/issues/1009"""
	empty.fill(category)

	page = empty.page(Criteria("", category))

	assert page.results == LISTED[category]
	assert (page.total, page.overall) == (len(LISTED[category]), len(LISTED[category]))
	assert page.anomalies == sum(found.problem != "" for found in LISTED[category])


@pytest.mark.parametrize(
	("category", "text", "identifiers"),
	[
		("bank", "JING", [22]),
		("bank", "thune", [22]),
		("bank", "srv/proj", [23]),
		("bank", "suite", []),
		("bank", "aleatoire", [21, 23]),
		("bank", "oui", [22]),
		("bank", "⚠️", [23, 24]),
		("bank", "bleu", [22]),
		("bank", "thuné oui", []),
		("sequence", "ecoutez", [33]),
		("sequence", "vide", [31]),
		("sequence", "⚠️", [31]),
		("event", "infos", [42]),
		("event", "special", [45]),
		("event", "fil mus", [41]),
		("event", "20:00", [43]),
		("event", "12:30", [42]),
		("event", "2026-12-24 01", [45]),
		("event", "2026-10-12", []),
		("event", "lundi, mer", [43]),
		("event", "magazine", [45, 43]),
		("event", "2026-10-19", [43]),
		("event", "antenne", [41]),
		("event", "non local", [46]),
		("event", "vide", [42]),
		("event", "⚠️", [42, 46]),
		("feed", "ete", [52]),
		("feed", "flux.", [51]),
		("feed", "10", [51]),
		("feed", "rien de tel", []),
	],
)
def test_une_liste_se_cherche_dans_tout_ce_qu_elle_montre(
	empty: Harness, category: str, text: str, identifiers: list[int]
) -> None:
	empty.fill(category)

	page = empty.page(Criteria(text, category))

	assert _identifiers(page) == identifiers
	assert (page.total, page.overall) == (len(identifiers), len(LISTED[category]))


@pytest.mark.parametrize(
	("category", "sort", "ascending", "descending"),
	[
		("bank", Column.NAME, [21, 22, 23, 24], [24, 23, 22, 21]),
		("bank", Column.PUBLIC_NAME, [23, 22, 21, 24], [22, 23, 21, 24]),
		("bank", Column.ANOMALY, [21, 22, 23, 24], [23, 24, 21, 22]),
		("bank", Column.MODE, [21, 23, 24, 22], [22, 24, 21, 23]),
		("bank", Column.NO_REPEAT, [21, 23, 24, 22], [22, 21, 23, 24]),
		("bank", Column.DIRECTORY, [22, 23, 21, 24], [23, 22, 21, 24]),
		("bank", 0, [22, 21, 23, 24], [21, 22, 23, 24]),
		("bank", 1, [24, 21, 22, 23], [22, 21, 24, 23]),
		("sequence", Column.NAME, [31, 32, 33], [33, 32, 31]),
		("sequence", Column.PUBLIC_NAME, [32, 33, 31], [33, 32, 31]),
		("sequence", Column.ANOMALY, [32, 33, 31], [31, 32, 33]),
		("sequence", Column.PROBLEM, [31, 32, 33], [31, 32, 33]),
		("event", Column.NAME, [41, 42, 43, 44, 45, 46], [46, 45, 44, 43, 42, 41]),
		("event", Column.PUBLIC_NAME, [42, 44, 45, 43, 41, 46], [44, 42, 45, 43, 41, 46]),
		("event", Column.PRIORITY, [45, 42, 43, 44, 41, 46], [46, 41, 42, 43, 44, 45]),
		("event", Column.START, [44, 43, 42, 45, 41, 46], [45, 42, 43, 44, 41, 46]),
		("event", Column.END, [44, 43, 42, 45, 41, 46], [45, 42, 43, 44, 41, 46]),
		("event", Column.RECURRENCE, [43, 44, 45, 42, 41, 46], [45, 44, 43, 42, 41, 46]),
		("event", Column.NEXT_BROADCAST, [41, 43, 44, 42, 45, 46], [42, 44, 43, 41, 45, 46]),
		("event", Column.PROBLEM, [42, 46, 45, 43, 44, 41], [46, 42, 45, 43, 44, 41]),
		("event", Column.ANOMALY, [45, 43, 44, 41, 42, 46], [42, 46, 45, 43, 44, 41]),
		("feed", Column.NAME, [51, 52], [52, 51]),
		("feed", Column.ADDRESS, [52, 51], [51, 52]),
		("feed", Column.STREAMS, [52, 51], [51, 52]),
	],
)
def test_une_liste_se_trie_par_chaque_colonne(
	empty: Harness, category: str, sort: Column | int, ascending: list[int], descending: list[int]
) -> None:
	"""Une cellule vide reste à la fin, dans les deux sens ; un nombre est la colonne d'un plugin, par son rang."""
	empty.fill(category)

	assert _identifiers(empty.page(Criteria("", category, sort))) == ascending
	assert _identifiers(empty.page(Criteria("", category, sort, descending=True))) == descending


def test_un_evenement_sans_fin_reste_a_la_fin_du_tri_qu_il_revienne_ou_non(empty: Harness) -> None:
	empty.fill("event")
	endless = FoundEvent("event", ENDLESS, "Antenne libre", priority="show", start="07:00", recurrence="lundi")
	empty.add(endless)
	empty.notes[ENDLESS] = _note(endless)

	assert _identifiers(empty.page(Criteria("", "event", Column.END))) == [44, 43, 42, 45, ENDLESS, 41, 46]
	assert _identifiers(empty.page(Criteria("", "event", Column.END, descending=True))) == [
		45,
		42,
		43,
		44,
		ENDLESS,
		41,
		46,
	]


def test_une_liste_ne_cherche_que_parmi_les_elements_offerts(empty: Harness) -> None:
	empty.fill("bank")

	everything = empty.page(Criteria("", "bank", among=(24, 22, 99)))
	one = empty.page(Criteria("spots", "bank", among=(24, 22, 99)))
	other = empty.page(Criteria("projets", "bank", among=(24, 22, 99)))

	assert (_identifiers(everything), everything.overall) == ([22, 24], 2)
	assert (_identifiers(one), one.total, one.overall) == ([24], 1, 2)
	assert (_identifiers(other), other.total, other.overall) == ([], 0, 2)


@pytest.mark.parametrize("category", list(LISTED))
def test_les_pages_d_une_liste_se_suivent(empty: Harness, category: str) -> None:
	empty.fill(category)
	expected = [found.identifier for found in LISTED[category]]

	read = _identifiers(empty.page(Criteria("", category), 1))
	while len(read) < len(expected):
		read += _identifiers(empty.page(Criteria("", category), 1, After(category, read[-1], len(read))))

	assert read == expected


@pytest.mark.parametrize("category", list(LISTED))
def test_un_element_supprime_quitte_la_liste_de_son_genre(empty: Harness, category: str) -> None:
	empty.fill(category)
	first, *others = [found.identifier for found in LISTED[category]]
	empty.remove(category, first)

	page = empty.page(Criteria("", category))

	assert (_identifiers(page), page.total, page.overall) == (others, len(others), len(others))


def test_une_recherche_arretee_rend_une_erreur(harness: Harness) -> None:
	"""Tenue par une base occupée, elle s'arrête sans attendre qu'elle se libère."""
	stop = threading.Event()
	with Held(harness.repository):
		threading.Timer(0.05, stop.set).start()
		start = time.monotonic()
		answer = harness.repository.page(Criteria("cafe"), 2, None, stop)
	assert isinstance(answer, Err), answer
	assert time.monotonic() - start < 2

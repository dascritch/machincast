"""Suite de contrat du port de la liste d'éléments d'une séquence ou d'un événement (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.items_postgres import PostgresItems
from machincast.interface.items_repository import ItemPage, ItemsRepository, ListItem
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.items import InMemoryItems

PARENT, OTHER, EMPTY = 900_001, 900_002, 900_003
SOUND, STREAM, BANK = 900_001, 900_002, 900_001
FIRST = ListItem(900_001, "sound", SOUND)
SECOND = ListItem(900_002, "bank", BANK)
THIRD = ListItem(900_003, "sound", SOUND)
FOURTH = ListItem(900_004, "sound", STREAM)
ITEMS = [FIRST, SECOND, THIRD, FOURTH]
FOREIGN = ListItem(900_009, "bank", BANK)
"""La ligne d'une autre séquence."""

type Case = tuple[ItemsRepository, Callable[[], None]]
"""L'adaptateur, aux séquences PARENT, de lignes ITEMS, OTHER, de ligne FOREIGN, et EMPTY ; et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		for identifier in (PARENT, OTHER, EMPTY):
			owner.execute(
				"INSERT INTO sequences (id, internal_name) OVERRIDING SYSTEM VALUE VALUES (%s, %s)",
				(identifier, f"Séquence {identifier}"),
			)
		owner.execute(
			"INSERT INTO sounds (id, type, location, stream_url) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'file', '/srv/neige.flac', NULL), (%s, 'stream', NULL, 'https://radio.example')",
			(SOUND, STREAM),
		)
		owner.execute(
			"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE VALUES (%s, 'Titres', 'random')",
			(BANK,),
		)
		for parent, items in ((PARENT, ITEMS), (OTHER, [FOREIGN])):
			for position, item in enumerate(items, start=1):
				owner.execute(
					f"INSERT INTO sequence_items (id, sequence_id, position, {item.category}_id) OVERRIDING SYSTEM VALUE"
					" VALUES (%s, %s, %s, %s)",
					(item.line, parent, position, item.element),
				)
		owner.commit()
		yield PostgresItems(writer, "sequence"), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryItems(streams=[STREAM])
	repository.lists = {PARENT: list(ITEMS), OTHER: [FOREIGN]}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_whole_list_comes_in_its_order(case: Case) -> None:
	items, _lose = case
	assert items.page(PARENT, 0, None) == ItemPage(ITEMS)
	assert items.page(PARENT, 0, len(ITEMS)) == ItemPage(ITEMS)
	assert items.page(EMPTY, 0, 10) == ItemPage([])


def test_a_page_says_what_is_left_after_it(case: Case) -> None:
	items, _lose = case
	assert items.page(PARENT, 0, 1) == ItemPage([FIRST], 1, 3, stream_left=True)
	assert items.page(PARENT, 1, 2) == ItemPage([SECOND, THIRD], 3, 1, stream_left=True)
	assert items.page(PARENT, 3, 2) == ItemPage([FOURTH])


def test_a_tail_without_stream_says_so(case: Case) -> None:
	items, _lose = case
	items.replace(PARENT, [FOURTH, FIRST, SECOND])
	assert items.page(PARENT, 0, 1) == ItemPage([FOURTH], 1, 2, stream_left=False)


def test_kept_lines_keep_their_identifier_at_their_new_place(case: Case) -> None:
	items, _lose = case
	items.replace(PARENT, [THIRD, ListItem(None, "bank", BANK), FIRST])
	found = items.page(PARENT, 0, None).items
	assert [found[0], found[2]] == [THIRD, FIRST]
	assert (found[1].category, found[1].element) == ("bank", BANK)
	assert found[1].line not in (None, *(item.line for item in ITEMS))


def test_a_line_is_never_taken_from_another_list(case: Case) -> None:
	items, _lose = case
	items.replace(PARENT, [FIRST, FOREIGN])
	assert items.page(PARENT, 0, None).items == [FIRST]
	assert items.page(OTHER, 0, None).items == [FOREIGN]


def test_an_emptied_list_is_empty(case: Case) -> None:
	items, _lose = case
	items.replace(PARENT, [])
	assert items.page(PARENT, 0, None) == ItemPage([])


def test_a_lost_database_is_unreachable(case: Case) -> None:
	items, lose = case
	lose()
	with pytest.raises(Unreachable):
		items.page(PARENT, 0, None)
	with pytest.raises(Unreachable):
		items.replace(PARENT, [])


def test_the_list_of_an_event_also_has_sequences(request: pytest.FixtureRequest) -> None:
	"""De PostgreSQL seul : la doublure ne connaît pas les colonnes de chaque liste."""
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.execute(
			"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (%s, 'Matinale', 'fallback')",
			(PARENT,),
		)
		owner.execute(
			"INSERT INTO sequences (id, internal_name) OVERRIDING SYSTEM VALUE VALUES (%s, 'Habillage')", (OTHER,)
		)
		owner.commit()
		items = PostgresItems(writer, "event")
		items.replace(PARENT, [ListItem(None, "sequence", OTHER)])
		assert [(item.category, item.element) for item in items.page(PARENT, 0, None).items] == [("sequence", OTHER)]

"""Suite de contrat du port de ce qui peut entrer dans une liste (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.elements_postgres import PostgresElements
from machincast.interface.elements_repository import (
	ElementsRepository,
	ListedBank,
	ListedFeed,
	ListedSequence,
	ListedSound,
)
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.elements import InMemoryElements

FILE_SOUND = ListedSound(900_001, "Les Gaufres", "Neige", "/srv/neige.flac", "/srv/neige.flac")
STREAM = ListedSound(900_002, None, "Direct", None, "https://flux.example")
BANK = ListedBank(900_001, "Titres", "random", no_repeat=False)
MARKED = ListedBank(900_002, "Jingles", "sequential", no_repeat=True)
SEQUENCE = ListedSequence(900_001, "Habillage", 2, MARKED.identifier, None)
FEED, SILENT_FEED, ABSENT = 900_001, 900_002, 900_009
FEEDS = {
	FEED: ListedFeed("Infos", "https://flux.example", STREAM.identifier),
	SILENT_FEED: ListedFeed("Bourse", "https://bourse.example", None),
}

type Case = tuple[ElementsRepository, Callable[[], None]]
"""L'adaptateur, aux sonores FILE_SOUND et STREAM, aux banques BANK et MARKED, à la séquence SEQUENCE et aux feeds FEEDS ;
et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		for identifier, feed in FEEDS.items():
			owner.execute(
				"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
				(identifier, feed.name, feed.url),
			)
		owner.execute(
			"INSERT INTO sounds (id, type, artist, title, location, feed_id) OVERRIDING SYSTEM VALUE VALUES"
			" (%s, 'file', 'Les Gaufres', 'Neige', '/srv/neige.flac', NULL), (%s, 'stream', NULL, 'Direct', NULL, %s)",
			(FILE_SOUND.identifier, STREAM.identifier, FEED),
		)
		for bank in (BANK, MARKED):
			owner.execute(
				"INSERT INTO banks (id, internal_name, mode, no_repeat) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s)",
				(bank.identifier, bank.name, bank.mode, bank.no_repeat),
			)
		owner.execute(
			"INSERT INTO sequences (id, internal_name) OVERRIDING SYSTEM VALUE VALUES (%s, 'Habillage')",
			(SEQUENCE.identifier,),
		)
		owner.execute(
			"INSERT INTO sequence_items (sequence_id, position, bank_id, sound_id) VALUES (%s, 1, %s, NULL), (%s, 2, NULL, %s)",
			(SEQUENCE.identifier, MARKED.identifier, SEQUENCE.identifier, FILE_SOUND.identifier),
		)
		owner.commit()
		yield PostgresElements(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryElements()
	repository.sounds, repository.banks, repository.sequences = [FILE_SOUND, STREAM], [BANK, MARKED], [SEQUENCE]
	repository.feeds = dict(FEEDS)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


@pytest.mark.parametrize(
	("category", "expected"), [("sound", [FILE_SOUND, STREAM]), ("bank", [BANK, MARKED]), ("sequence", [SEQUENCE])]
)
def test_the_elements_of_a_kind_say_what_their_line_shows(case: Case, category: str, expected: list[object]) -> None:
	elements, _lose = case
	identifiers = [900_001, 900_002, ABSENT]
	found = sorted(elements.listed(category, identifiers), key=lambda element: str(element.identifier))
	assert found == expected
	assert elements.existing(category, identifiers) == {element.identifier for element in found}


def test_a_file_already_in_the_database_has_its_sound(case: Case) -> None:
	elements, _lose = case
	assert elements.sounds_per_file(["/srv/neige.flac", "/srv/inconnu.flac"]) == [FILE_SOUND]


def test_a_feed_gives_its_stream_once_it_has_one(case: Case) -> None:
	elements, _lose = case
	assert [elements.feed(feed) for feed in (FEED, SILENT_FEED, ABSENT)] == [FEEDS[FEED], FEEDS[SILENT_FEED], None]
	stream = elements.add_stream(SILENT_FEED, "Bourse")
	assert elements.feed(SILENT_FEED) == ListedFeed("Bourse", "https://bourse.example", stream)
	assert elements.listed("sound", [stream]) == [ListedSound(stream, None, "Bourse", None, "https://bourse.example")]


def test_the_kinds_with_something_to_offer_and_the_marked_banks(case: Case) -> None:
	elements, _lose = case
	assert elements.offered() == {"sound", "bank", "sequence", "feed"}
	assert elements.no_repeat_banks() == {MARKED.identifier: "Jingles"}


def test_an_empty_database_offers_nothing(request: pytest.FixtureRequest) -> None:
	assert InMemoryElements().offered() == frozenset()
	with as_interface(contract_database(request)) as reader:
		assert PostgresElements(reader).offered() == frozenset()


def test_a_lost_database_is_unreachable(case: Case) -> None:
	elements, lose = case
	lose()
	for operation in (
		lambda: elements.listed("sound", [900_001]),
		lambda: elements.sounds_per_file(["/srv/neige.flac"]),
		lambda: elements.existing("bank", [900_001]),
		lambda: elements.feed(FEED),
		lambda: elements.add_stream(SILENT_FEED, "Bourse"),
		elements.offered,
		elements.no_repeat_banks,
	):
		with pytest.raises(Unreachable):
			operation()

"""Suite de contrat du port des feeds des entrées audio (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pytest

from machincast.interface.input_feeds_postgres import PostgresInputFeeds
from machincast.interface.input_feeds_repository import InputFeedsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.input_feeds import InMemoryInputFeeds

STUDIO, RADIO = 900_001, 900_002
NAMES = {STUDIO: "Studio A", RADIO: "Radio voisine"}


@dataclass(frozen=True)
class Case:
	"""L'adaptateur, au feed d'entrée « Studio A », et à celui, à une adresse, d'une radio voisine."""

	feeds: InputFeedsRepository
	names: Callable[[], dict[int, str]]
	streams: Callable[[], dict[int, str]]
	"""Le titre des streams actifs qui suivent un feed."""
	lose: Callable[[], None]


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		owner.execute(
			"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (%s, 'Studio A', 'input:alsa.studio'),"
			" (%s, 'Radio voisine', 'https://radio.exemple/input:direct')",
			(STUDIO, RADIO),
		)

		def names() -> dict[int, str]:
			return dict(owner.execute("SELECT id, name FROM feeds").fetchall())

		def streams() -> dict[int, str]:
			lines = owner.execute("SELECT feed_id, title FROM sounds WHERE type = 'stream' AND state = 'active'")
			return dict(lines.fetchall())

		yield Case(PostgresInputFeeds(writer), names, streams, writer.close)


@pytest.fixture
def memory() -> Case:
	repository = InMemoryInputFeeds()
	repository.names, repository.devices = dict(NAMES), {"alsa.studio": STUDIO}

	def lose() -> None:
		repository.error = "connexion perdue"

	return Case(repository, lambda: repository.names, lambda: repository.streams, lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_only_the_feeds_of_audio_inputs_are_found_by_device(case: Case) -> None:
	assert case.feeds.feeds() == {"alsa.studio": STUDIO}


def test_a_name_is_taken_by_any_other_feed(case: Case) -> None:
	taken = case.feeds.name_taken
	assert (taken("Studio A", None), taken("Studio A", RADIO), taken("Radio voisine", STUDIO)) == (True, True, True)
	assert (taken("Studio A", STUDIO), taken("Studio B", None)) == (False, False)


def test_a_new_input_has_its_feed_and_a_stream_that_follows_it(case: Case) -> None:
	case.feeds.insert("Studio B", "alsa.studio_b")
	created = case.feeds.feeds()["alsa.studio_b"]
	assert case.names() == {**NAMES, created: "Studio B"}
	assert case.streams() == {created: "Studio B"}


def test_a_feed_changes_its_name_alone(case: Case) -> None:
	case.feeds.change_name(STUDIO, "Plateau 2")
	case.feeds.change_name(RADIO, "Radio voisine")
	assert case.names() == {STUDIO: "Plateau 2", RADIO: "Radio voisine"}
	assert case.feeds.feeds() == {"alsa.studio": STUDIO}


def test_an_error_undoes_what_was_written_together(case: Case) -> None:
	with pytest.raises(ZeroDivisionError), case.feeds.together():
		case.feeds.insert("Studio B", "alsa.studio_b")
		case.feeds.change_name(STUDIO, "Plateau 2")
		raise ZeroDivisionError
	assert (case.names(), case.streams(), case.feeds.feeds()) == (NAMES, {}, {"alsa.studio": STUDIO})


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (
		case.feeds.feeds,
		lambda: case.feeds.name_taken("Studio A", None),
		lambda: case.feeds.insert("Studio B", "alsa.studio_b"),
		lambda: case.feeds.change_name(STUDIO, "Plateau 2"),
	):
		with pytest.raises(Unreachable):
			operation()
	with pytest.raises(Unreachable), case.feeds.together():
		pass

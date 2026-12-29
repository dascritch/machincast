"""Suite de contrat du port des coupures de l'antenne (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.cuts_postgres import PostgresCuts
from machincast.interface.cuts_repository import CutsRepository, Fallback, FeedStream
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.cuts import InMemoryCuts

FALLBACK = [Fallback(1, "Secours"), Fallback(2, "Panne")]
FEED, ASLEEP, UNFOLLOWED = 10, 11, 12
STREAMS = {FEED: [FeedStream(20, False), FeedStream(22, True), FeedStream(21, True)], ASLEEP: [FeedStream(23, False)]}

type Case = tuple[CutsRepository, Callable[[], None]]
"""L'adaptateur, aux secours FALLBACK et aux streams STREAMS, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		for event in FALLBACK:
			owner.execute(
				"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'fallback')",
				(event.identifier, event.name),
			)
		owner.execute(
			"INSERT INTO events (id, internal_name, priority, deleted_at) OVERRIDING SYSTEM VALUE"
			" VALUES (8, 'Supprimé', 'fallback', now()), (9, 'Fil de jour', 'background_programming', NULL)"
		)
		for feed in (FEED, ASLEEP, UNFOLLOWED):
			owner.execute(
				"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
				(feed, f"Feed {feed}", f"https://radio.example/{feed}"),
			)
		for feed, streams in STREAMS.items():
			for stream in streams:
				state = {True: "active", False: "disabled"}[stream.active]
				owner.execute(
					"INSERT INTO sounds (id, type, feed_id, state) OVERRIDING SYSTEM VALUE VALUES (%s, 'stream', %s, %s)",
					(stream.identifier, feed, state),
				)
		owner.commit()
		yield PostgresCuts(reader), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryCuts()
	repository.fallback = list(FALLBACK)
	repository.streams = dict(STREAMS)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_fallback_events_come_by_name(case: Case) -> None:
	cuts, _lose = case
	assert cuts.fallback_events() == [Fallback(2, "Panne"), Fallback(1, "Secours")]


@pytest.mark.parametrize(
	("feed", "expected"),
	[(FEED, FeedStream(21, True)), (ASLEEP, FeedStream(23, False)), (UNFOLLOWED, FeedStream())],
	ids=["le plus ancien des actifs", "un stream désactivé", "aucun stream"],
)
def test_a_feed_has_one_stream_an_active_one_first(case: Case, feed: int, expected: FeedStream) -> None:
	cuts, _lose = case
	assert cuts.feed_stream(feed) == expected


def test_a_lost_database_is_unreachable(case: Case) -> None:
	cuts, lose = case
	lose()
	with pytest.raises(Unreachable):
		cuts.fallback_events()
	with pytest.raises(Unreachable):
		cuts.feed_stream(FEED)

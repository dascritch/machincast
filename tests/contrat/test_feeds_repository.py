"""Suite de contrat du port de la fiche d'un feed (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass, replace
from datetime import timedelta

import pytest

from machincast.interface.feeds_postgres import PostgresFeeds
from machincast.interface.feeds_repository import EditedFeed, FeedsRepository, StoredFeed
from machincast.interface.insertions_repository import Named
from machincast.plugins.repository import Unreachable
from machincast.shared.feed_access import BASIC, HEADER, Authentication
from machincast.shared.parameters import MissingSecretKey
from machincast.shared.result import Err, Ok
from tests.contrat.databases import Connect, Connection, as_interface, contract_database
from tests.doubles.feeds import InMemoryFeeds

FEED, OTHER, ABSENT = 900_001, 900_002, 900_009
URL = "https://machin.exemple/live"
STORED = StoredFeed("Radio Machin", URL, timedelta(seconds=2))
STREAMS = [Named(900_004, "direct"), Named(900_005, URL), Named(900_003, "nuit")]
"""Tout en minuscules : leur ordre ne dépend pas de la langue de la base."""
KEY, OTHER_KEY = "une clé de test", "une autre clé"
SECRET = "hackme"
ACCOUNT = Authentication(BASIC, user="radio", secret=SECRET)
EDITED = EditedFeed(
	"Radio Truc", "https://truc.exemple/live", timedelta(seconds=6), ACCOUNT, ("https://relais.exemple",)
)


@dataclass(frozen=True)
class Case:
	"""L'adaptateur, aux feeds « Radio Machin », que suivent trois streams, dont un sans titre, et « Radio Bidule », que
	rien ne suit."""

	feeds: FeedsRepository
	without_key: FeedsRepository
	other_key: FeedsRepository
	"""Les mêmes feeds, sans la clé des secrets, ou avec une autre."""
	lose: Callable[[], None]


@pytest.fixture
def connect(request: pytest.FixtureRequest) -> Connect:
	return contract_database(request)


@pytest.fixture
def owner(connect: Connect) -> Iterator[Connection]:
	with connect() as connection:
		connection.autocommit = True
		connection.execute(
			"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'Radio Machin', %s), (%s, 'Radio Bidule', 'https://bidule.exemple/live')",
			(FEED, URL, OTHER),
		)
		connection.execute(
			"INSERT INTO sounds (id, type, feed_id, title, state, deleted_at) OVERRIDING SYSTEM VALUE"
			" SELECT v.id, 'stream', %s, v.title, 'active', v.deleted_at FROM (VALUES"
			" (900003, 'nuit', NULL::timestamptz), (900004, 'direct', NULL), (900005, NULL, NULL),"
			" (900006, 'aube', now())) AS v (id, title, deleted_at)",
			(FEED,),
		)
		yield connection


@pytest.fixture
def postgresql(connect: Connect, owner: Connection) -> Iterator[Case]:
	with as_interface(connect) as writer:
		yield Case(
			PostgresFeeds(writer, KEY), PostgresFeeds(writer, None), PostgresFeeds(writer, OTHER_KEY), writer.close
		)


@pytest.fixture
def memory() -> Case:
	feeds = InMemoryFeeds(KEY)
	feeds.feeds = {FEED: STORED, OTHER: replace(STORED, name="Radio Bidule")}
	feeds.following = {FEED: [(900_003, "nuit"), (900_004, "direct"), (900_005, None)]}

	def lose() -> None:
		feeds.error = "connexion perdue"

	return Case(feeds, feeds.under(None), feeds.under(OTHER_KEY), lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_feed_says_its_fields_and_the_streams_that_follow_it(case: Case) -> None:
	assert (case.feeds.feed(FEED), case.feeds.feed(ABSENT)) == (STORED, None)
	assert (case.feeds.streams(FEED), case.feeds.streams(OTHER)) == (STREAMS, [])


def test_a_written_feed_is_read_back_without_its_secret(case: Case) -> None:
	read = StoredFeed(
		EDITED.name, EDITED.url, EDITED.buffer, replace(ACCOUNT, secret=""), True, ("https://relais.exemple",)
	)
	identifier = case.feeds.insert(EDITED)
	case.feeds.update(FEED, replace(EDITED, name="Radio Chose"))
	assert (case.feeds.feed(identifier), case.feeds.feed(FEED)) == (read, replace(read, name="Radio Chose"))
	assert (case.feeds.secret(identifier), case.feeds.secret(FEED)) == (Ok(SECRET), Ok(SECRET))


def test_an_empty_secret_keeps_the_stored_one_until_the_authentication_goes(case: Case) -> None:
	case.feeds.update(FEED, EDITED)
	header = Authentication(HEADER, header="Authorization")
	case.feeds.update(FEED, replace(EDITED, authentication=header))
	assert case.feeds.secret(FEED) == Ok(SECRET)
	case.feeds.update(FEED, replace(EDITED, authentication=None))
	assert case.feeds.secret(FEED) == Ok("")
	case.feeds.update(FEED, replace(EDITED, authentication=header))
	found = case.feeds.feed(FEED)
	assert found is not None
	assert (found.authentication, found.has_secret) == (header, False)


def test_without_a_key_no_secret_is_written_nor_the_rest(case: Case) -> None:
	with pytest.raises(MissingSecretKey):
		case.without_key.update(FEED, EDITED)
	with pytest.raises(MissingSecretKey):
		case.without_key.insert(EDITED)
	assert case.feeds.feed(FEED) == STORED
	assert not case.feeds.name_taken(EDITED.name, None)


def test_without_a_key_the_rest_is_written_and_the_secret_stays(case: Case) -> None:
	case.feeds.update(FEED, EDITED)
	case.without_key.update(FEED, replace(EDITED, name="Radio Chose", authentication=replace(ACCOUNT, secret="")))
	assert case.feeds.name_taken("Radio Chose", None)
	assert (case.without_key.secret(FEED), case.feeds.secret(FEED)) == (Ok(""), Ok(SECRET))


def test_another_key_does_not_decrypt_the_secret(case: Case) -> None:
	case.feeds.update(FEED, EDITED)
	assert isinstance(case.other_key.secret(FEED), Err)
	assert case.feeds.secret(FEED) == Ok(SECRET)


def test_a_name_is_taken_by_another_feed(case: Case) -> None:
	assert case.feeds.name_taken("Radio Machin", None)
	assert case.feeds.name_taken("Radio Machin", OTHER)
	assert not case.feeds.name_taken("Radio Machin", FEED)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (
		lambda: case.feeds.feed(FEED),
		lambda: case.feeds.streams(FEED),
		lambda: case.feeds.name_taken("Radio Machin", None),
		lambda: case.feeds.insert(EDITED),
		lambda: case.feeds.update(FEED, EDITED),
		lambda: case.feeds.secret(FEED),
	):
		with pytest.raises(Unreachable):
			operation()


def test_the_secret_is_encrypted_and_the_property_of_a_plugin_stays(postgresql: Case, owner: Connection) -> None:
	owner.execute("""UPDATE feeds SET properties = '{"greffon": {"ton": 3}}' WHERE id = %s""", (FEED,))
	postgresql.feeds.update(FEED, EDITED)
	line = owner.execute("SELECT properties, properties::text FROM feeds WHERE id = %s", (FEED,)).fetchone()
	assert line is not None
	properties, text = line
	assert properties["greffon"] == {"ton": 3}
	assert SECRET not in text

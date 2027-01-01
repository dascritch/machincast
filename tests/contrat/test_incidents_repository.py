"""Suite de contrat du port de l'écran des incidents (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresIncidents, sous le rôle de l'interface. Les
genres, que ce port lit aussi, ont la leur (test_kinds_repository.py).
"""

from collections.abc import Callable, Iterator, Sequence
from datetime import UTC, datetime, timedelta

import pytest

from machincast.interface.filters import Filter
from machincast.interface.incidents_postgres import PostgresIncidents
from machincast.interface.incidents_repository import Cited, CitedSound, IncidentsRepository, LogEntry
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connection, as_interface, contract_database
from tests.doubles.incidents import InMemoryIncidents

START = datetime(2026, 12, 28, 10, 0, tzinfo=UTC)
FILE = CitedSound(7, "Les Gaufres", "Spot", "/srv/pubs/spot.flac", None)
STREAM = CitedSound(8, None, None, None, "https://flux.exemple/direct")
PUBS, SHOW = Cited(4, "Publicité"), Cited(3, "Continue")
ENTRIES = [
	LogEntry(1, START, "info", "start", "Machin player"),
	LogEntry(2, START + timedelta(minutes=1), "warning", "changed file", "taille changée", FILE, PUBS, SHOW),
	LogEntry(3, START + timedelta(minutes=2), "incident", "stream failed", "", STREAM, Cited(), SHOW),
	LogEntry(4, START + timedelta(minutes=2), "warning", "dead air", "rien à diffuser"),
]

type Case = tuple[IncidentsRepository, Callable[[Sequence[LogEntry]], None], Callable[[], None]]
"""L'adaptateur, de quoi écrire le log et ce qu'il cite, et de quoi perdre la base."""


def _write(owner: Connection, entries: Sequence[LogEntry]) -> None:
	for sound in {entry.sound for entry in entries if entry.sound.identifier is not None}:
		kind = {True: "stream", False: "file"}[sound.location is None]
		owner.execute(
			"INSERT INTO sounds (id, type, artist, title, location, stream_url) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, %s, %s, %s, %s, %s)",
			(sound.identifier, kind, sound.artist, sound.title, sound.location, sound.address),
		)
	for bank in {entry.bank for entry in entries if entry.bank.identifier is not None}:
		owner.execute(
			"INSERT INTO banks (id, internal_name, mode) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'random')", bank
		)
	for event in {entry.event for entry in entries if entry.event.identifier is not None}:
		owner.execute(
			"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, %s, 'background_programming')",
			event,
		)
	for entry in entries:
		owner.execute(
			"INSERT INTO log (id, logged_at, level, kind, message, sound_id, bank_id, event_id)"
			" OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
			(*entry[:5], entry.sound.identifier, entry.bank.identifier, entry.event.identifier),
		)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True
		owner.execute("DELETE FROM log")
		yield PostgresIncidents(reader), lambda entries: _write(owner, entries), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryIncidents()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, repository.log.extend, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_empty_log_has_no_entry(case: Case) -> None:
	repository, _write_log, _lose = case
	assert (repository.latest_entries(500), repository.latest_incidents(500)) == ([], [])


def test_entries_come_from_the_latest_with_what_they_cite(case: Case) -> None:
	repository, write_log, _lose = case
	write_log(ENTRIES)
	assert repository.latest_entries(500) == ENTRIES[::-1]


def test_information_is_no_incident(case: Case) -> None:
	repository, write_log, _lose = case
	write_log(ENTRIES)
	assert repository.latest_incidents(500) == ENTRIES[:0:-1]


def test_only_the_latest_entries_are_read(case: Case) -> None:
	repository, write_log, _lose = case
	write_log(ENTRIES)
	assert repository.latest_entries(1) == ENTRIES[:2:-1]
	assert repository.latest_incidents(2) == ENTRIES[:1:-1]


@pytest.mark.parametrize(
	("filters", "expected"),
	[
		([Filter("level", "warning")], [4, 2]),
		([Filter("level", "warning", keeps=False)], [3, 1]),
		([Filter("kind", "dead air", keeps=False), Filter("level", "warning")], [2]),
		([Filter("message", "taille changée")], [2]),
		([Filter("event", "Continue")], [3, 2]),
		([Filter("event", "Continue"), Filter("bank", "Publicité", keeps=False)], [3]),
		([Filter("bank", "Publicité", keeps=False)], [4, 3, 1]),
	],
)
def test_filters_choose_among_all_the_log(case: Case, filters: list[Filter], expected: list[int]) -> None:
	"""https://github.com/dascritch/machincast/issues/827 : une entrée sans banque n'est pas de la banque cachée."""
	repository, write_log, _lose = case
	write_log(ENTRIES)
	assert [entry.identifier for entry in repository.latest_entries(500, filters)] == expected


def test_the_limit_counts_the_filtered_entries(case: Case) -> None:
	repository, write_log, _lose = case
	write_log(ENTRIES)
	assert repository.latest_entries(1, [Filter("kind", "changed file")]) == [ENTRIES[1]]
	assert repository.latest_incidents(1, [Filter("level", "warning", keeps=False)]) == [ENTRIES[2]]


@pytest.mark.parametrize("reading", ["latest_entries", "latest_incidents"])
def test_a_lost_database_is_unreachable(case: Case, reading: str) -> None:
	repository, _write_log, lose = case
	lose()
	with pytest.raises(Unreachable):
		getattr(repository, reading)(500)

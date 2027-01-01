"""Suite de contrat du port de l'onglet Airplay (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresPlays, sous le rôle de l'interface. Les genres,
que ce port lit aussi, ont la leur (test_kinds_repository.py).
"""

import uuid
from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta

import pytest
from psycopg.types.json import Jsonb

from machincast.configuration import Metadata
from machincast.interface.plays_postgres import PostgresPlays
from machincast.interface.plays_repository import DisplayedPlay, PlaysRepository
from machincast.player.outputs import Line
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connection, as_interface, contract_database
from tests.doubles.plays import InMemoryPlays

START = datetime(2026, 10, 16, 18, 0, tzinfo=UTC)
MINUTE = timedelta(minutes=1)
SHOWN = (None, None, None, None)
UNNAMED = (None, None, None, None)
METADATA = Metadata(hide=False, public_text="Radio Tisane")

NEWS = (
	DisplayedPlay(
		START, START + MINUTE, MINUTE, None, "Le journal", "Journal", None, None, True,
		1, 11, None, None, "/srv/journal.flac", "Le journal",
	),
	Line(START, START + MINUTE, MINUTE, True, None, "Le journal", "/srv/journal.flac", "Journal", UNNAMED, None, None, SHOWN),
)  # fmt: skip
"""Un passage tel que l'onglet le montre, et tel qu'un export l'écrit."""
SPOT = (
	DisplayedPlay(
		START + 2 * MINUTE, START + 3 * MINUTE, MINUTE, "Agence", "Spot", "Journal", "Pub", "Spots", False,
		2, 11, 21, 31, "/srv/spot.flac", "Publicité", hidden=True,
	),
	Line(
		START + 2 * MINUTE, START + 3 * MINUTE, MINUTE, False, "Agence", "Spot", "/srv/spot.flac", "Journal",
		(None, None, "Publicité", None), "Pub", "Spots", (None, None, True, None),
	),
)  # fmt: skip
"""Une banque qui masque ses sonores au public, sous son nom public."""
ONGOING = (
	DisplayedPlay(
		START + 4 * MINUTE, None, None, "Les Gaufres", "Café", None, None, None, None,
		3, None, None, None, "/srv/cafe.flac", "Radio Tisane", hidden=True,
	),
	Line(
		START + 4 * MINUTE, None, None, None, "Les Gaufres", "Café", "/srv/cafe.flac", None,
		UNNAMED, None, None, (None, None, None, True),
	),
)  # fmt: skip
"""Le passage en cours, d'un sonore masqué, sans aucun nom public."""
PLAYS = [NEWS, SPOT, ONGOING]
SONG = (
	DisplayedPlay(
		START + 6 * MINUTE, START + 7 * MINUTE, MINUTE, "Les Gaufres", "Thé", "Nuit", "Slows", "Chansons", True,
		4, 12, 22, 32, "/srv/the.flac", "♪ Thé, de Les Gaufres",
	),
	Line(
		START + 6 * MINUTE, START + 7 * MINUTE, MINUTE, True, "Les Gaufres", "Thé", "/srv/the.flac", "Nuit",
		("La nuit", "Slow {annee}", "♪ {titre}, de {artiste}", None), "Slows", "Chansons", SHOWN,
	),
)  # fmt: skip
"""Un sonore affiché, que met en forme le nom public de sa banque (https://github.com/dascritch/machincast/issues/170)."""
THEME = (
	DisplayedPlay(
		START + 8 * MINUTE, START + 9 * MINUTE, MINUTE, "Les Gaufres", "Soupe", None, None, "Fonds", True,
		5, None, None, 33, "/srv/soupe.flac", "Soupe (Les Gaufres)",
	),
	Line(
		START + 8 * MINUTE, START + 9 * MINUTE, MINUTE, True, "Les Gaufres", "Soupe", "/srv/soupe.flac", None,
		(None, None, "Musique", "{titre} ({artiste})"), None, "Fonds", SHOWN,
	),
)  # fmt: skip
"""Un sonore que met en forme le format général, sa banque n'ayant qu'un texte fixe."""

type Play = tuple[DisplayedPlay, Line]
type Case = tuple[PlaysRepository, Callable[[Play], None], Callable[[], None]]
"""L'adaptateur, de quoi noter un passage, et de quoi perdre la base."""


def _record(owner: Connection, play: Play) -> None:
	shown, line = play
	_event_hides, _sequence_hides, bank_hides, sound_hides = line.hidings
	event_name, sequence_name, bank_name, sounds_format = line.public_names
	if sounds_format is not None:
		owner.execute(
			"INSERT INTO parameters (scope, name, public) VALUES ('public_title', 'sounds', %s)",
			(Jsonb({"format": sounds_format}),),
		)
	owner.execute(
		"INSERT INTO sounds (id, type, location, hide_metadata) OVERRIDING SYSTEM VALUE VALUES (%s, 'file', %s, %s)",
		(shown.id_sound, shown.location, sound_hides),
	)
	if shown.id_event is not None:
		owner.execute(
			"INSERT INTO events (id, internal_name, priority, public_name) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, %s, 'background_programming', %s) ON CONFLICT DO NOTHING",
			(shown.id_event, shown.event, event_name),
		)
	if shown.sequence_id is not None:
		owner.execute(
			"INSERT INTO sequences (id, internal_name, public_name) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
			(shown.sequence_id, shown.sequence, sequence_name),
		)
	if shown.id_bank is not None:
		owner.execute(
			"INSERT INTO banks (id, internal_name, mode, public_name, hide_metadata) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, %s, 'random', %s, %s)",
			(shown.id_bank, shown.bank, bank_name, bank_hides),
		)
	owner.execute(
		"INSERT INTO airplay (play_id, started_at, ended_at, played_duration, without_incident, sound_id, event_id,"
		" sequence_id, bank_id, location, artist, title) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
		(
			uuid.uuid4(),
			shown.start,
			shown.end,
			shown.duration,
			shown.without_incident,
			shown.id_sound,
			shown.id_event,
			shown.sequence_id,
			shown.id_bank,
			shown.location,
			shown.artist,
			shown.title,
		),
	)


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		owner.autocommit = True
		yield PostgresPlays(reader, METADATA), lambda play: _record(owner, play), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryPlays()

	def record(play: Play) -> None:
		shown, line = play
		repository.displayed.append(shown)
		repository.exported.append(line)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, record, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


@pytest.mark.parametrize("play", [SONG, THEME], ids=["celui de la banque", "le format général"])
def test_a_format_lays_out_a_play(case: Case, play: Play) -> None:
	repository, record_play, _lose = case
	record_play(play)
	assert repository.displayed_plays(START, None) == [play[0]]
	assert repository.exported_plays(START, None) == [play[1]]


def test_nothing_was_played(case: Case) -> None:
	repository, _record_play, _lose = case
	assert repository.displayed_plays(START, None) == []
	assert repository.exported_plays(START, None) == []


@pytest.mark.parametrize(
	("since", "until", "expected"),
	[
		(START, None, [ONGOING, SPOT, NEWS]),
		(START + MINUTE, None, [ONGOING, SPOT]),
		(START, START + 2 * MINUTE, [SPOT, NEWS]),
	],
	ids=["depuis le premier, compris", "depuis un instant", "jusqu'à un instant, compris"],
)
def test_plays_come_from_the_latest_between_two_moments(
	case: Case, since: datetime, until: datetime | None, expected: list[Play]
) -> None:
	repository, record, _lose = case
	for play in PLAYS:
		record(play)
	assert repository.displayed_plays(since, until) == [shown for shown, _line in expected]
	assert repository.exported_plays(since, until) == [line for _shown, line in expected]


@pytest.mark.parametrize("reading", ["displayed_plays", "exported_plays"])
def test_a_lost_database_is_unreachable(case: Case, reading: str) -> None:
	repository, _record_play, lose = case
	lose()
	with pytest.raises(Unreachable):
		getattr(repository, reading)(START, None)

"""Suite de contrat du port de la fiche d'un sonore (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from psycopg.types.json import Jsonb

from machincast.interface.insertions_repository import Named
from machincast.interface.sounds_postgres import PostgresSounds
from machincast.interface.sounds_repository import EditedSound, FeedChoice, SoundsRepository, StoredSound
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.sounds import InMemorySounds

FILE, STREAM, DISABLED, ABSENT = 900_001, 900_002, 900_003, 900_009
DIRECT, RELAY = (
	FeedChoice(900_011, "Direct", "https://direct.exemple"),
	FeedChoice(900_012, "Relais", "https://relais.exemple"),
)
OUTAGE, SPARE = Named(900_021, "Panne"), Named(900_022, "Rechange")
NOW = datetime(2026, 12, 29, 12).astimezone()
LATER = NOW + timedelta(days=1)
STORED = StoredSound(
	"file",
	location="/srv/neige.flac",
	artist="Les Gaufres",
	title="Neige",
	music_metadata={"album": "Hiver", "year": 2024},
	crossfade_start=timedelta(0),
	max_plays=3,
	hide_metadata=False,
	duration=timedelta(minutes=3),
	broadcast_end=NOW + timedelta(days=30),
	edited_fields=["title"],
	mime_type="audio/flac",
	checked_at=NOW - timedelta(days=1),
	silence_detection=True,
	detected_start=timedelta(seconds=1.5),
	detected_end=timedelta(seconds=2),
	audited=True,
	properties={"peak_limit": -3.5, "greffon": {"ton": 3}, "before_enabling": {"state": "disabled"}},
)
FOLLOWING = StoredSound("stream", feed_id=DIRECT.identifier, feed_url=DIRECT.url, fallback_event_id=OUTAGE.identifier)
OFF = StoredSound("file", location="/srv/pluie.flac", state="disabled")

type Case = tuple[SoundsRepository, Callable[[], None]]
"""L'adaptateur, aux sonores STORED, FOLLOWING et OFF, à deux feeds et à deux secours ; et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		for feed in (RELAY, DIRECT):
			owner.execute(
				"INSERT INTO feeds (id, name, url) OVERRIDING SYSTEM VALUE VALUES (%s, %s, %s)",
				(feed.identifier, feed.name, feed.url),
			)
		for event in (SPARE, OUTAGE):
			owner.execute(
				"INSERT INTO events (id, internal_name, priority) OVERRIDING SYSTEM VALUE VALUES (%s, %s, 'fallback')",
				(event.identifier, event.name),
			)
		owner.execute(
			"INSERT INTO events (internal_name, priority, deleted_at) VALUES ('Ancien', 'fallback', now()),"
			" ('Fil', 'background_programming', NULL)"
		)
		for identifier, sound in ((FILE, STORED), (STREAM, FOLLOWING), (DISABLED, OFF)):
			owner.execute(
				"INSERT INTO sounds (id, type, location, feed_id, fallback_event_id, artist, title, music_metadata,"
				" crossfade_start, max_plays, state, hide_metadata, duration, broadcast_end, edited_fields, mime_type,"
				" checked_at, silence_detection, detected_start, detected_end, audited_at, audit_threshold, properties)"
				" OVERRIDING SYSTEM VALUE"
				" VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,"
				" CASE WHEN %s THEN now() END, CASE WHEN %s THEN -60 END, %s)",
				(
					*(identifier, sound.type, sound.location, sound.feed_id, sound.fallback_event_id, sound.artist),
					*(sound.title, Jsonb(sound.music_metadata), sound.crossfade_start, sound.max_plays, sound.state),
					*(sound.hide_metadata, sound.duration, sound.broadcast_end, sound.edited_fields, sound.mime_type),
					*(sound.checked_at, sound.silence_detection, sound.detected_start, sound.detected_end),
					*(sound.audited, sound.audited, Jsonb(sound.properties)),
				),
			)
		owner.commit()
		yield PostgresSounds(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySounds()
	repository.sounds = {FILE: STORED, STREAM: FOLLOWING, DISABLED: OFF}
	repository.choices = [RELAY, DIRECT]
	repository.events = [SPARE, OUTAGE]

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def _read(sounds: SoundsRepository, identifier: int) -> StoredSound:
	found = sounds.sound(identifier)
	assert found is not None
	return found


def test_a_sound_says_its_fields(case: Case) -> None:
	sounds, _lose = case
	assert (sounds.sound(FILE), sounds.sound(STREAM), sounds.sound(ABSENT)) == (STORED, FOLLOWING, None)


def test_feeds_and_fallbacks_are_offered_by_name(case: Case) -> None:
	sounds, _lose = case
	assert (sounds.feeds(), sounds.fallbacks()) == ([DIRECT, RELAY], [OUTAGE, SPARE])


def test_a_new_stream_has_an_address_or_follows_a_feed(case: Case) -> None:
	sounds, _lose = case
	own = sounds.insert_stream("https://flux.exemple", None)
	following = sounds.insert_stream(None, RELAY.identifier)
	assert _read(sounds, own) == StoredSound("stream", stream_url="https://flux.exemple")
	assert _read(sounds, following) == StoredSound("stream", feed_id=RELAY.identifier, feed_url=RELAY.url)


def test_only_the_changed_fields_are_written_and_kept_from_the_indexer(case: Case) -> None:
	sounds, _lose = case
	fields = {"title": "Neige d'été", "max_plays": None, "music_metadata.album": None, "music_metadata.genre": "folk"}
	assert sounds.update(FILE, EditedSound(fields, {}), NOW)
	assert _read(sounds, FILE) == replace(
		STORED,
		title="Neige d'été",
		max_plays=None,
		music_metadata={"year": 2024, "genre": "folk"},
		edited_fields=["title", "max_plays", "music_metadata.album", "music_metadata.genre"],
	)


def test_a_stream_changes_its_feed_for_an_address(case: Case) -> None:
	sounds, _lose = case
	fields = {"stream_url": "https://flux.exemple", "feed_id": None, "fallback_event_id": SPARE.identifier}
	assert sounds.update(STREAM, EditedSound(fields, {}), NOW)
	assert _read(sounds, STREAM) == StoredSound(
		"stream",
		stream_url="https://flux.exemple",
		fallback_event_id=SPARE.identifier,
		edited_fields=["stream_url", "feed_id", "fallback_event_id"],
	)


def test_its_own_settings_leave_the_other_properties(case: Case) -> None:
	sounds, _lose = case
	assert sounds.update(FILE, EditedSound({}, {"peak_limit": None, "fade_in_position": "before"}), NOW)
	assert _read(sounds, FILE).properties == {
		"greffon": {"ton": 3},
		"before_enabling": {"state": "disabled"},
		"fade_in_position": "before",
	}


@pytest.mark.parametrize(
	("identifier", "fields", "state"),
	[
		(FILE, {"broadcast_start": LATER}, "scheduled"),
		(FILE, {"broadcast_start": NOW}, "active"),
		(DISABLED, {"broadcast_start": LATER}, "disabled"),
		(DISABLED, {"broadcast_start": LATER, "state": "active"}, "scheduled"),
		(DISABLED, {"state": "active"}, "active"),
	],
)
def test_an_active_sound_waits_for_its_start(
	case: Case, identifier: int, fields: dict[str, object], state: str
) -> None:
	sounds, _lose = case
	assert sounds.update(identifier, EditedSound(fields, {}), NOW)
	found = _read(sounds, identifier)
	assert found.state == state
	assert "state" not in found.edited_fields
	# Ce que le sonore était avant « Activer maintenant » ne vaut plus.
	assert "before_enabling" not in found.properties


def test_a_sound_waiting_no_more_is_active(case: Case) -> None:
	sounds, _lose = case
	sounds.update(FILE, EditedSound({"broadcast_start": LATER}, {}), NOW)
	sounds.update(FILE, EditedSound({"broadcast_start": None}, {}), NOW)
	assert _read(sounds, FILE).state == "active"


def test_an_absent_sound_is_not_written(case: Case) -> None:
	sounds, _lose = case
	assert not sounds.update(ABSENT, EditedSound({"title": "Neige"}, {"peak_limit": -1.0}), NOW)
	assert sounds.sound(ABSENT) is None


def test_the_indexer_gets_forgotten_fields_back(case: Case) -> None:
	sounds, _lose = case
	sounds.update(FILE, EditedSound({"artist": "Les Crêpes", "max_plays": 5}, {}), NOW)
	sounds.forget_edited(FILE, ["title", "artist", "duration"])
	assert _read(sounds, FILE).edited_fields == ["max_plays"]


def test_a_lost_database_is_unreachable(case: Case) -> None:
	sounds, lose = case
	lose()
	for operation in (
		lambda: sounds.sound(FILE),
		lambda: sounds.feeds(),
		lambda: sounds.fallbacks(),
		lambda: sounds.insert_stream("https://flux.exemple", None),
		lambda: sounds.update(FILE, EditedSound({}, {}), NOW),
		lambda: sounds.forget_edited(FILE, ["title"]),
	):
		with pytest.raises(Unreachable):
			operation()

"""Suite de contrat du port des réglages fins de lecture (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace
from datetime import timedelta

import pytest

from machincast.interface.fine_settings_postgres import PostgresFineSettings
from machincast.interface.fine_settings_repository import FineSettingsRepository, StoredSettings
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.fine_settings import InMemoryFineSettings

SECOND = timedelta(seconds=1)
FILE, BANKED, STREAM = 1, 2, 3
SETTINGS = StoredSettings(
	duration=60 * SECOND,
	detected_start=SECOND,
	detected_end=2 * SECOND,
	silence_detection=False,
	crossfade_start=3 * SECOND,
	crossfade_end=None,
	audited=True,
	properties={"fade_in_point": 1.5, "autre": "gardé"},
	edited_fields=["title", "detected_start"],
	banked=False,
)

type Case = tuple[FineSettingsRepository, Callable[[], None]]
"""L'adaptateur, au fichier FILE réglé comme SETTINGS, au fichier BANKED d'une banque qui retire les silences et au stream
STREAM, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		for sound in (FILE, BANKED):
			owner.execute(
				"INSERT INTO sounds (id, type, location, duration, detected_start, detected_end, crossfade_start,"
				" audited_at, audit_threshold, properties, edited_fields) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, 'file', %s, '60 s', '1 s', '2 s', '3 s', now(), -40,"
				' \'{"fade_in_point": 1.5, "autre": "gardé"}\', \'{title,detected_start}\')',
				(sound, f"/srv/{sound}.flac"),
			)
		owner.execute(
			"INSERT INTO sounds (id, type, stream_url) OVERRIDING SYSTEM VALUE VALUES (%s, 'stream', 'https://radio.example')",
			(STREAM,),
		)
		owner.execute(
			"WITH bank AS (INSERT INTO banks (internal_name, mode, silence_detection)"
			" VALUES ('Titres', 'random', true) RETURNING id)"
			" INSERT INTO bank_sounds (bank_id, sound_id, position) SELECT id, %s, 1 FROM bank",
			(BANKED,),
		)
		owner.commit()
		yield PostgresFineSettings(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryFineSettings()
	repository.sounds = {FILE: SETTINGS, BANKED: replace(SETTINGS, banked=True)}

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_the_settings_of_a_file(case: Case) -> None:
	settings, _lose = case
	assert settings.stored(FILE) == SETTINGS
	assert settings.stored(BANKED) == replace(SETTINGS, banked=True)


def test_a_stream_has_no_fine_settings(case: Case) -> None:
	settings, _lose = case
	assert settings.stored(STREAM) is None


def test_saved_columns_are_no_longer_the_indexer_s_and_other_properties_are_kept(case: Case) -> None:
	settings, _lose = case
	columns = {"detected_start": 4 * SECOND, "crossfade_end": SECOND, "silence_detection": True}
	settings.save(FILE, columns, {"fade_in_point": None, "fade_out_point": 2.0})
	assert settings.stored(FILE) == replace(
		SETTINGS,
		detected_start=4 * SECOND,
		crossfade_end=SECOND,
		silence_detection=True,
		properties={"autre": "gardé", "fade_out_point": 2.0},
		edited_fields=["title", "detected_start", "crossfade_end"],
	)


def test_measured_again_the_silences_are_the_indexer_s(case: Case) -> None:
	settings, _lose = case
	settings.measure_silences_again(FILE)
	assert settings.stored(FILE) == replace(SETTINGS, edited_fields=["title"])


def test_the_files_without_their_own_crossfade_are_counted_side_by_side(case: Case) -> None:
	"""FILE et BANKED règlent leur début, pas leur fin ; un stream ne compte pas."""
	settings, _lose = case
	assert (settings.without_crossfade("start"), settings.without_crossfade("end")) == (0, 2)
	settings.save(FILE, {"crossfade_end": timedelta(0), "crossfade_start": None}, {})
	assert (settings.without_crossfade("start"), settings.without_crossfade("end")) == (1, 1)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	settings, lose = case
	lose()
	with pytest.raises(Unreachable):
		settings.stored(FILE)
	with pytest.raises(Unreachable):
		settings.save(FILE, {"silence_detection": True}, {})
	with pytest.raises(Unreachable):
		settings.measure_silences_again(FILE)
	with pytest.raises(Unreachable):
		settings.without_crossfade("start")

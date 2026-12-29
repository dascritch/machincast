"""Suite de contrat du port de la fenêtre de pré-écoute (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

import json
from collections.abc import Callable, Iterator
from datetime import timedelta

import pytest

from machincast.interface.preview_postgres import PostgresPreview
from machincast.interface.preview_repository import PreviewRepository, StoredSource
from machincast.plugins.repository import Unreachable
from machincast.shared.feed_access import BASIC, Authentication, with_authentication
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.preview import InMemoryPreview

KEY, WRONG_KEY = "une clé de test", "une autre clé"
FEED = 7
FILE, STREAM, MISSING = 1, 2, 3
FALLBACK_URL = "https://secours.example/flux"
ACCESS = Authentication(BASIC, "studio", "", "tisane")
SECOND = timedelta(seconds=1)
STORED = {
	FILE: StoredSource(
		False, "/srv/neige.flac", None, "Les Gaufres", "Neige", 60 * SECOND, SECOND, 2 * SECOND, True, 3 * SECOND, None, True
	),
	STREAM: StoredSource(
		True, None, "https://radio.example/flux", None, "Direct", None, None, None, False, None, None, False,
		9 * SECOND, ACCESS, (FALLBACK_URL,),
	),
}  # fmt: skip
"""Un fichier audité, et le stream d'un feed authentifié."""

type Case = tuple[PreviewRepository, Callable[[], None]]
"""L'adaptateur, aux sonores STORED, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as reader:
		properties = with_authentication(owner, {"fallback_urls": [FALLBACK_URL]}, ACCESS, KEY)
		owner.execute(
			"INSERT INTO feeds (id, name, url, buffer_duration, properties) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'Direct', 'https://radio.example/flux', '9 s', %s::jsonb)",
			(FEED, json.dumps(properties)),
		)
		owner.execute(
			"INSERT INTO sounds (id, type, location, artist, title, duration, detected_start, detected_end,"
			" silence_detection, crossfade_start, audited_at, audit_threshold) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'file', '/srv/neige.flac', 'Les Gaufres', 'Neige', '60 s', '1 s', '2 s', true, '3 s', now(), -40)",
			(FILE,),
		)
		owner.execute(
			"INSERT INTO sounds (id, type, feed_id, title) OVERRIDING SYSTEM VALUE VALUES (%s, 'stream', %s, 'Direct')",
			(STREAM, FEED),
		)
		owner.commit()
		yield PostgresPreview(reader, KEY), reader.close


@pytest.fixture
def memory() -> Case:
	repository = InMemoryPreview()
	repository.sounds = dict(STORED)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


@pytest.mark.parametrize("sound", [FILE, STREAM], ids=["un fichier", "le stream d'un feed"])
def test_a_sound_is_what_the_database_says(case: Case, sound: int) -> None:
	preview, _lose = case
	assert preview.stored(sound) == STORED[sound]


def test_a_sound_no_longer_in_the_database_is_none(case: Case) -> None:
	preview, _lose = case
	assert preview.stored(MISSING) is None


def test_a_lost_database_is_unreachable(case: Case) -> None:
	preview, lose = case
	lose()
	with pytest.raises(Unreachable):
		preview.stored(FILE)


def test_a_wrong_key_leaves_the_secret_empty(postgresql: Case) -> None:
	"""De PostgreSQL seul : la doublure n'a ni clé ni secret chiffré."""
	preview, _lose = postgresql
	assert isinstance(preview, PostgresPreview)
	found = PostgresPreview(preview.connection, WRONG_KEY).stored(STREAM)
	assert (found is not None) and (found.authentication == Authentication(BASIC, "studio", "", ""))

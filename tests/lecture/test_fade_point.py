"""Scénarios du point de fade propre à un sonore (https://github.com/dascritch/machincast/issues/823), par les
paramètres de lecture que la diffusion lit en base de test (machincast.player.broadcast_types.read_parameters), avec le
rôle de Machin player."""

import json
from dataclasses import dataclass
from datetime import timedelta
from types import SimpleNamespace
from typing import cast
from uuid import uuid4

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.configuration import Crossfades
from machincast.database import Role, open_connection
from machincast.player.broadcast_types import Parameters, read_parameters
from machincast.player.rundown import Choice
from tests.database_fixtures import sample_database_parameters

scenarios("fade_point.feature")

Connection = psycopg.Connection[tuple[object, ...]]


@dataclass
class Trial:
	sound: int = 0
	entry: str = "ends"
	output: str = "starts"
	parameters: Parameters | None = None


@pytest.fixture
def trial() -> Trial:
	return Trial()


@given(
	parsers.re(
		r"un sonore de (?P<duration>\d+) secondes, aux silences détectés de (?P<start>\d+) secondes au début et"
		r" (?P<end>\d+) à la fin, joué sans eux, avec des crossfades de (?P<crossfade>\d+) secondes"
	)
)
def sound(trial: Trial, empty_database: Connection, duration: str, start: str, end: str, crossfade: str) -> None:
	line = empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, crossfade_start, crossfade_end,"
		" silence_detection, detected_start, detected_end)"
		" VALUES ('file', %s, 'Morceau', 'active', %s, %s, %s, true, %s, %s) RETURNING id",
		(
			f"/srv/musique/{uuid4().hex}.flac",
			timedelta(seconds=int(duration)),
			timedelta(seconds=int(crossfade)),
			timedelta(seconds=int(crossfade)),
			timedelta(seconds=int(start)),
			timedelta(seconds=int(end)),
		),
	).fetchone()
	assert line is not None
	trial.sound = int(str(line[0]))


@given("aucun point propre")
def without_own_point() -> None:
	"""Rien à faire : la fiche du sonore ne règle pas de point."""


@given(
	parsers.re(
		r"un sonore de (?P<duration>\d+) secondes, sans silence détecté, joué en entier,"
		r" avec des crossfades de (?P<crossfade>\d+) secondes"
	)
)
def whole_sound(trial: Trial, empty_database: Connection, duration: str, crossfade: str) -> None:
	line = empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, crossfade_start, crossfade_end)"
		" VALUES ('file', %s, 'Morceau', 'active', %s, %s, %s) RETURNING id",
		(
			f"/srv/musique/{uuid4().hex}.flac",
			timedelta(seconds=int(duration)),
			timedelta(seconds=int(crossfade)),
			timedelta(seconds=int(crossfade)),
		),
	).fetchone()
	assert line is not None
	trial.sound = int(str(line[0]))


@given(parsers.re(r"un point de fade-(?P<side>in|out) à (?P<seconds>\d+) s"))
def own_point(trial: Trial, empty_database: Connection, side: str, seconds: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s",
		(json.dumps({f"fade_{side}_point": int(seconds)}), trial.sound),
	)


@given(parsers.re(r"un fade-(?P<side>in|out) propre « (?P<position>\w+) »"))
def own_position(trial: Trial, empty_database: Connection, side: str, position: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s",
		(json.dumps({f"fade_{side}_position": position}), trial.sound),
	)


@when("la diffusion lit ses paramètres de lecture")
def read(trial: Trial) -> None:
	# read_parameters ne lit du choix que le sonore et sa banque.
	choice = cast(Choice, SimpleNamespace(sound=trial.sound, bank=None))
	defects = Crossfades(entry=trial.entry, output=trial.output)  # type: ignore[arg-type]
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		trial.parameters = read_parameters(connection, choice, defects)


@then(parsers.parse("la lecture commence à {seconds:d} secondes du fichier"))
def starts_at(trial: Trial, seconds: int) -> None:
	assert trial.parameters is not None
	assert trial.parameters.offset == timedelta(seconds=seconds)


@then(parsers.parse("la lecture dure {seconds:d} secondes"))
def lasts(trial: Trial, seconds: int) -> None:
	assert trial.parameters is not None
	assert trial.parameters.duration == timedelta(seconds=seconds)

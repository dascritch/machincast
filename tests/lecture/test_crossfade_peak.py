"""Scénarios du crossfade qui ne recouvre pas un pic de dynamique (https://github.com/dascritch/machincast/issues/823),
par les paramètres de lecture que la diffusion lit en base de test (machincast.player.broadcast_types.read_parameters),
avec le rôle de Machin player."""

import json
from dataclasses import dataclass, field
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

scenarios("crossfade_peak.feature")

Connection = psycopg.Connection[tuple[object, ...]]

ZONE = 10
"""Les secondes cherchées après le silence du début, et avant celui de la fin."""
LOW = -30.0
"""Une crête sous tous les seuils des scénarios."""
HIGH = -3.0
"""Une crête au-delà du seuil par défaut, de -10 dB."""


@dataclass
class Trial:
	sound: int = 0
	bank: int | None = None
	defects: Crossfades = field(default_factory=lambda: Crossfades(entry="starts", output="ends"))
	parameters: Parameters | None = None


@pytest.fixture
def trial() -> Trial:
	return Trial()


def _number(text: str) -> float:
	return float(text.replace(",", "."))


@given(
	parsers.re(
		r"un sonore de (?P<duration>\d+) secondes, avec des crossfades de (?P<start>[\d,]+) secondes? au début et"
		r" (?P<end>[\d,]+) à la fin"
	)
)
def sound(trial: Trial, empty_database: Connection, duration: str, start: str, end: str) -> None:
	line = empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, crossfade_start, crossfade_end)"
		" VALUES ('file', %s, 'Morceau', 'active', %s, %s, %s) RETURNING id",
		(
			f"/srv/musique/{uuid4().hex}.flac",
			timedelta(seconds=int(duration)),
			timedelta(seconds=_number(start)),
			timedelta(seconds=_number(end)),
		),
	).fetchone()
	assert line is not None
	trial.sound = int(str(line[0]))


@given("les fondus placés à l'intérieur des silences détectés")
def inside() -> None:
	"""Rien à faire : les positions de configuration du scénario sont celles du Trial (le fade-in commence au début détecté,
	le fade-out finit à la fin détectée)."""


@given(
	parsers.re(
		r"ses silences détectés de (?P<start>\d+) secondes au début et (?P<end>\d+) à la fin, joués sans eux"
		r"(?P<by_hand_start>, le début étant réglé à la main)?(?P<by_hand_end>, la fin étant réglée à la main)?"
	)
)
def silences(
	trial: Trial, empty_database: Connection, start: str, end: str, by_hand_start: str | None, by_hand_end: str | None
) -> None:
	edited = []
	if by_hand_start:
		edited.append("detected_start")
	if by_hand_end:
		edited.append("detected_end")
	empty_database.execute(
		"UPDATE sounds SET silence_detection = true, detected_start = %s, detected_end = %s, edited_fields = %s"
		" WHERE id = %s",
		(timedelta(seconds=int(start)), timedelta(seconds=int(end)), edited, trial.sound),
	)


def _silence(connection: Connection, trial: Trial, column: str) -> int:
	line = connection.execute(f"SELECT {column} FROM sounds WHERE id = %s", (trial.sound,)).fetchone()
	assert line is not None
	if line[0] is None:
		return 0
	return int(cast(timedelta, line[0]).total_seconds())


def _window(index: int, level: float) -> list[float]:
	"""Les crêtes des dix secondes cherchées, basses, sauf celle-ci si elle est dans la fenêtre."""
	peaks = [LOW] * ZONE
	if 0 <= index < ZONE:
		peaks[index] = level
	return peaks


def _measure(connection: Connection, trial: Trial, measure: dict[str, object]) -> None:
	connection.execute(
		"UPDATE sounds SET properties = jsonb_set(properties, '{loudness}', coalesce(properties -> 'loudness', '{}')"
		" || %s::jsonb) WHERE id = %s",
		(json.dumps(measure), trial.sound),
	)


@given(parsers.re(r"son premier pic à (?P<second>\d+) secondes?(?:, à (?P<level>-?\d+) dB)?"))
def first_peak(trial: Trial, empty_database: Connection, second: str, level: str | None) -> None:
	start = _silence(empty_database, trial, "detected_start")
	found = HIGH
	if level is not None:
		found = float(level)
	_measure(empty_database, trial, {"start_from": start, "start_peaks": _window(int(second) - start, found)})


@given(parsers.re(r"son dernier pic à (?P<second>\d+) secondes? de la fin"))
def last_peak(trial: Trial, empty_database: Connection, second: str) -> None:
	end = _silence(empty_database, trial, "detected_end")
	_measure(empty_database, trial, {"end_from": end, "end_peaks": _window(int(second) - end, HIGH)})


RULES = {"défaut": None, "force": "force", "interdit": "forbid"}
"""Les règles d'une banque pour un fade, telles que le scénario les dit, et telles qu'elles s'écrivent en base ; sans
règle, le sonore et la configuration décident."""


@given(
	parsers.re(
		r"une banque dont le fade-in est « (?P<entry>défaut|force|interdit) » et le fade-out"
		r" « (?P<output>défaut|force|interdit) »"
	)
)
def bank(trial: Trial, empty_database: Connection, entry: str, output: str) -> None:
	rules = {"fade_in_rule": RULES[entry], "fade_out_rule": RULES[output]}
	line = empty_database.execute(
		"INSERT INTO banks (internal_name, mode, properties) VALUES ('Banque', 'random', %s::jsonb) RETURNING id",
		(json.dumps({key: rule for key, rule in rules.items() if rule is not None}),),
	).fetchone()
	assert line is not None
	trial.bank = int(str(line[0]))
	empty_database.execute(
		"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)", (trial.bank, trial.sound)
	)


@given("aucun seuil propre")
def without_own_limit() -> None:
	"""Rien à faire : la fiche du sonore ne règle pas de seuil."""


@given(parsers.re(r"un seuil propre de (?P<limit>-?\d+) dB"))
def own_limit(trial: Trial, empty_database: Connection, limit: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s",
		(json.dumps({"crossfade_peak_limit": float(limit)}), trial.sound),
	)


@given("aucun gain appliqué")
def without_gain() -> None:
	"""Rien à faire : le plugin de normalisation n'a rien rangé dans les propriétés du sonore."""


@given(parsers.re(r"un gain appliqué de (?P<gain>-?[\d,]+) dB"))
def applied_gain(trial: Trial, empty_database: Connection, gain: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s",
		(json.dumps({"applied_gain": float(gain.replace(",", "."))}), trial.sound),
	)


@given("le seuil par défaut")
def default_limit() -> None:
	"""Rien à faire : la configuration garde son seuil par défaut."""


@given(parsers.re(r"un seuil de configuration de (?P<limit>-?\d+) dB"))
def configured_limit(trial: Trial, limit: str) -> None:
	trial.defects = Crossfades(entry="starts", output="ends", peak_limit=float(limit))


@when("la diffusion lit ses paramètres de lecture")
def read(trial: Trial) -> None:
	# read_parameters ne lit du choix que le sonore et sa banque.
	choice = cast(Choice, SimpleNamespace(sound=trial.sound, bank=trial.bank))
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		trial.parameters = read_parameters(connection, choice, trial.defects)


def _parameters(trial: Trial) -> Parameters:
	assert trial.parameters is not None
	return trial.parameters


@then(parsers.parse("la lecture commence à {seconds:d} secondes du fichier"))
def starts_at(trial: Trial, seconds: int) -> None:
	assert ((_parameters(trial).offset) or (timedelta(0))) == timedelta(seconds=seconds)


@then(parsers.parse("la lecture finit à {seconds:d} secondes du fichier"))
def ends_at(trial: Trial, seconds: int) -> None:
	parameters = _parameters(trial)
	assert parameters.duration is not None
	assert ((parameters.offset) or (timedelta(0))) + parameters.duration == timedelta(seconds=seconds)


@then(
	parsers.re(r"la lecture a un fade-in de (?P<seconds>\d+) secondes?(?:,? qui part de (?P<volume>\d+) ?% du volume)?")
)
def entry_fade(trial: Trial, seconds: str, volume: str | None) -> None:
	parameters = _parameters(trial)
	assert parameters.start_crossfade == timedelta(seconds=int(seconds))
	if volume is not None:
		assert parameters.departure_volume == pytest.approx(int(volume) / 100)


@then(
	parsers.re(
		r"la lecture a un fade-out de (?P<seconds>\d+) secondes?(?:,? qui finit à (?P<volume>\d+) ?% du volume)?"
	)
)
def output_fade(trial: Trial, seconds: str, volume: str | None) -> None:
	parameters = _parameters(trial)
	assert parameters.end_crossfade == timedelta(seconds=int(seconds))
	if volume is not None:
		assert parameters.arrival_volume == pytest.approx(int(volume) / 100)

"""Scénarios du seuil de crête des crossfades (https://github.com/dascritch/machincast/issues/823), par les paramètres de
lecture que la diffusion lit en base de test (machincast.player.broadcast_types.read_parameters), avec le rôle de
Machin player."""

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


@dataclass
class Trial:
	sound: int = 0
	bank: int | None = None
	defects: Crossfades = field(default_factory=Crossfades)
	parameters: Parameters | None = None


@pytest.fixture
def trial() -> Trial:
	return Trial()


def _number(text: str) -> float:
	return float(text.replace(",", "."))


def _levels(text: str) -> list[float]:
	return [float(level) for level in text.split(",")]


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


@given(parsers.re(r"ses crêtes de début de (?P<start>[-\d, ]+) dB et de fin de (?P<end>[-\d, ]+) dB"))
def peaks(trial: Trial, empty_database: Connection, start: str, end: str) -> None:
	measure = {"loudness": {"start_peaks": _levels(start), "end_peaks": _levels(end)}}
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s", (json.dumps(measure), trial.sound)
	)


RULES = {"défaut": None, "force": "force", "interdit": "forbid"}
"""Les règles d'une banque pour un fade, telles que le scénario les dit, et telles qu'elles s'écrivent en base ; sans
règle, le sonore et la configuration décident."""


@given(
	parsers.re(
		r"une banque dont le fade-in est « (?P<entry>défaut|force|interdit) » et le fade-out « (?P<output>défaut|force|interdit) »"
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


@given("le seuil par défaut")
def default_limit() -> None:
	"""Rien à faire : la configuration garde son seuil par défaut."""


@given(parsers.re(r"un seuil de configuration de (?P<limit>-?\d+) dB"))
def configured_limit(trial: Trial, limit: str) -> None:
	trial.defects = Crossfades(peak_limit=float(limit))


@when("la diffusion lit ses paramètres de lecture")
def read(trial: Trial) -> None:
	# read_parameters ne lit du choix que le sonore et sa banque.
	choice = cast(Choice, SimpleNamespace(sound=trial.sound, bank=trial.bank))
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		trial.parameters = read_parameters(connection, choice, trial.defects)


@then(
	parsers.re(
		r"son crossfade de début est de (?P<start>[\d,]+) secondes? et son crossfade de fin de (?P<end>[\d,]+) secondes?"
	)
)
def crossfades(trial: Trial, start: str, end: str) -> None:
	assert trial.parameters is not None
	found = (trial.parameters.start_crossfade.total_seconds(), trial.parameters.end_crossfade.total_seconds())
	assert found == pytest.approx((_number(start), _number(end)))

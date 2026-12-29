"""Scénarios de la frise d'un sonore lue en base (https://github.com/dascritch/machincast/issues/823,
machincast.interface.timeline.plan_of)."""

import json
from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.configuration import Crossfades
from machincast.interface.on_air_postgres import PostgresOnAir
from machincast.interface.timeline import Plan, plan_of
from tests.interface_steps import Connection

scenarios("timeline_position.feature")


@dataclass
class Trial:
	sound: int = 0
	bank: int | None = None
	plan: Plan | None = None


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


@given("aucune position propre")
def without_own_position() -> None:
	"""Rien à faire : le sonore ne règle pas de position."""


@given(parsers.re(r"un fade-(?P<side>in|out) propre « (?P<position>\w+) »"))
def own_position(trial: Trial, empty_database: Connection, side: str, position: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s",
		(json.dumps({f"fade_{side}_position": position}), trial.sound),
	)


@when(
	parsers.re(
		r"la frise du sonore se lit en base, avec les positions de service « (?P<entry>\w+) » et « (?P<output>\w+) »"
	)
)
def read(trial: Trial, empty_database: Connection, entry: str, output: str) -> None:
	defects = Crossfades(entry=entry, output=output)  # type: ignore[arg-type]
	stored = PostgresOnAir(empty_database).stored_plan(trial.sound, trial.bank)
	assert stored is not None
	trial.plan = plan_of(stored, defects)


@then(parsers.parse("la frise montre le fade-in de {a:d} à {b:d} s et le fade-out de {c:d} à {d:d} s"))
def shown(trial: Trial, a: int, b: int, c: int, d: int) -> None:
	assert trial.plan is not None
	entry, output = trial.plan.fades()
	assert (entry, output) == (pytest.approx((a, b)), pytest.approx((c, d)))


ZONE = 10


def _window(index: int) -> list[float]:
	"""Les crêtes des dix secondes cherchées, basses, sauf celle-ci si elle est dans la fenêtre."""
	peaks = [-30.0] * ZONE
	if 0 <= index < ZONE:
		peaks[index] = -3.0
	return peaks


def _silence(connection: Connection, trial: Trial, column: str) -> int:
	line = connection.execute(f"SELECT {column} FROM sounds WHERE id = %s", (trial.sound,)).fetchone()
	assert line is not None
	return int(line[0].total_seconds())


def _measure(connection: Connection, trial: Trial, measure: dict[str, object]) -> None:
	connection.execute(
		"UPDATE sounds SET properties = jsonb_set(properties, '{loudness}', coalesce(properties -> 'loudness', '{}')"
		" || %s::jsonb) WHERE id = %s",
		(json.dumps(measure), trial.sound),
	)


@given(parsers.re(r"son premier pic à (?P<second>\d+) secondes?"))
def first_peak(trial: Trial, empty_database: Connection, second: str) -> None:
	start = _silence(empty_database, trial, "detected_start")
	_measure(empty_database, trial, {"start_from": start, "start_peaks": _window(int(second) - start)})


@given(parsers.re(r"son dernier pic à (?P<second>\d+) secondes? de la fin"))
def last_peak(trial: Trial, empty_database: Connection, second: str) -> None:
	end = _silence(empty_database, trial, "detected_end")
	_measure(empty_database, trial, {"end_from": end, "end_peaks": _window(int(second) - end)})


RULES = {"défaut": None, "force": "force", "interdit": "forbid"}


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


@then(parsers.parse("la frise montre le fade-in de {a:d} à {b:d} s et aucun fade-out"))
def without_output(trial: Trial, a: int, b: int) -> None:
	assert trial.plan is not None
	entry, output = trial.plan.fades()
	assert (entry, output) == (pytest.approx((a, b)), None)

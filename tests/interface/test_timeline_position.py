"""Scénarios de la frise d'un sonore lue en base (https://github.com/dascritch/machincast/issues/823,
machincast.interface.timeline.read_plan)."""

import json
from dataclasses import dataclass
from datetime import timedelta
from uuid import uuid4

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.configuration import Crossfades
from machincast.interface.timeline import Plan, read_plan
from tests.interface_steps import Connection

scenarios("timeline_position.feature")


@dataclass
class Trial:
	sound: int = 0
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
	trial.plan = read_plan(empty_database, trial.sound, None, defects)


@then(parsers.parse("la frise montre le fade-in de {a:d} à {b:d} s et le fade-out de {c:d} à {d:d} s"))
def shown(trial: Trial, a: int, b: int, c: int, d: int) -> None:
	assert trial.plan is not None
	entry, output = trial.plan.fades()
	assert (entry, output) == (pytest.approx((a, b)), pytest.approx((c, d)))

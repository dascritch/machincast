"""Scénarios du recul des fondus dans le son (https://github.com/dascritch/machincast/issues/1287).

La diffusion lit le sonore en base de test avec son rôle (machincast.player.broadcast_types.read_parameters), et
l'interface avec le sien (PostgresOnAir, timeline.plan_of) : les deux placements doivent être les mêmes.
"""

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
from machincast.interface.on_air_postgres import PostgresOnAir
from machincast.interface.timeline import Plan, plan_of
from machincast.player.broadcast_types import Parameters, read_parameters
from machincast.player.rundown import Choice
from machincast.shared.fades import LABELS, RECEDE_LABELS
from tests.categories import inverted
from tests.database_fixtures import sample_database_parameters

scenarios("fade_recede.feature")

Connection = psycopg.Connection[tuple[object, ...]]
Span = tuple[float, float]


@dataclass
class Trial:
	sound: int = 0
	on_air: Parameters | None = None
	shown: Plan | None = None


@pytest.fixture
def trial() -> Trial:
	return Trial()


def number(text: str) -> float:
	return float(text.replace(",", "."))


@given(parsers.re(r"un sonore dont le silence de (?P<side>début|fin) dure (?P<silence>[\d,]+) s"))
def sound(trial: Trial, empty_database: Connection, side: str, silence: str) -> None:
	silences = {"début": None, "fin": None, side: timedelta(seconds=number(silence))}
	line = empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, crossfade_start, crossfade_end,"
		" silence_detection, detected_start, detected_end)"
		" VALUES ('file', %s, 'Morceau', 'active', '60 s', '2 s', '3 s', true, %s, %s) RETURNING id",
		(f"/srv/musique/{uuid4().hex}.flac", silences["début"], silences["fin"]),
	).fetchone()
	assert line is not None
	trial.sound = int(str(line[0]))


def _own(database: Connection, sound: int, properties: dict[str, object]) -> None:
	database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE id = %s", (json.dumps(properties), sound)
	)


@given(parsers.re(r"ce sonore a, réglé à la main (?P<side>au début|à la fin) : (?P<edited>.+)"))
def edited(trial: Trial, empty_database: Connection, side: str, edited: str) -> None:
	fade, column = {"au début": ("fade_in", "detected_start"), "à la fin": ("fade_out", "detected_end")}[side]
	name, _separator, value = edited.partition(" « ")
	match name:
		case "la position":
			position = inverted(LABELS)[value.removesuffix(" »")]
			_own(empty_database, trial.sound, {f"{fade}_position": position})
		case "le point du fondu à 1 s":
			_own(empty_database, trial.sound, {f"{fade}_point": 1.0})
		case "la lecture":
			empty_database.execute("UPDATE sounds SET edited_fields = %s WHERE id = %s", ([column], trial.sound))
		case _:
			assert edited == "rien"


@given(parsers.parse("un pic à {instant} s de sa fin"))
def peak(trial: Trial, empty_database: Connection, instant: str) -> None:
	_own(empty_database, trial.sound, {"loudness": {"end_peaks": [-3.0], "end_from": number(instant)}})


@when(parsers.parse("la diffusion et l'interface placent ses fondus, qui reculent « {rule} »"))
def placed(trial: Trial, empty_database: Connection, rule: str) -> None:
	settings = Crossfades(recede=inverted(RECEDE_LABELS)[rule])
	# read_parameters ne lit du choix que le sonore et sa banque.
	choice = cast(Choice, SimpleNamespace(sound=trial.sound, bank=None))
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		trial.on_air = read_parameters(connection, choice, settings)
	with open_connection(*sample_database_parameters(), Role.INTERFACE) as connection:
		stored = PostgresOnAir(connection).stored_plan(trial.sound, None)
	assert stored is not None
	trial.shown = plan_of(stored, settings)


def spans(trial: Trial) -> dict[str, tuple[Span, Span]]:
	"""Le fade-in et le fade-out, à l'antenne et à l'écran, en secondes du fichier ; nul sans fondu."""
	assert (trial.on_air is not None) and (trial.on_air.duration is not None) and (trial.shown is not None)
	placement = trial.shown.placement()
	found = {}
	for place, offset, duration, entry, output in (
		(
			"antenne",
			trial.on_air.offset,
			trial.on_air.duration,
			trial.on_air.start_crossfade,
			trial.on_air.end_crossfade,
		),
		("écran", placement.offset, placement.duration, placement.entry_fade, placement.output_fade),
	):
		start = (offset) or (timedelta(0))
		end = start + duration
		found[place] = (
			(start.total_seconds(), (start + entry).total_seconds()),
			((end - output).total_seconds(), end.total_seconds()),
		)
	return found


@then(
	parsers.re(r"son fade-(?P<which>in|out) va de (?P<start>[\d,]+) à (?P<end>[\d,]+) s, à l'antenne comme à l'écran")
)
def placed_at(trial: Trial, which: str, start: str, end: str) -> None:
	for place, found in spans(trial).items():
		assert found[which == "out"] == pytest.approx((number(start), number(end))), place


@then("il n'a pas de fade-out, à l'antenne comme à l'écran")
def without_fade_out(trial: Trial) -> None:
	for place, (_entry, output) in spans(trial).items():
		assert output[0] == output[1], place

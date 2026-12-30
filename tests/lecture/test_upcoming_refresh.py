"""Scénarios des sonores à venir relus après une correction (https://github.com/dascritch/machincast/issues/858).

La diffusion tourne sur le moteur simulé. Les corrections se font en base, comme les écrirait la fiche d'un sonore ;
les étapes partagées, dont la demande de relire la grille, sont dans tests/broadcast_steps.py.
"""

from datetime import timedelta

import psycopg
from pytest_bdd import parsers, scenarios, then, when

from machincast.player.broadcast_types import Parameters
from tests.broadcast_steps import Bench, broadcast

scenarios("upcoming_refresh.feature")

Connection = psycopg.Connection[tuple[object, ...]]


def _id(bench: Bench, database: Connection, name: str) -> int:
	"""Le sonore, retrouvé par son fichier : son titre peut avoir été corrigé."""
	line = database.execute("SELECT id FROM sounds WHERE location = %s", (str(bench.files[name]),)).fetchone()
	assert line is not None
	return int(str(line[0]))


def _announced(bench: Bench, sound: int) -> Parameters:
	"""Ce que la diffusion a retenu du prochain sonore ou du sonore à venir : son tirage et ses paramètres."""
	planned = broadcast(bench)
	reserve = planned.reserve
	assert reserve is not None
	if reserve.choice.sound == sound:
		return reserve.parameters
	for item in planned.upcoming:
		if item.choice.sound == sound:
			return item.parameters
	raise AssertionError(f"sonore {sound} non annoncé")


@when(parsers.parse("l'artiste et le titre du sonore « {name} » deviennent « {artist} » et « {title} »"))
def corrected(bench: Bench, empty_database: Connection, name: str, artist: str, title: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET artist = %s, title = %s WHERE id = %s", (artist, title, _id(bench, empty_database, name))
	)


@when(parsers.parse("le sonore « {name} » est joué sans ses {seconds:d} premières secondes"))
def trimmed(bench: Bench, empty_database: Connection, name: str, seconds: int) -> None:
	empty_database.execute(
		"UPDATE sounds SET silence_detection = true, detected_start = make_interval(secs => %s) WHERE id = %s",
		(seconds, _id(bench, empty_database, name)),
	)


@then(parsers.parse("le sonore « {name} » est annoncé avec l'artiste « {artist} » et le titre « {title} »"))
def announced_names(bench: Bench, empty_database: Connection, name: str, artist: str, title: str) -> None:
	parameters = _announced(bench, _id(bench, empty_database, name))
	assert (parameters.artist, parameters.title) == (artist, title), parameters


@then(parsers.parse("le sonore « {name} » est annoncé pour {seconds:d} secondes"))
def announced_duration(bench: Bench, empty_database: Connection, name: str, seconds: int) -> None:
	parameters = _announced(bench, _id(bench, empty_database, name))
	assert parameters.duration == timedelta(seconds=seconds), parameters

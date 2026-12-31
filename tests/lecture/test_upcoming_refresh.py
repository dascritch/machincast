"""Scénarios des sonores à venir relus après une correction (https://github.com/dascritch/machincast/issues/858).

La diffusion tourne sur le moteur simulé. Les corrections se font en base, comme les écrirait la fiche d'un sonore ;
les étapes partagées, dont la demande de relire la grille, sont dans tests/broadcast_steps.py.
"""

from datetime import timedelta

import psycopg
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.player.broadcast_types import Parameters
from machincast.shared.fades import RECEDE_LABELS
from machincast.shared.protocol import player_pb2 as contract
from tests.broadcast_steps import Bench, _send, broadcast
from tests.categories import inverted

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


@given(
	parsers.parse("le sonore « {name} » règle lui-même un crossfade de fin de {seconds:d} seconde"),
)
def own_crossfade(bench: Bench, empty_database: Connection, name: str, seconds: int) -> None:
	empty_database.execute(
		"UPDATE sounds SET crossfade_end = make_interval(secs => %s) WHERE id = %s",
		(seconds, _id(bench, empty_database, name)),
	)


@when(
	parsers.parse(
		"l'interface demande à Machin player des crossfades par défaut de {start:d} secondes au début et {end:d}"
		" secondes à la fin"
	)
)
def changed_defaults(bench: Bench, start: int, end: int) -> None:
	_change_defaults(bench, start, end, "never")


@when(parsers.parse("l'interface lui demande que les fondus reculent « {rule} », avec les mêmes durées"))
def changed_receding(bench: Bench, rule: str) -> None:
	_change_defaults(bench, 2, 4, inverted(RECEDE_LABELS)[rule])


def _change_defaults(bench: Bench, start: int, end: int, recede: str) -> None:
	changed = contract.ChangeDefaultCrossfades(start_seconds=start, end_seconds=end, recede=f"RECEDE_{recede.upper()}")
	_send(bench, contract.Request(change_default_crossfades=changed))


@given(parsers.parse("le sonore « {name} » se joue sans ses silences, et n'en a pas"))
def without_silences(bench: Bench, empty_database: Connection, name: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET silence_detection = true, detected_start = NULL, detected_end = NULL WHERE id = %s",
		(_id(bench, empty_database, name),),
	)


FADES = r"un crossfade de (?P<start>\d+) secondes? au début et (?P<end>\d+) secondes? à la fin"


def _fades(parameters: Parameters) -> tuple[timedelta, timedelta]:
	return (parameters.start_crossfade, parameters.end_crossfade)


@then(parsers.re(rf"le sonore « (?P<name>[^»]+) » est annoncé avec {FADES}"))
def announced_fades(bench: Bench, empty_database: Connection, name: str, start: str, end: str) -> None:
	parameters = _announced(bench, _id(bench, empty_database, name))
	assert _fades(parameters) == (timedelta(seconds=int(start)), timedelta(seconds=int(end)))


@then(parsers.re(rf"le sonore en cours a {FADES}"))
def current_fades(bench: Bench, start: str, end: str) -> None:
	current = broadcast(bench).current
	assert current is not None
	assert _fades(current.parameters) == (timedelta(seconds=int(start)), timedelta(seconds=int(end)))


@then("le sonore en cours garde ses crossfades")
def kept_fades(bench: Bench) -> None:
	"""Aucun, comme la configuration à son démarrage."""
	current_fades(bench, "0", "0")


@then(parsers.parse("le sonore « {name} » est annoncé avec l'artiste « {artist} » et le titre « {title} »"))
def announced_names(bench: Bench, empty_database: Connection, name: str, artist: str, title: str) -> None:
	parameters = _announced(bench, _id(bench, empty_database, name))
	assert (parameters.artist, parameters.title) == (artist, title), parameters


@then(parsers.parse("le sonore « {name} » est annoncé pour {seconds:d} secondes"))
def announced_duration(bench: Bench, empty_database: Connection, name: str, seconds: int) -> None:
	parameters = _announced(bench, _id(bench, empty_database, name))
	assert parameters.duration == timedelta(seconds=seconds), parameters

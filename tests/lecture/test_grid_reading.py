"""Scénarios de la grille gardée en mémoire par Machin player (https://github.com/dascritch/machincast/issues/1014).

La diffusion tourne sur le moteur simulé, les changements se font en base, par une autre connexion que la sienne, comme
ceux de l'interface, sans lui demander de relire la grille. Les étapes partagées sont dans tests/broadcast_steps.py.
"""

from datetime import date

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.player import schedule_postgres
from machincast.shared.grid import DAY_NAMES, DAYS, Event

scenarios("grid_reading.feature")

Connection = psycopg.Connection[tuple[object, ...]]


@given(parsers.re(r"l'émission « (?P<name>[^»]+) » revient (?P<days>chaque .+)"))
def recurrence(empty_database: Connection, name: str, days: str) -> None:
	names = []
	for day in days.replace("chaque", "").split(" et "):
		names.append(DAYS[DAY_NAMES.index(day.strip())])
	empty_database.execute("UPDATE events SET recurrence_days = %s WHERE internal_name = %s", (names, name))


@when("je compte les relectures de la grille en base", target_fixture="reads")
def count_reads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
	reads: list[str] = []
	original = schedule_postgres.read_grid

	def read_grid(connection: Connection) -> list[Event]:
		reads.append("grille")
		return original(connection)

	monkeypatch.setattr(schedule_postgres, "read_grid", read_grid)
	return reads


@when(parsers.parse("l'événement « {name} » commence en base à {hour}"))
def move(empty_database: Connection, name: str, hour: str) -> None:
	"""Le 14 octobre 2026, à l'heure de Paris, celle du poste des scénarios."""
	empty_database.execute(
		"UPDATE events SET starts_at = %s::timestamptz WHERE internal_name = %s",
		(f"2026-10-14 {hour} Europe/Paris", name),
	)


@when(parsers.parse("l'événement « {name} » est supprimé en base"))
def delete(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE events SET deleted_at = clock_timestamp() WHERE internal_name = %s", (name,))


def _reinstate(connection: Connection, name: str, day: str) -> None:
	connection.execute(
		"DELETE FROM event_skips WHERE day = %s AND event_id = (SELECT id FROM events WHERE internal_name = %s)",
		(date.fromisoformat(day), name),
	)


@when(parsers.parse("la session du {day} de l'événement « {name} » est rétablie en base"))
def reinstate(empty_database: Connection, day: str, name: str) -> None:
	_reinstate(empty_database, name, day)


@when(parsers.parse("la session sautée de l'événement « {name} » passe du {day} au {other}"))
def swap(empty_database: Connection, name: str, day: str, other: str) -> None:
	"""Autant de sessions sautées qu'avant : leur nombre ne suffirait pas à voir le changement."""
	with empty_database.transaction():
		_reinstate(empty_database, name, day)
		empty_database.execute(
			"INSERT INTO event_skips (event_id, day) SELECT id, %s FROM events WHERE internal_name = %s",
			(date.fromisoformat(other), name),
		)


@when(parsers.parse("un changement de l'événement « {name} » est annulé avant d'être validé"))
def rolled_back(empty_database: Connection, name: str) -> None:
	with empty_database.transaction(force_rollback=True):
		move(empty_database, name, "20:00:03")


@then(parsers.parse("la grille a été relue {count:d} fois en base"))
def were_read(reads: list[str], count: int) -> None:
	assert len(reads) == count

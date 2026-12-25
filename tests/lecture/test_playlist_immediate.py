"""Scénarios de la playlist immédiate du binaire lecture (https://github.com/dascritch/machincast/issues/228).

La diffusion tourne sur le moteur simulé (tests/broadcast_steps.py, RecordingSimulatedEngine), qui suit l'horloge du
binaire. Les sonores à venir se lisent dans la diffusion : la socket d'état les publie (tests/lecture/test_state.py).
"""

import re
import uuid
from datetime import date, timedelta
from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then, when

from machincast import plugins
from machincast.shared.grid import SUBSTITUTIONS, Event, Replay, Substitution
from tests.broadcast_steps import Bench, Connection, hour, plays, sound, sound_show

scenarios("playlist_immediate.feature")


# ─── Étant donné ───────────────────────────────────────────


def _event(database: Connection, name: str) -> int:
	line = database.execute("SELECT id FROM events WHERE internal_name = %s", (name,)).fetchone()
	assert line is not None, name
	return int(str(line[0]))


@given(parsers.re(r"« (?P<name>[^»]+) » a passé (?P<sound_list>.+) à partir de (?P<start>[\d:]+)$"))
def played_session(empty_database: Connection, name: str, sound_list: str, start: str) -> None:
	"""Les passages d'une session, une minute chacun (https://github.com/dascritch/machincast/issues/692)."""
	instant = hour(f"2026-10-14 {start}")
	for sound_name in re.findall(r"« ([^»]+) »", sound_list):
		empty_database.execute(
			"INSERT INTO airplay (play_id, started_at, ended_at, played_duration, without_incident, sound_id, event_id)"
			" VALUES (%s, %s, %s, '1 minute', true, %s, %s)",
			(
				uuid.uuid4(),
				instant,
				instant + timedelta(minutes=1),
				sound(empty_database, sound_name),
				_event(empty_database, name),
			),
		)
		instant += timedelta(minutes=1)


@given(parsers.parse("un plugin qui fait rejouer à « {rerun} » la session du jour de « {source} », ses mêmes sonores"))
def replaying(bench: Bench, empty_database: Connection, rerun: str, source: str) -> None:
	rerun_id = _event(empty_database, rerun)
	source_id = _event(empty_database, source)

	def replays(event: Event, day: date) -> Replay | None:
		if event.id != rerun_id:
			return None
		return Replay(source_id, day, sounds=True)

	found = Substitution(lambda _event: frozenset(), lambda _event, _day: None, replaying=replays)
	plugins.active().points.subscribe("rediffusion", SUBSTITUTIONS, lambda _data: found)
	bench.points = plugins.active().points


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le sonore « {name} » est désactivé"))
def disable(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE sounds SET state = 'disabled' WHERE title = %s", (name,))


@when(parsers.parse("le fichier de test du sonore « {name} » disparaît"))
def disappeared_file(bench: Bench, name: str) -> None:
	"""La copie de test du fichier, dans le répertoire temporaire du scénario, est effacée par le test lui-même."""
	bench.files[name].unlink()


@when(
	parsers.re(
		r"(?P<category>l'émission|le spécial) « (?P<name>[^»]+) » de (?P<start>[\d:]+) à (?P<end>[\d:]+),"
		r" avec les sonores (?P<sound_list>.+), est ajoutée? à la grille"
	)
)
def add_to_grid(
	bench: Bench,
	empty_database: Connection,
	tmp_path: Path,
	category: str,
	name: str,
	start: str,
	end: str,
	sound_list: str,
) -> None:
	sound_show(bench, empty_database, tmp_path, category, name, start, end, sound_list)


# ─── Alors ─────────────────────────────────────────────────


@then("les passages, à partir du deuxième, sont les sonores notés")
def engaged_list(empty_database: Connection, notes: list[str]) -> None:
	played_list = []
	for p in plays(empty_database):
		played_list.append(p[0])
	assert len(notes) == 6, notes
	assert played_list[1 : 1 + len(notes)] == notes, (played_list, notes)

"""Étapes de l'enregistrement de l'airplay et du log (https://github.com/dascritch/machincast/issues/17)."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.database import Role, open_connection
from machincast.player.saving import Play, PlayStart, begin_play, close_unfinished, finish_play, record
from tests.database_fixtures import sample_database_parameters
from tests.log_texts import shown

scenarios("saving.feature")

Connection = psycopg.Connection[tuple[object, ...]]
PLAYBACK_SOURCES = Path(__file__).resolve().parents[1] / "src" / "machincast" / "player"


@dataclass
class Context:
	ids: dict[str, int] = field(default_factory=dict)
	play: Play | None = None


@pytest.fixture
def context() -> Context:
	return Context()


@pytest.fixture
def playback(empty_database: Connection) -> Iterator[Connection]:
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		yield connection


def hour(text: str) -> datetime:
	return datetime.fromisoformat(text).astimezone()


def create(database: Connection, query: str, values: tuple[object, ...]) -> int:
	line = database.execute(query + " RETURNING id", values).fetchone()
	assert line is not None
	return int(str(line[0]))


def event(database: Connection, name: str) -> int:
	return create(
		database,
		"INSERT INTO events (internal_name, priority, starts_at) VALUES (%s, 'show', %s)",
		(name, hour("2026-10-15 20:00:00")),
	)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("le sonore « {location} », de l'artiste « {artist} » et du titre « {title} »"))
def sound(context: Context, empty_database: Connection, location: str, artist: str, title: str) -> None:
	context.ids["sonore"] = create(
		empty_database,
		"INSERT INTO sounds (type, location, state, artist, title) VALUES ('file', %s, 'active', %s, %s)",
		(location, artist, title),
	)


@given(parsers.parse("la banque « {name} » qui le contient"))
def bank(context: Context, empty_database: Connection, name: str) -> None:
	context.ids[name] = create(
		empty_database, "INSERT INTO banks (internal_name, mode) VALUES (%s, 'sequential')", (name,)
	)
	empty_database.execute(
		"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)",
		(context.ids[name], context.ids["sonore"]),
	)


@given(parsers.parse("l'émission « {name} », dont il est le 2e élément, via la banque « {name_bank} »"))
def show(context: Context, empty_database: Connection, name: str, name_bank: str) -> None:
	context.ids[name] = event(empty_database, name)
	create(
		empty_database,
		"INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, 1, %s)",
		(context.ids[name], context.ids["sonore"]),
	)
	context.ids["element"] = create(
		empty_database,
		"INSERT INTO event_items (event_id, position, bank_id) VALUES (%s, 2, %s)",
		(context.ids[name], context.ids[name_bank]),
	)


@given(parsers.parse("l'émission « {name} », dont le sonore est le 1er élément, sans banque"))
def direct_show(context: Context, empty_database: Connection, name: str) -> None:
	context.ids[name] = event(empty_database, name)
	context.ids[f"element {name}"] = create(
		empty_database,
		"INSERT INTO event_items (event_id, position, sound_id) VALUES (%s, 1, %s)",
		(context.ids[name], context.ids["sonore"]),
	)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le binaire lecture commence ce passage à « {instant} »"))
def begin(context: Context, playback: Connection, instant: str) -> None:
	i = context.ids
	context.play = begin_play(playback, PlayStart(i["sonore"], i["Titres"], i["Magazine"], i["element"], hour(instant)))


@when(parsers.parse("le binaire lecture commence le passage de l'émission « {name} » à « {instant} »"))
def begin_live(context: Context, playback: Connection, name: str, instant: str) -> None:
	i = context.ids
	context.play = begin_play(playback, PlayStart(i["sonore"], None, i[name], i[f"element {name}"], hour(instant)))


@when(parsers.parse("le titre du sonore devient « {title} »"))
def new_title(context: Context, empty_database: Connection, title: str) -> None:
	empty_database.execute("UPDATE sounds SET title = %s WHERE id = %s", (title, context.ids["sonore"]))


@when(parsers.re(r"(?:le binaire lecture termine le passage|le termine) à « (?P<instant>[^»]+) », joué en entier"))
def finish_integer(context: Context, playback: Connection, instant: str) -> None:
	assert context.play is not None
	finish_play(playback, context.play, hour(instant))


@when(parsers.parse("le termine à « {instant} », coupé net"))
def finish_cut(context: Context, playback: Connection, instant: str) -> None:
	assert context.play is not None
	finish_play(playback, context.play, hour(instant), cut=True)


@when(parsers.parse("le termine à « {instant} », sur l'erreur « {error} »"))
def finish_error(context: Context, playback: Connection, instant: str, error: str) -> None:
	assert context.play is not None
	finish_play(playback, context.play, hour(instant), error=error)


@given(parsers.parse("le sonore dure {seconds:d} secondes"))
def lasts(context: Context, empty_database: Connection, seconds: int) -> None:
	empty_database.execute(
		"UPDATE sounds SET duration = %s WHERE id = %s", (timedelta(seconds=seconds), context.ids["sonore"])
	)


@when("Machin player redémarre, après un arrêt brutal")
def restarts(playback: Connection) -> None:
	"""Son démarrage ferme d'abord les passages restés sans fin (https://github.com/dascritch/machincast/issues/674)."""
	close_unfinished(playback, datetime.now().astimezone())


@when(parsers.parse("le binaire lecture consigne « {level} » « {kind} » : « {message} », à « {instant} »"))
def records(playback: Connection, level: str, kind: str, message: str, instant: str) -> None:
	record(playback, level, kind, message, hour(instant))


# ─── Alors ─────────────────────────────────────────────────


def airplay(database: Connection) -> list[tuple[object, ...]]:
	return database.execute(
		"SELECT play_id, ended_at, started_at, location, artist, title, sound_id, bank_id,"
		" event_id, event_item_id, played_duration, without_incident FROM airplay ORDER BY id"
	).fetchall()


@then(
	parsers.re(r"l'airplay contient 1 passage, commencé à « (?P<start>[^»]+) », (?:fini à « (?P<end>[^»]+) »|sans fin)")
)
def one_play(empty_database: Connection, start: str, end: str | None) -> None:
	"""https://github.com/dascritch/machincast/issues/674 : une ligne par passage."""
	ended = None
	if end is not None:
		ended = hour(end)
	found = []
	for line in airplay(empty_database):
		found.append((line[2], line[1]))
	assert found == [(hour(start), ended)]


@then(
	parsers.parse(
		"chaque ligne d'airplay recopie l'emplacement « {location} », l'artiste « {artist} » et le titre « {title} »"
	)
)
def copies(empty_database: Connection, location: str, artist: str, title: str) -> None:
	lines = airplay(empty_database)
	assert lines, lines
	for line in lines:
		assert line[3:6] == (location, artist, title), lines


@then(
	parsers.parse(
		"chaque ligne d'airplay référence le sonore, la banque « {name_bank} », l'émission « {name} » et son 2e élément"
	)
)
def references(context: Context, empty_database: Connection, name_bank: str, name: str) -> None:
	i = context.ids
	expected = (i["sonore"], i[name_bank], i[name], i["element"])
	every_one = True
	for line in airplay(empty_database):
		if line[6:10] != expected:
			every_one = False
			break
	assert every_one


@then("la ligne de début ne référence aucune banque")
def without_bank(empty_database: Connection) -> None:
	assert airplay(empty_database)[0][7] is None


@then(parsers.re(r"la ligne de fin indique (?P<seconds>\d+) secondes diffusées, (?P<outcome>sans|avec) incident"))
def end_line(empty_database: Connection, seconds: str, outcome: str) -> None:
	end = airplay(empty_database)[-1]
	assert end[1] is not None
	assert end[10] == timedelta(seconds=int(seconds))
	assert end[11] is (outcome == "sans")


def log(database: Connection) -> list[tuple[object, ...]]:
	"""Le log, ses textes tels que l'interface les montre, en français."""
	log = []
	for level, kind, message, *rest in database.execute(
		"SELECT level::text, kind, message, logged_at, sound_id, bank_id, event_id FROM log ORDER BY id"
	).fetchall():
		log.append((level, shown(kind), shown(message), *rest))
	return log


@then("le log ne contient rien")
def empty_log(empty_database: Connection) -> None:
	assert log(empty_database) == []


@then(parsers.parse("le log contient une ligne « {level} » « {kind} » pour ce sonore, la banque et l'émission"))
def log_line(context: Context, empty_database: Connection, level: str, kind: str) -> None:
	i = context.ids
	lines = log(empty_database)
	item_list = []
	for n, t, _, _, s, b, e in lines:
		item_list.append((n, t, s, b, e))
	assert item_list == [(level, kind, i["sonore"], i["Titres"], i["Magazine"])], lines


@then(parsers.parse("cette ligne du log mentionne « {text} »"))
def mention(empty_database: Connection, text: str) -> None:
	assert text in str(log(empty_database)[-1][2])


@then(
	parsers.parse(
		"le log contient une ligne « {level} » « {kind} » datée de « {instant} », qui mentionne « {message} »"
	)
)
def dated_line(empty_database: Connection, level: str, kind: str, instant: str, message: str) -> None:
	lines = log(empty_database)
	assert len(lines) == 1, lines
	n, t, m, h, *_ = lines[0]
	assert (n, t, h) == (level, kind, hour(instant))
	assert message in str(m)


@then("aucun module du binaire lecture n'écrit dans le log autrement que par machincast.player.saving")
def a_only_log() -> None:
	"""La requête est dans machincast.player.queries (https://github.com/dascritch/machincast/issues/583), que seul
	machincast.player.saving appelle."""
	faults = []
	for path in sorted(PLAYBACK_SOURCES.glob("*.py")):
		text = path.read_text(encoding="utf-8")
		if (path.name != "queries.py") and ("INSERT INTO log" in text):
			faults.append(path.name)
		if (path.name != "saving.py") and ("queries.insert_log(" in text):
			faults.append(path.name)
	assert not faults, faults

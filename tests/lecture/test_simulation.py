"""Étapes du mode simulation de Machin player (https://github.com/dascritch/machincast/issues/21).

Les étapes de la diffusion viennent de tests/broadcast_steps.py. Les sorties de la simulation sont écrites dans le
répertoire temporaire du scénario.
"""

import csv
import logging
import re
import shlex
import shutil
import subprocess
import sys
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from psycopg.rows import TupleRow
from pytest_bdd import given, parsers, scenarios, then, when

import machincast.audio
import machincast.player.engine
from machincast.audio import UnavailableAudioOutput
from machincast.configuration import Crossfades, Metadata
from machincast.database import Role, open_connection
from machincast.player.plugin_points import SOUND_EFFECTS, SOUND_GAIN
from machincast.player.simulation import Result, read_only, simulate
from machincast.plugins.points import Points
from machincast.shared import montage, parameters, queries
from machincast.shared.log_levels import LEVELS
from tests.broadcast_steps import Bench, Connection, create_sound, event, hour, quoted_names, sound
from tests.database_fixtures import CONFIGURATION_TEST, sample_database_parameters
from tests.log_texts import shown

scenarios("simulation.feature")


@dataclass
class Context:
	directory: Path | None = None
	results: list[Result] = field(default_factory=list)
	before: tuple[object, ...] | None = None
	metadata: Metadata = field(default_factory=lambda: Metadata(hide=False, public_text=""))
	error: Exception | None = None
	process: subprocess.CompletedProcess[str] | None = None
	grid_reads: int = 0
	points: Points | None = None


@pytest.fixture
def context() -> Context:
	return Context()


def result(context: Context) -> Result:
	assert context.results
	return context.results[-1]


def database_state(database: Connection) -> tuple[object, ...]:
	"""Tout ce que la simulation pourrait changer : airplay, log, et chaque sonore."""
	line = database.execute(
		"SELECT (SELECT count(*) FROM airplay), (SELECT count(*) FROM log),"
		" (SELECT COALESCE(jsonb_agg(to_jsonb(s) ORDER BY s.id), '[]') FROM sounds s)"
	).fetchone()
	assert line is not None
	return tuple(line)


def launch_simulation(
	context: Context,
	database: Connection,
	start: str,
	end: str,
	seed: int | None = None,
	name: str | None = None,
	crossfades: Crossfades | None = None,
) -> None:
	assert context.directory is not None
	context.before = database_state(database)
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		context.results.append(
			simulate(
				connection,
				context.directory,
				hour(start),
				hour(end),
				seed,
				name,
				context.metadata,
				(crossfades) or (Crossfades()),
				points=context.points,
			)
		)


def titles(context: Context) -> list[str]:
	titles = []
	for line in result(context).plays:
		titles.append(str(line.title))
	return titles


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("le format général « {text} » des sonores"))
def general_format(empty_database: Connection, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/170"""
	parameters.write(empty_database, queries.SOUNDS_FORMAT_PARAMETER, {"format": text}, {}, None)
	empty_database.commit()


@given(parsers.parse("des sorties de simulation dans un répertoire temporaire, avec le texte public « {text} »"))
def temporary_outputs(context: Context, tmp_path: Path, caplog: pytest.LogCaptureFixture, text: str) -> None:
	caplog.set_level(logging.INFO, logger="machincast")
	context.directory = tmp_path / "sorties"
	context.metadata = Metadata(hide=False, public_text=text)


@given(parsers.parse("chaque sonore dure {minutes:d} minute"))
def sound_duration(empty_database: Connection, minutes: int) -> None:
	empty_database.execute("UPDATE sounds SET duration = %s WHERE type = 'file'", (timedelta(minutes=minutes),))


@given(parsers.parse("l'émission « {name} » du « {start} » au « {end} », avec le sonore « {sound_name} »"))
def dated_show(
	bench: Bench, empty_database: Connection, tmp_path: Path, name: str, start: str, end: str, sound_name: str
) -> None:
	event(bench, empty_database, tmp_path, name, "show", hour(start), hour(end), [sound_name])


@given(parsers.parse("le stream « {name} » à l'adresse « {address} »"))
def stream(empty_database: Connection, name: str, address: str) -> None:
	empty_database.execute("INSERT INTO sounds (type, stream_url, title) VALUES ('stream', %s, %s)", (address, name))


@given(parsers.parse("« {name} » a été joué dans le fil « {feed} » le « {instant} »"))
def plays_in_feed(empty_database: Connection, name: str, feed: str, instant: str) -> None:
	line = empty_database.execute(
		"SELECT e.id, ee.id FROM events e JOIN event_items ee ON ee.event_id = e.id"
		" WHERE e.internal_name = %s AND ee.sound_id = %s",
		(feed, sound(empty_database, name)),
	).fetchone()
	assert line is not None
	empty_database.execute(
		"INSERT INTO airplay (play_id, started_at, sound_id, event_id, event_item_id, title)"
		" VALUES (%s, %s, %s, %s, %s, %s)",
		(uuid.uuid4(), hour(instant), sound(empty_database, name), line[0], line[1], name),
	)


@given(parsers.re(r"la banque séquentielle « (?P<name>[^»]+) » des sonores (?P<list_>.+), marquée « ne pas répéter »"))
def bank_to_no_repeat(bench: Bench, empty_database: Connection, tmp_path: Path, name: str, list_: str) -> None:
	created = empty_database.execute(
		"INSERT INTO banks (internal_name, mode, no_repeat) VALUES (%s, 'sequential', true) RETURNING id", (name,)
	).fetchone()
	assert created is not None
	for position, sound_name in enumerate(re.findall(r"« ([^»]+) »", list_), start=1):
		empty_database.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)",
			(created[0], create_sound(bench, empty_database, tmp_path, sound_name), position),
		)


@given(parsers.re(r"la banque « (?P<name>[^»]+) » des sonores (?P<list_>.+), de nom public « (?P<public_name>[^»]+) »"))
def named_bank(
	bench: Bench, empty_database: Connection, tmp_path: Path, name: str, list_: str, public_name: str
) -> None:
	created = empty_database.execute(
		"INSERT INTO banks (internal_name, public_name, mode) VALUES (%s, %s, 'sequential') RETURNING id",
		(name, public_name),
	).fetchone()
	assert created is not None
	for position, sound_name in enumerate(re.findall(r"« ([^»]+) »", list_), start=1):
		empty_database.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)",
			(created[0], create_sound(bench, empty_database, tmp_path, sound_name), position),
		)


@given(
	parsers.re(
		r"la séquence « (?P<name>[^»]+) », qui appelle deux fois la banque « (?P<bank>[^»]+) »,"
		r" de nom public « (?P<public_name>[^»]+) », masquée"
	)
)
def hidden_sequence(empty_database: Connection, name: str, bank: str, public_name: str) -> None:
	created = empty_database.execute(
		"INSERT INTO sequences (internal_name, public_name, hide_metadata) VALUES (%s, %s, true) RETURNING id",
		(name, public_name),
	).fetchone()
	line = empty_database.execute("SELECT id FROM banks WHERE internal_name = %s", (bank,)).fetchone()
	assert (created is not None) and (line is not None)
	for position in (1, 2):
		empty_database.execute(
			"INSERT INTO sequence_items (sequence_id, position, bank_id) VALUES (%s, %s, %s)",
			(created[0], position, line[0]),
		)


@given(
	parsers.re(
		r"le fil musical permanent « (?P<name>[^»]+) », avec (?P<list_>(?:la banque|la séquence|le sonore) « .+)"
	)
)
def feed_with_items(bench: Bench, empty_database: Connection, tmp_path: Path, name: str, list_: str) -> None:
	created = empty_database.execute(
		"INSERT INTO events (internal_name, priority) VALUES (%s, 'background_programming') RETURNING id", (name,)
	).fetchone()
	assert created is not None
	for position, (category, item_name) in enumerate(
		re.findall(r"(banque|séquence|sonore) « ([^»]+) »", list_), start=1
	):
		table = {"banque": "banks", "séquence": "sequences"}.get(category)
		if table is not None:
			line = empty_database.execute(
				f"SELECT id FROM {table} WHERE internal_name = %s",
				(item_name,),
			).fetchone()
			assert line is not None
			reference = int(str(line[0]))
		else:
			reference = create_sound(bench, empty_database, tmp_path, item_name)
		column = {"banque": "bank_id", "séquence": "sequence_id"}.get(category, "sound_id")
		empty_database.execute(
			f"INSERT INTO event_items (event_id, position, {column}) VALUES (%s, %s, %s)",
			(created[0], position, reference),
		)


@given(parsers.parse("« {name} » a été joué via la banque « {bank} » le « {instant} »"))
def plays_via_bank(empty_database: Connection, name: str, bank: str, instant: str) -> None:
	line = empty_database.execute("SELECT id FROM banks WHERE internal_name = %s", (bank,)).fetchone()
	assert line is not None
	empty_database.execute(
		"INSERT INTO airplay (play_id, started_at, sound_id, bank_id, title) VALUES (%s, %s, %s, %s, %s)",
		(uuid.uuid4(), hour(instant), sound(empty_database, name), line[0], name),
	)


@given("le masquage de tous les sonores")
def hide_all(empty_database: Connection) -> None:
	empty_database.execute("UPDATE sounds SET hide_metadata = true")


@given("aucune sortie audio ne peut être créée")
def without_audio_output(monkeypatch: pytest.MonkeyPatch) -> None:
	def refuse(*arguments: object, **options: object) -> object:
		raise UnavailableAudioOutput("aucune sortie audio dans ce scénario")

	monkeypatch.setattr(machincast.audio, "create_output", refuse)
	monkeypatch.setattr(machincast.player.engine, "create_output", refuse)


@given(parsers.re(r"le sonore « (?P<name>[^»]+) » a un maximum de (?P<maximum>\d+) lectures?"))
def sound_maximum(empty_database: Connection, name: str, maximum: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET max_plays = %s WHERE id = %s", (int(maximum), sound(empty_database, name))
	)


@given(parsers.parse("le sonore « {name} » a déjà {count:d} diffusions, sorties de l'airplay"))
def earlier_plays(empty_database: Connection, name: str, count: int) -> None:
	empty_database.execute("UPDATE sounds SET plays = %s WHERE id = %s", (count, sound(empty_database, name)))


@given(parsers.parse("un plugin qui donne à chaque sonore un gain de {gain:d} dB, et l'effet « {effect} »"))
def plugin(context: Context, gain: int, effect: str) -> None:
	context.points = Points()
	context.points.subscribe("scénario", SOUND_GAIN, lambda _sound: gain)
	context.points.subscribe("scénario", SOUND_EFFECTS, lambda _sound: effect)


# ─── Quand ─────────────────────────────────────────────────


@when(
	parsers.re(
		r"je simule la diffusion du « (?P<start>[^»]+) » au « (?P<end>[^»]+) »"
		r"(?:, avec la graine (?P<seed>\d+))?(?:, sous le nom « (?P<name>[^»]+) »)?$"
	)
)
def simulate_broadcast(
	context: Context, bench: Bench, empty_database: Connection, start: str, end: str, seed: str | None, name: str | None
) -> None:
	if seed is None:
		seed_number = None
	else:
		seed_number = int(seed)
	launch_simulation(context, empty_database, start, end, seed_number, name, bench.crossfades)


@when(
	parsers.re(
		r"je simule la diffusion du « (?P<start>[^»]+) » au « (?P<end>[^»]+) », en comptant les lectures de la grille$"
	)
)
def simulate_counting_grid(
	context: Context, bench: Bench, empty_database: Connection, monkeypatch: pytest.MonkeyPatch, start: str, end: str
) -> None:
	"""Les lectures des événements de la grille par la connexion de la simulation
	(https://github.com/dascritch/machincast/issues/879)."""
	reads: list[object] = []
	original = psycopg.Connection.execute

	def execute(
		connection: psycopg.Connection[TupleRow], query: object, *arguments: object, **options: object
	) -> object:
		if (connection is not empty_database) and ("FROM events WHERE priority <> 'fallback'" in str(query)):
			reads.append(query)
		return original(connection, query, *arguments, **options)  # type: ignore[arg-type]

	monkeypatch.setattr(psycopg.Connection, "execute", execute)
	launch_simulation(context, empty_database, start, end, None, None, bench.crossfades)
	monkeypatch.undo()
	context.grid_reads = len(reads)


@then(parsers.parse("la grille a été lue {count:d} fois"))
def grid_read(context: Context, count: int) -> None:
	assert context.grid_reads == count


@when(parsers.parse("je simule deux fois la diffusion du « {start} » au « {end} », avec la graine {seed:d}"))
def simulate_times_two(context: Context, empty_database: Connection, start: str, end: str, seed: int) -> None:
	launch_simulation(context, empty_database, start, end, seed)
	launch_simulation(context, empty_database, start, end, seed)


@when("une écriture dans le log est tentée pendant une simulation")
def write_during_simulation(context: Context, empty_database: Connection) -> None:
	with open_connection(*sample_database_parameters(), Role.PLAYBACK) as connection:
		try:
			with read_only(connection):
				connection.execute("INSERT INTO log (level, kind, message) VALUES ('info', 'essai', 'interdit')")
		except psycopg.Error as error:
			context.error = error


def playback_machin() -> str:
	return (shutil.which("Machin_player")) or (str(Path(sys.executable).parent / "Machin_player"))


@when(
	parsers.re(r"je lance Machin_player avec « (?P<arguments>.+) »(?P<without_database> et une socket inexistante)?$")
)
def launch(context: Context, tmp_path: Path, arguments: str, without_database: str | None) -> None:
	configuration = CONFIGURATION_TEST
	if without_database:
		configuration = tmp_path / "sans-base.toml"
		text = CONFIGURATION_TEST.read_text(encoding="utf-8")
		configuration.write_text(
			text.replace('socket = "/var/run/postgresql"', f'socket = "{tmp_path / "aucune-socket"}"'),
			encoding="utf-8",
		)
	context.process = subprocess.run(
		[playback_machin(), "--config", str(configuration), *shlex.split(arguments)],
		capture_output=True,
		text=True,
		timeout=60,
	)


@when(parsers.parse("je lance Machin_player sur la base de test avec « {arguments} »"))
def launch_on_test_database(context: Context, arguments: str) -> None:
	"""Dans un autre processus, comme l'interface."""
	context.process = subprocess.run(
		[
			*(sys.executable, "-m", "tests.simulation_fixtures"),
			*("--config", str(CONFIGURATION_TEST), "--directory", str(context.directory)),
			*shlex.split(arguments),
		],
		capture_output=True,
		text=True,
		timeout=60,
	)
	assert context.process.returncode == 0, context.process.stderr


# ─── Alors ─────────────────────────────────────────────────


def displayed_end(end: datetime | None) -> str:
	if end is None:
		return ""
	return f"{end.astimezone():%Y-%m-%d %H:%M:%S}"


@then("la simulation donne les passages :")
def expected_plays(context: Context, datatable: list[list[str]]) -> None:
	_, *lines = datatable
	obtained_list = []
	for p in result(context).plays:
		obtained_list.append([f"{p.start.astimezone():%Y-%m-%d %H:%M:%S}", displayed_end(p.end), str(p.title)])
	assert obtained_list == lines, obtained_list


@then("la simulation donne les passages, avec leur événement :")
def plays_with_event(context: Context, datatable: list[list[str]]) -> None:
	"""https://github.com/dascritch/machincast/issues/399"""
	_, *lines = datatable
	obtained_list = []
	for p in result(context).plays:
		obtained_list.append([f"{p.start.astimezone():%Y-%m-%d %H:%M:%S}", str(p.title), str(p.event)])
	assert obtained_list == lines, obtained_list


@then(parsers.parse("la simulation donne {count:d} passages"))
def play_count(context: Context, count: int) -> None:
	assert len(result(context).plays) == count


@then(parsers.re(r"la simulation donne les titres (?P<list_>.+)"))
def expected_titles(context: Context, list_: str) -> None:
	expected_names = quoted_names(list_)
	assert titles(context) == expected_names, titles(context)


@then("la base n'a pas changé")
def intact_database(context: Context, empty_database: Connection) -> None:
	assert database_state(empty_database) == context.before


@then("PostgreSQL la refuse, la transaction étant en lecture seule")
def refusal(context: Context, empty_database: Connection) -> None:
	assert isinstance(context.error, psycopg.errors.ReadOnlySqlTransaction), repr(context.error)
	assert empty_database.execute("SELECT count(*) FROM log WHERE kind = 'essai'").fetchone() == (0,)


@then(parsers.parse("chaque tranche de 3 passages joue « a », « b » et « c », chacun une fois"))
def cycles(context: Context) -> None:
	seen_list = titles(context)
	assert len(seen_list) == 6, seen_list
	assert (sorted(seen_list[:3]) == ["a", "b", "c"]) and (sorted(seen_list[3:]) == ["a", "b", "c"]), seen_list


@then("les deux simulations donnent les mêmes passages")
def same_plays(context: Context) -> None:
	titles_by_result = []
	for result in context.results:
		titles = []
		for play in result.plays:
			titles.append(str(play.title))
		titles_by_result.append(titles)
	first, second = titles_by_result
	assert (first == second) and (len(set(first)) > 1), (first, second)


@then(parsers.re(r"la simulation a consigné (?P<count>\d+) (?P<level>info|alerte|incident) « (?P<kind>[^»]+) »"))
def records(context: Context, count: str, level: str, kind: str) -> None:
	item_list = []
	for n, t, _ in result(context).log:
		item_list.append((n, shown(t)))
	lines = Counter(item_list)
	label_dict = {}
	for value, label in LEVELS.items():
		label_dict[label] = value
	in_database = label_dict[level]
	assert lines[(in_database, kind)] == int(count), result(context).log


@then(parsers.parse("le sonore « {name} » est toujours à l'état « {state} » en base"))
def state_in_database(empty_database: Connection, name: str, state: str) -> None:
	line = empty_database.execute(
		"SELECT state::text FROM sounds WHERE id = %s", (sound(empty_database, name),)
	).fetchone()
	assert line == (state,)


@then(parsers.parse("la simulation a écrit « {name} » en .csv, .pls, .html et .json"))
def written_files(context: Context, name: str) -> None:
	assert context.directory is not None
	extension_list = []
	for extension in (".csv", ".pls", ".html", ".json"):
		extension_list.append(context.directory / f"{name}{extension}")
	expected_list = tuple(extension_list)
	assert result(context).files == expected_list
	every_one = True
	for path in expected_list:
		if not (path.is_file()):
			every_one = False
			break
	assert every_one, list(context.directory.iterdir())


def file(context: Context, extension: str) -> Path:
	path_list = []
	for path in result(context).files:
		if path.suffix == extension:
			path_list.append(path)
	return path_list[0]


def _seconds_as_text(seconds: float | None) -> str:
	if seconds is None:
		return ""
	return f"{seconds:g}"


@then("le montage de la simulation donne :")
def simulated_montage(context: Context, bench: Bench, datatable: list[list[str]]) -> None:
	header, *expected = datatable
	names = {str(path): name for name, path in bench.files.items()}
	rows = []
	for segment in montage.read(file(context, ".json").read_text(encoding="utf-8")).segments:
		cells = {
			"sonore": names.get(str(segment.path), "stream"),
			"début": _seconds_as_text(segment.start),
			"durée": _seconds_as_text(segment.duration),
			"dans le fichier": _seconds_as_text(segment.offset),
			"volumes": " ".join(f"{instant:g}:{volume:g}" for instant, volume in segment.volumes),
			"gain": f"{segment.gain:g}",
			"effets": (segment.effects) or (""),
		}
		rows.append([cells[name] for name in header])
	assert rows == expected


@then(parsers.parse("le CSV de la simulation a {count:d} lignes de passage, sur les deux jours"))
def simulation_csv(context: Context, count: int) -> None:
	with file(context, ".csv").open(encoding="utf-8-sig", newline="") as source:
		lines = list(csv.DictReader(source, delimiter=";"))
	assert len(lines) == count
	line_set = set()
	for line in lines:
		line_set.add(line["start"][:10])
	assert line_set == {"2026-10-20", "2026-10-21"}, lines


@then(parsers.parse("la playlist de la simulation compte {count:d} entrées"))
def simulation_playlist(context: Context, count: int) -> None:
	assert f"NumberOfEntries={count}" in file(context, ".pls").read_text(encoding="utf-8")


@then("la page de la simulation montre l'emplacement de chaque fichier joué")
def page_with_locations(context: Context) -> None:
	page = file(context, ".html").read_text(encoding="utf-8")
	for line in result(context).plays:
		assert f">{line.location}<" in page, page
	assert (">f1<" not in page) and (">f2<" not in page), page


@given(parsers.parse("le masquage du sonore « {name} »"))
def hide_sound(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE sounds SET hide_metadata = true WHERE id = %s", (sound(empty_database, name),))


def fetched_outputs(context: Context) -> dict[str, str]:
	"""Les sorties à lire, sans le montage."""
	fetched_outputs = {}
	*read, _montage = (result(context).files) or (())
	for path in read:
		fetched_outputs[path.suffix] = path.read_text(encoding="utf-8-sig")
	return fetched_outputs


@then(
	parsers.parse("les sorties de la simulation montrent « {visible} », mais pas « {hides} », remplacé par « {text} »")
)
def hidden_outputs(context: Context, visible: str, hides: str, text: str) -> None:
	outputs = fetched_outputs(context)
	# Le CSV, interne, garde le titre réel : voir « le CSV de la simulation garde le titre ».
	outputs.pop(".csv", None)
	for extension, content in outputs.items():
		assert (visible in content) and (text in content), (extension, content)
		assert (f">{hides}<" not in content) and (f";{hides};" not in content) and (f"={hides}\n" not in content), (
			extension,
			content,
		)


@then(parsers.parse("le CSV de la simulation garde le titre « {title} » et donne « {text} » comme texte public"))
def internal_csv(context: Context, title: str, text: str) -> None:
	with file(context, ".csv").open(encoding="utf-8-sig", newline="") as source:
		lines = list(csv.DictReader(source, delimiter=";"))
	assert {"title": title, "public_text": text} in [
		{"title": line["title"], "public_text": line["public_text"]} for line in lines
	], lines


@then(parsers.parse("le CSV de la simulation nomme la séquence « {name} » pour {count:d} passages"))
def sequence_in_csv(context: Context, name: str, count: int) -> None:
	with file(context, ".csv").open(encoding="utf-8-sig", newline="") as source:
		lines = list(csv.DictReader(source, delimiter=";"))
	total = 0
	for line in lines:
		if line["sequence"] == name:
			total += 1
	assert total == count, lines


@then(
	parsers.parse("les sorties de la simulation donnent l'emplacement des fichiers de « {first} » et de « {second} »")
)
def outputs_with_locations(context: Context, empty_database: Connection, first: str, second: str) -> None:
	for name in (first, second):
		line = empty_database.execute(
			"SELECT location FROM sounds WHERE id = %s", (sound(empty_database, name),)
		).fetchone()
		assert line is not None
		for extension, content in fetched_outputs(context).items():
			assert str(line[0]) in content, (extension, name)


@then(parsers.parse("la page de la simulation signale l'alerte « {kind} »"))
def warning_page(context: Context, kind: str) -> None:
	page = file(context, ".html").read_text(encoding="utf-8")
	assert ("alerte" in page) and (kind in page), page


@then(parsers.parse("il s'arrête avec le code {code:d}, en signalant « {pattern} »"))
def stop(context: Context, code: int, pattern: str) -> None:
	assert context.process is not None
	assert context.process.returncode == code, context.process.stderr
	assert pattern in context.process.stderr, context.process.stderr


@then("sa sortie standard compte de 0 à 100, un nombre par ligne, avant son bilan")
def counted(context: Context) -> None:
	assert context.process is not None
	lines = context.process.stdout.splitlines()
	assert lines[:101] == [str(percent) for percent in range(101)]
	assert "300 passages" in lines[101]


@then("sa sortie standard n'a que son bilan")
def only_report(context: Context) -> None:
	assert context.process is not None
	assert "5 passages" in context.process.stdout.splitlines()[0]


@then(parsers.parse("le journal du binaire a signalé « {text} »"))
def reported_log(caplog: pytest.LogCaptureFixture, text: str) -> None:
	found = False
	for r in caplog.records:
		if (r.levelno == logging.WARNING) and (text in r.getMessage()):
			found = True
			break
	assert found, caplog.text

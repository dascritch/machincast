"""Scénarios de Machin indexer --reset-fades (https://github.com/dascritch/machincast/issues/1225)."""

import json
import logging
from datetime import timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest
import tomlkit
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.indexer.__main__ import main
from tests.database_fixtures import configuration_test

scenarios("fade_reset.feature")

Connection = psycopg.Connection[Any]
SOUND = "SELECT crossfade_start, crossfade_end, detected_start, edited_fields, properties, modified_at FROM sounds WHERE title = %s"
FADES = {"fade_in_point": 1.5, "fade_out_point": 2, "fade_in_position": "before", "fade_out_position": "after"}
PEAK_RULE = {"fade_in_rule": "force"}


@pytest.fixture
def before(empty_database: Connection) -> dict[str, object]:
	"""Chaque sonore, avant le lancement."""
	return {}


@pytest.fixture
def configuration(tmp_path: Path) -> Path:
	"""Une configuration dont la base de production est la base de test."""
	known = configuration_test()
	document = tomlkit.parse(known.path.read_text(encoding="utf-8"))
	database = document["database"]
	assert isinstance(database, dict)
	database["production"], database["test"] = known.database.test, f"{known.database.test}_autre"
	path = tmp_path / "machincast.toml"
	path.write_text(tomlkit.dumps(document), encoding="utf-8")
	return path


def _sound(database: Connection, title: str) -> object:
	return database.execute(SOUND, (title,)).fetchone()


# ─── Étant donné ───────────────────────────────────────────


@given("les sonores aux fondus réglés à la main « Neige » et « Pluie », et « Vent » sans fondu réglé")
def sounds(empty_database: Connection, before: dict[str, object]) -> None:
	"""« Neige » a des durées, dont une nulle ; « Pluie », seulement des points et des positions."""
	edited = ["title", "detected_start"]
	for title, start, end, fields, properties in (
		("Neige", timedelta(0), timedelta(seconds=3), [*edited, "crossfade_start", "crossfade_end"], PEAK_RULE),
		("Pluie", None, None, edited, {**PEAK_RULE, **FADES}),
		("Vent", None, None, edited, PEAK_RULE),
	):
		empty_database.execute(
			"INSERT INTO sounds (type, location, title, crossfade_start, crossfade_end, detected_start, edited_fields,"
			" properties) VALUES ('file', %s, %s, %s, %s, '1 s', %s, %s::jsonb)",
			(f"/srv/{title}.flac", title, start, end, fields, json.dumps(properties)),
		)
		before[title] = _sound(empty_database, title)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.re(r"je lance « Machin indexer (?P<options>[^»]+) »$"), target_fixture="launching")
def launch(caplog: pytest.LogCaptureFixture, configuration: Path, options: str) -> tuple[int, list[str]]:
	caplog.clear()
	with caplog.at_level(logging.INFO, logger="machincast"):
		code = main(["--config", str(configuration), *options.split()])
	return code, [record.getMessage() for record in caplog.records]


@when(parsers.parse("je lance « Machin indexer --reset-fades --sound » pour « {title} »"), target_fixture="launching")
def launch_for(
	empty_database: Connection, caplog: pytest.LogCaptureFixture, configuration: Path, title: str
) -> tuple[int, list[str]]:
	line = empty_database.execute("SELECT id FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line is not None
	return launch(caplog, configuration, f"--reset-fades --sound {line[0]}")


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("Machin indexer se termine avec le code {code:d}, et ne dit que « {text} »"))
def ends(launching: tuple[int, list[str]], code: int, text: str) -> None:
	assert launching == (code, [text])


@then(parsers.parse("« {title} » n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête"))
def cleared(empty_database: Connection, title: str) -> None:
	found = _sound(empty_database, title)
	assert isinstance(found, tuple)
	assert found[:-1] == (None, None, timedelta(seconds=1), ["title", "detected_start"], PEAK_RULE)


@then(parsers.parse("« {title} » n'a pas été modifié"))
def untouched(empty_database: Connection, before: dict[str, object], title: str) -> None:
	assert _sound(empty_database, title) == before[title]


@then("le log ne note pas ce lancement comme une indexation")
def not_recorded(empty_database: Connection) -> None:
	assert empty_database.execute("SELECT kind, message FROM log").fetchall() == []

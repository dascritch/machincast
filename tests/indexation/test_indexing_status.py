"""Scénarios du statut des indexations (https://github.com/dascritch/machincast/issues/392).

La fenêtre lit la doublure de son port, tests.doubles.maintenance ; la suite de contrat vérifie que PostgreSQL compte
de même (https://github.com/dascritch/machincast/issues/1159). Le parcours de l'indexeur, lui, écrit dans la base de test.
"""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.database import Role, open_connection
from machincast.indexer.check import Report
from machincast.indexer.directories import index_directories
from machincast.interface import indexing_status
from tests.database_fixtures import sample_database_parameters
from tests.doubles.maintenance import InMemoryMaintenance, Sound
from tests.sounds import sample_copy

scenarios("indexing_status.feature")

Connection = psycopg.Connection[tuple[object, ...]]


NOW = datetime(2026, 12, 28, 10, 0, tzinfo=UTC)


@pytest.fixture
def context() -> SimpleNamespace:
	return SimpleNamespace(status=None, window=None)


@pytest.fixture
def repository() -> InMemoryMaintenance:
	return InMemoryMaintenance()


@given(
	parsers.re(
		r"les banques « (?P<first>[^»]+) », des répertoires « (?P<a>[^»]+) » et « (?P<b>[^»]+) », et « (?P<second>[^»]+) »,"
		r" des répertoires « (?P<c>[^»]+) » et « (?P<d>[^»]+) »"
	)
)
def banks(repository: InMemoryMaintenance, first: str, a: str, b: str, second: str, c: str, d: str) -> None:
	repository.banks = {first: [a, b], second: [c, d]}


@given("un démarrage de Machin_indexer noté dans le log il y a une heure")
def started(repository: InMemoryMaintenance) -> None:
	repository.started_at = NOW - timedelta(hours=1)


@given(
	parsers.re(
		r"les répertoires « (?P<a>[^»]+) » et « (?P<b>[^»]+) » parcourus depuis, et « (?P<c>[^»]+) » parcouru avant"
	)
)
def scanned(repository: InMemoryMaintenance, a: str, b: str, c: str) -> None:
	since = NOW - timedelta(minutes=10)
	repository.scans = {a: since, b: since, c: NOW - timedelta(days=1)}


@given(
	parsers.parse(
		"{none:d} sonore sans indexation, {summary:d} sonores à l'indexation sommaire et {complete:d} sonores à l'indexation complète"
	)
)
def sounds(repository: InMemoryMaintenance, none: int, summary: int, complete: int) -> None:
	repository.sounds = [Sound()] * none + [Sound(checked=True)] * summary
	repository.sounds += [Sound(checked=True, audited=True)] * complete


@given("un sonore supprimé et un stream")
def ignored(repository: InMemoryMaintenance) -> None:
	repository.sounds += [Sound(deleted=True), Sound(stream=True)]


@given("aucun démarrage de Machin_indexer dans le log")
def no_start(repository: InMemoryMaintenance) -> None:
	repository.started_at = None


@when("le statut des indexations est lu")
def read(repository: InMemoryMaintenance, context: SimpleNamespace) -> None:
	context.status = repository.status()


@then(parsers.parse("il compte {to_scan:d} répertoire à scanner et {done:d} répertoires scannés"))
def directories(context: SimpleNamespace, to_scan: int, done: int) -> None:
	assert (context.status.to_scan, context.status.scanned) == (to_scan, done)


@then(
	parsers.parse(
		"il compte {found:d} sonores détectés, {summary:d} à l'indexation sommaire et {complete:d} à l'indexation complète"
	)
)
def counted(context: SimpleNamespace, found: int, summary: int, complete: int) -> None:
	assert (context.status.sounds, context.status.summary, context.status.complete) == (found, summary, complete)


@given("la fenêtre « Statut des indexations » ouverte")
@when("j'ouvre « Statut des indexations… » dans le menu « Maintenance »")
def opened(repository: InMemoryMaintenance, context: SimpleNamespace, qtbot: QtBot) -> None:
	context.window = indexing_status.StatusWindow(repository)
	qtbot.addWidget(context.window)
	context.window.open_()
	assert context.window.timer.isActive()


@when(parsers.parse("le répertoire « {directory} » est parcouru"))
def scanned_now(repository: InMemoryMaintenance, directory: str) -> None:
	repository.scans[directory] = NOW


@when(parsers.parse("la base ne répond plus au statut des indexations : « {reason} »"))
def unreachable(repository: InMemoryMaintenance, context: SimpleNamespace, reason: str) -> None:
	repository.error = reason
	context.window.refresh()


@then(parsers.parse("la fenêtre « Statut des indexations » dit « {text} »"))
def said(context: SimpleNamespace, text: str) -> None:
	assert context.window.ui.since.text() == text


@when("la fenêtre se met à jour")
def refreshed(context: SimpleNamespace, qtbot: QtBot) -> None:
	before = context.window.status
	qtbot.waitUntil(lambda: context.window.status != before, timeout=indexing_status.REFRESH * 3)


@then("la fenêtre « Statut des indexations » montre :")
def shown(context: SimpleNamespace, datatable: list[list[str]]) -> None:
	ui = context.window.ui
	assert context.window.windowTitle() == "Statut des indexations"
	values = {
		ui.to_scan_caption.text(): ui.to_scan.text(),
		ui.scanned_caption.text(): ui.scanned.text(),
		ui.found_caption.text(): ui.found.text(),
		ui.summary_caption.text(): ui.summary.text(),
		ui.complete_caption.text(): ui.complete.text(),
	}
	_headers, *rows = datatable
	for line, value in rows:
		assert values[line.strip()] == value.strip(), values


@then(parsers.re(r"le camembert « (?P<title>[^»]+) » a les parts : (?P<parts>.+)"))
def pie(context: SimpleNamespace, title: str, parts: str) -> None:
	charts = {
		context.window.directories_pie.title: context.window.directories_pie,
		context.window.sounds_pie.title: context.window.sounds_pie,
	}
	found = []
	for item in charts[title].slices:
		found.append(f"« {item.label} » {item.value}")
	assert ", ".join(found) == parts
	assert context.window.isVisible()
	charts[title].repaint()


@given(parsers.parse("une banque « {name} » du répertoire de test « {directory} », qui contient un fichier flac"))
def live_bank(empty_database: Connection, context: SimpleNamespace, tmp_path: Path, name: str, directory: str) -> None:
	folder = tmp_path / directory
	folder.mkdir()
	sample_copy("flac", folder)
	context.directory = folder
	empty_database.execute(
		"WITH bank AS (INSERT INTO banks (internal_name, mode) VALUES (%s, 'sequential') RETURNING id)"
		" INSERT INTO bank_directories (bank_id, directory) SELECT id, %s FROM bank",
		(name, str(folder)),
	)


@when("l'indexeur parcourt les répertoires des banques")
def indexed(empty_database: Connection) -> None:
	with open_connection(*sample_database_parameters(), Role.INDEXING) as connection:
		index_directories(connection, Report())
		connection.commit()


@then(parsers.parse("le répertoire « {directory} » a une date de parcours"))
def has_date(empty_database: Connection, context: SimpleNamespace, directory: str) -> None:
	line = empty_database.execute(
		"SELECT scanned_at > now() - %s FROM bank_directories WHERE directory = %s",
		(timedelta(minutes=5), str(context.directory)),
	).fetchone()
	assert line == (True,)

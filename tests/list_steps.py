"""Étapes partagées des scénarios de l'interface : les listes (tables des sonores, banques, séquences, événements)

Chargé comme greffon pytest par tests/conftest.py (https://github.com/dascritch/machincast/issues/444 : découpé de
tests/interface_steps.py, par domaine).
"""

from datetime import datetime

import psycopg
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QTableView
from pytest_bdd import given, parsers, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import lists_postgres
from machincast.interface.lists import ANOMALY_COLUMN, IDENTIFIER, List
from machincast.interface.next_broadcast import Broadcast
from tests.database_fixtures import sample_database_parameters
from tests.interface_steps import (
	NAME,
	Connection,
	Context,
	found_in_tab,
	identifier,
	lines,
	list_,
	tab_title,
	type_,
	window,
)
from tests.menu_steps import wait_check
from tests.waiting import settle

HOLDING = 10
"""Secondes pendant lesquelles la base fait attendre les recherches ; PostgreSQL coupe alors la connexion qui les retient :
un fil de l'interface qui attendrait avec elles échoue, au lieu de bloquer le test."""
READ_ONLY_BY_SEARCHES = ("bank_directories", "sequence_items", "event_items")
"""Les tables que lisent les listes des banques, des séquences et des événements, et rien d'autre dans ces scénarios."""
SEARCHES = (
	"SELECT pid FROM pg_stat_activity WHERE datname = current_database() AND state = 'active'"
	" AND wait_event_type = 'Lock' AND query LIKE 'WITH query AS%'"
)
"""Les recherches que la base fait attendre, par leur processus : chacune a sa connexion."""


@when(parsers.parse("je tape « {text} » dans le filtre de la liste"))
def apply_filter(interface: Context, qtbot: QtBot, text: str) -> None:
	type_(qtbot, list_(interface).filter_, text)
	found_in_tab(interface)


@given(parsers.parse("{count:d} sonores sans artiste ni titre, de /srv/grande/1.flac à /srv/grande/{last:d}.flac"))
def many_sounds(empty_database: Connection, count: int, last: int) -> None:
	"""https://github.com/dascritch/machincast/issues/383"""
	assert count == last
	empty_database.execute(
		"INSERT INTO sounds (type, location, state, duration)"
		" SELECT 'file', '/srv/grande/' || n || '.flac', 'active', '3 min' FROM generate_series(1, %s) n",
		(count,),
	)


@given("un élément de chaque genre")
def one_of_each(empty_database: Connection) -> None:
	"""Aucun n'est en anomalie (https://github.com/dascritch/machincast/issues/1009)."""
	empty_database.execute(
		"WITH sound AS (INSERT INTO sounds (type, location, title, state) VALUES ('file', '/srv/j1.flac', 'j1', 'active')"
		" RETURNING id), bank AS (INSERT INTO banks (internal_name, mode) VALUES ('Musique', 'random') RETURNING id),"
		" sequence AS (INSERT INTO sequences (internal_name) VALUES ('Passage musical') RETURNING id),"
		" event AS (INSERT INTO events (internal_name, priority) VALUES ('Fil musical', 'background_programming')"
		" RETURNING id), feed AS (INSERT INTO feeds (name, url) VALUES ('Musicale', 'https://flux.exemple/m')),"
		" drawn AS (INSERT INTO bank_sounds (bank_id, sound_id, position) SELECT bank.id, sound.id, 1"
		" FROM bank CROSS JOIN sound),"
		" chained AS (INSERT INTO sequence_items (sequence_id, sound_id, position)"
		" SELECT sequence.id, sound.id, 1 FROM sequence CROSS JOIN sound)"
		" INSERT INTO event_items (event_id, sound_id, position) SELECT event.id, sound.id, 1 FROM event CROSS JOIN sound"
	)


NAMED = {
	"événements": ("INSERT INTO events (internal_name, priority)", "'background_programming'"),
	"séquences": ("INSERT INTO sequences (internal_name, public_name)", "NULL"),
	"banques": ("INSERT INTO banks (internal_name, mode)", "'random'"),
	"sonores": ("INSERT INTO sounds (title, type, location, state)", "'file', '/srv/' || n || '.flac', 'active'"),
	"feeds": ("INSERT INTO feeds (name, url)", "'https://flux.exemple/' || n"),
}
"""De quoi créer un élément de chaque genre, par son nom, ou son titre, et ce qu'il lui faut d'autre."""


@given(parsers.re(r"(?P<count>\d+) (?P<elements>\w+), de « Élément 001 » à « Élément (?P<last>\d+) »"))
def many_elements(empty_database: Connection, count: str, elements: str, last: str) -> None:
	"""https://github.com/dascritch/machincast/issues/1009"""
	assert int(last) == int(count)
	insertion, other = NAMED[elements]
	empty_database.execute(
		f"{insertion} SELECT 'Élément ' || lpad(n::text, 3, '0'), {other} FROM generate_series(1, %s) n", (int(count),)
	)


@given(parsers.parse("un feed « {name} », suivi par {count:d} streams"))
def followed_feed(empty_database: Connection, name: str, count: int) -> None:
	empty_database.execute(
		"WITH feed AS (INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id)"
		" INSERT INTO sounds (type, feed_id, title) SELECT 'stream', feed.id, 'Direct ' || n"
		" FROM feed CROSS JOIN generate_series(1, %s) n",
		(name, f"https://flux.exemple/{name}", count),
	)


@given(parsers.parse("l'audit du sonore « {title} » est demandé"))
def requested_audit(empty_database: Connection, title: str) -> None:
	empty_database.execute("UPDATE sounds SET audit_requested = true WHERE title = %s", (title,))


@then(parsers.re(r"la table de la liste a (?P<count>\d+) lignes?$"))
def table_lines(interface: Context, count: str) -> None:
	assert list_(interface).table.model().rowCount() == int(count)


@when("je descends au bas de la table de la liste")
def list_to_bottom(interface: Context, qtbot: QtBot) -> None:
	"""La vue demande la page suivante (fetchMore) en arrivant au bas de la table, une fois ses lignes disposées."""
	settle(qtbot)
	bar = list_(interface).table.verticalScrollBar()
	bar.setValue(bar.maximum())
	settle(qtbot)


@then("la table de la liste montre sa première ligne")
def shown_beginning(interface: Context, qtbot: QtBot) -> None:
	table = list_(interface).table
	settle(qtbot, lambda: table.rowAt(0) == 0)


@then(parsers.parse("la première ligne de la liste a pour titre « {title} »"))
def first_title(interface: Context, title: str) -> None:
	assert lines(interface)[0]["Titre"] == title, lines(interface)[:3]


@when(parsers.parse("je clique sur le titre de la colonne « {title} »"))
def sort(interface: Context, qtbot: QtBot, title: str) -> None:
	click_title(qtbot, list_(interface).table, title)
	found_in_tab(interface)


def click_title(qtbot: QtBot, table: QTableView, title: str) -> None:
	"""Un clic sur le titre de cette colonne du tableau."""
	header = table.horizontalHeader()
	model = table.model()
	titles = []
	for column_rank in range(model.columnCount()):
		titles.append(str(model.headerData(column_rank, Qt.Orientation.Horizontal)))
	column = titles.index(title)
	position = QPoint(header.sectionViewportPosition(column) + header.sectionSize(column) // 2, header.height() // 2)
	qtbot.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=position)


@when("je sélectionne toutes les lignes de la liste")
def select_all(interface: Context) -> None:
	list_(interface).table.selectAll()


@when("la base fait attendre les recherches")
def hold_searches(interface: Context) -> None:
	"""Une autre connexion verrouille, sans y rien changer, la vue où une recherche lit les sonores, et les tables des autres
	listes : l'interface ne les lit pas ailleurs dans ces scénarios."""
	socket, database = sample_database_parameters()
	interface.held = psycopg.connect(host=str(socket), dbname=database)
	interface.held.execute(f"SET idle_in_transaction_session_timeout = '{HOLDING}s'")
	interface.held.execute("ALTER VIEW located_sounds SET (security_invoker = true)")
	for table in READ_ONLY_BY_SEARCHES:
		interface.held.execute(f"LOCK TABLE {table} IN ACCESS EXCLUSIVE MODE")


@when("la base répond de nouveau")
def release_searches(interface: Context) -> None:
	assert interface.held is not None
	interface.held.rollback()
	interface.held.close()
	interface.held = None


@then(parsers.re(r"la base a (?P<count>\d+) recherches? en cours(?P<other>, une autre que la précédente)?$"))
def ongoing_searches(
	interface: Context, empty_database: Connection, qtbot: QtBot, count: str, other: str | None
) -> None:
	before = interface.searches

	def expected() -> bool:
		interface.searches = [pid for (pid,) in empty_database.execute(SEARCHES).fetchall()]
		new = (other is None) or (set(before).isdisjoint(interface.searches))
		return (len(interface.searches) == int(count)) and (new)

	settle(qtbot, expected)


@when("la base refuse les recherches")
def refuse_searches(interface: Context) -> None:
	def refused() -> Connection:
		raise psycopg.OperationalError("connexion refusée")

	repositories = [
		window(interface).searches,
		*(opened.model.repository for opened in window(interface).tab_manager.lists),
	]
	for repository in repositories:
		interface.monkeypatch.setattr(repository, "connect", refused)


@then("la liste n'invite pas à créer un premier élément")
def without_invitation(interface: Context) -> None:
	opened = list_(interface)
	assert (opened.empty is not None) and (not opened.empty.isVisible()) and (opened.table.isVisible())


@then("la liste invite à créer un premier élément")
def with_invitation(interface: Context) -> None:
	opened = list_(interface)
	assert (opened.empty is not None) and (opened.empty.isVisible()) and (not opened.table.isVisible())


@when("la fenêtre de l'interface se ferme")
def close_window(interface: Context) -> None:
	window(interface).close()


@when("je compte les calculs de la prochaine diffusion")
def count_schedules(interface: Context) -> None:
	real = lists_postgres.next_broadcasts

	def counted(connection: Connection, now: datetime) -> dict[int, Broadcast]:
		interface.schedules += 1
		return real(connection, now)

	interface.monkeypatch.setattr(lists_postgres, "next_broadcasts", counted)


@then(parsers.parse("la prochaine diffusion s'est calculée {count:d} fois"))
def counted_schedules(interface: Context, count: int) -> None:
	found_in_tab(interface)
	assert interface.schedules == count


@when("j'efface le filtre de la liste")
def erase_filter(interface: Context) -> None:
	list_(interface).filter_.clear()
	found_in_tab(interface)


@then(parsers.re(r"les listes qui proposent de créer un élément sont (?P<buttons>.+)"))
def new_buttons(interface: Context, buttons: str) -> None:
	tabs = window(interface).ui.tabs
	with_ = []
	for index in range(tabs.count()):
		opened = tabs.widget(index)
		if (isinstance(opened, List)) and (not opened.ui.new.isHidden()):
			with_.append(f"{tab_title(tabs, index)} : {opened.ui.new.text()}")
	assert with_ == NAME.findall(buttons)


@then("la liste montre :")
def expected_entries(interface: Context, datatable: list[list[str]]) -> None:
	headers, *rows = datatable
	expected_list = []
	for values in rows:
		cells = []
		for v in values:
			cells.append(interface.path(v.strip()))
		expected_list.append(dict(zip(headers, cells, strict=True)))
	assert lines(interface) == expected_list, lines(interface)


@then(parsers.re(r"la colonne « (?P<column>[^»]+) » de la liste montre (?P<values>«.+|rien)$"))
def displayed_column(interface: Context, column: str, values: str) -> None:
	line_list = []
	for line in lines(interface):
		line_list.append(line[column])
	assert line_list == NAME.findall(values), lines(interface)


@then(parsers.parse("la ligne « {name} » de la liste montre « {value} » dans la colonne « {column} »"))
def displayed_cell(interface: Context, name: str, value: str, column: str) -> None:
	"""https://github.com/dascritch/machincast/issues/762"""
	found = []
	for line in lines(interface):
		if line["Nom"] == name:
			found.append(line[column])
	assert found == [value], lines(interface)


@then(parsers.re(r"la liste montre les titres (?P<titles>.+)"))
def shown_titles(interface: Context, titles: str) -> None:
	line_list = []
	for line in lines(interface):
		line_list.append(line["Titre"])
	assert line_list == NAME.findall(titles), lines(interface)


def marked_list(interface: Context) -> list[list[str]]:
	"""Les lignes en anomalie de la liste ouverte, son nom et son infobulle : ⚠️ dans la première colonne, l'infobulle
	sur toutes ses cellules, et aucune icône, ni sur le nom ni ailleurs. Les autres n'ont ni ⚠️ ni infobulle
	(https://github.com/dascritch/machincast/issues/138, https://github.com/dascritch/machincast/issues/327)."""
	model = list_(interface).table.model()
	assert model.headerData(0, Qt.Orientation.Horizontal) == ANOMALY_COLUMN
	found_list = []
	for row in range(model.rowCount()):
		cells = []
		for column in range(model.columnCount()):
			cells.append(model.index(row, column))
		cell_set = set()
		for cell in cells:
			cell_set.add(cell.data(Qt.ItemDataRole.DecorationRole))
		assert cell_set == {None}
		bubbles = set()
		for cell in cells:
			bubbles.add(cell.data(Qt.ItemDataRole.ToolTipRole))
		if cells[0].data() == ANOMALY_COLUMN:
			assert len(bubbles) == 1, bubbles
			found_list.append([str(cells[0].data(IDENTIFIER + 1)), str(bubbles.pop())])
		else:
			assert (cells[0].data(), bubbles) == ("", {None}), bubbles
	return found_list


@then(parsers.re(r"la liste marque en anomalie les lignes (?P<names>.+), avec l'infobulle « (?P<tooltip>[^»]+) »"))
def anomalies(interface: Context, names: str, tooltip: str) -> None:
	name_list = []
	for name in NAME.findall(names):
		name_list.append([name, tooltip])
	assert marked_list(interface) == name_list


@then("la liste marque en anomalie les lignes et infobulles :")
def anomalies_and_tooltips(interface: Context, datatable: list[list[str]]) -> None:
	"""Chaque ligne en anomalie a son infobulle, propre à la ligne (https://github.com/dascritch/machincast/issues/140)."""
	_headers, *rows = datatable
	line_list = []
	for line, tooltip in rows:
		line_list.append([line.strip(), tooltip.strip()])
	assert marked_list(interface) == line_list


@then(parsers.parse("la première colonne de la liste est « {title} », avec l'infobulle « {tooltip} »"))
def anomaly_column(interface: Context, title: str, tooltip: str) -> None:
	model = list_(interface).table.model()
	header = (
		model.headerData(0, Qt.Orientation.Horizontal),
		model.headerData(0, Qt.Orientation.Horizontal, Qt.ItemDataRole.ToolTipRole),
	)
	assert header == (title, tooltip)
	assert list_(interface).table.horizontalHeader().visualIndex(0) == 0


@then(parsers.parse("la liste n'a pas de colonne « {title} »"))
def without_column(interface: Context, title: str) -> None:
	model = list_(interface).table.model()
	titles = []
	for column in range(model.columnCount()):
		titles.append(model.headerData(column, Qt.Orientation.Horizontal))
	assert title not in titles


@then(parsers.re(r"le compte de la liste est « (?P<text>[^»]*) »"))
def count(interface: Context, text: str) -> None:
	assert list_(interface).count.text() == text


@then(parsers.parse("le compte de la liste devient « {text} »"))
def future_count(interface: Context, qtbot: QtBot, text: str) -> None:
	opened = list_(interface)
	settle(qtbot, lambda: opened.count.text() == text)


@then(parsers.parse("le compte de la liste commence par « {text} »"))
def beginning_of_count(interface: Context, text: str) -> None:
	assert list_(interface).count.text().startswith(text), list_(interface).count.text()


@then(parsers.parse("{count:d} lignes de la liste sont sélectionnées"))
def selected_lines(interface: Context, count: int) -> None:
	assert len(list_(interface).selection()) == count


@when(parsers.parse("le sonore « {location} » est supprimé hors de l'interface"))
def deleted_elsewhere(empty_database: Connection, location: str) -> None:
	"""Comme l'indexeur ou une autre interface (https://github.com/dascritch/machincast/issues/567)."""
	empty_database.execute("UPDATE sounds SET deleted_at = clock_timestamp() WHERE location = %s", (location,))


@then("la table de la liste montre les sonores dans l'ordre, sans doublon ni trou")
def without_gap(interface: Context, empty_database: Connection) -> None:
	model = list_(interface).table.model()
	shown = []
	for row in range(model.rowCount()):
		shown.append(model.index(row, 0).data(IDENTIFIER))
	every_one = []
	for (sound,) in empty_database.execute("SELECT id FROM sounds ORDER BY id").fetchall():
		every_one.append(sound)
	assert shown == every_one[: len(shown)], shown


@then(parsers.parse("l'écran de détail de {category} « {name} » est demandé"))
def detail(interface: Context, empty_database: Connection, category: str, name: str) -> None:
	tables = {
		"sonore": ("sounds", "title"),
		"banque": ("banks", "internal_name"),
		"séquence": ("sequences", "internal_name"),
		"événement": ("events", "internal_name"),
		"feed": ("feeds", "name"),
	}
	table, column = tables[category]
	assert interface.requests == [(category, identifier(empty_database, table, column, name))], interface.requests


@then(parsers.parse("le fichier « {path} » est vérifié aussitôt, et devient actif"))
def checked_file(interface: Context, empty_database: Connection, qtbot: QtBot, path: str) -> None:
	"""Un fichier déposé sur une fiche enregistrée (https://github.com/dascritch/machincast/issues/1146)."""
	wait_check(interface, qtbot)
	rows = empty_database.execute(
		"SELECT type::text, state::text FROM sounds WHERE location = %s", (interface.path(path),)
	).fetchall()
	assert rows == [("file", "active")]


@then("les fichiers déposés sont intacts")
def intact_list(interface: Context) -> None:
	file_dict = {}
	for file in interface.files:
		file_dict[file] = file.read_bytes()
	assert file_dict == interface.files

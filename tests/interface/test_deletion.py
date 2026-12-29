"""Scénarios de la suppression d'un élément depuis sa fiche (https://github.com/dascritch/machincast/issues/33).

Les étapes de la fenêtre, des listes, des fiches et des fenêtres de dialogue sont dans tests/interface_steps.py ;
celles-ci suppriment, et lisent la base de test et le répertoire du scénario.
"""

import threading
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLineEdit, QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.choice_postgres import choice_of
from machincast.interface.deleted_elements import DeletedElementsWindow
from machincast.interface.lists import SOUNDS
from machincast.interface.search_repository import Criteria, FoundPage
from machincast.shared.result import Ok
from tests.interface_steps import (
	NAME,
	Connection,
	Context,
	date_or_none,
	deletion_questions,
	identifier,
	lines,
	opened_card,
	window,
)
from tests.waiting import searched

scenarios("deletion.feature")

NAMES = "COALESCE(s.title, b.internal_name, q.internal_name)"
LISTS = {
	"la banque": (
		"banks",
		f"SELECT {NAMES} FROM bank_sounds e JOIN sounds s ON s.id = e.sound_id"
		" LEFT JOIN banks b ON false LEFT JOIN sequences q ON false WHERE e.bank_id = %s ORDER BY e.position",
	),
	"la séquence": (
		"sequences",
		f"SELECT {NAMES} FROM sequence_items e LEFT JOIN sounds s ON s.id = e.sound_id"
		" LEFT JOIN banks b ON b.id = e.bank_id LEFT JOIN sequences q ON false"
		" WHERE e.sequence_id = %s ORDER BY e.position",
	),
	"l'événement": (
		"events",
		f"SELECT {NAMES} FROM event_items e LEFT JOIN sounds s ON s.id = e.sound_id"
		" LEFT JOIN banks b ON b.id = e.bank_id LEFT JOIN sequences q ON q.id = e.sequence_id"
		" WHERE e.event_id = %s ORDER BY e.position",
	),
}
"""La table de la banque, de la séquence ou de l'événement, et la requête des noms de ses éléments, dans l'ordre."""


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("« {title} » qui est passé à l'antenne pendant « {event} »"))
def play(empty_database: Connection, title: str, event: str) -> None:
	"""Le début d'un passage dans l'historique de diffusion, qui recopie l'emplacement, l'artiste et le titre."""
	empty_database.execute(
		"INSERT INTO airplay (play_id, sound_id, event_id, location, artist, title)"
		" SELECT gen_random_uuid(), s.id, %s, s.location, s.artist, s.title FROM sounds s"
		" WHERE s.title = %s",
		(identifier(empty_database, "events", "internal_name", event), title),
	)


# ─── Quand ─────────────────────────────────────────────────


@then("la fiche signale une suppression impossible")
def impossible_deletion(interface: Context) -> None:
	"""En haut de la fiche, comme toute erreur (https://github.com/dascritch/machincast/issues/270)."""
	card = opened_card(interface)
	assert card.error.isVisibleTo(card)
	assert card.error.text().startswith("Suppression impossible : ")


@then("seule la question de suppression a été posée")
def only_question(interface: Context) -> None:
	assert len(interface.questions) == 1, interface.questions
	assert interface.questions == deletion_questions(interface)


@then(
	parsers.re(
		r"la liste en base de (?P<category>la banque|la séquence|l'événement) « (?P<name>[^»]+) » est"
		r" (?P<names>rien|«.+)"
	)
)
def list_in_database(empty_database: Connection, category: str, name: str, names: str) -> None:
	"""Les éléments, dans l'ordre : un sonore par son titre, une banque ou une séquence par son nom."""
	table, query = LISTS[category]
	lines = empty_database.execute(query, (identifier(empty_database, table, "internal_name", name),)).fetchall()
	line_list = []
	for line in lines:
		line_list.append(str(line[0]))
	assert line_list == NAME.findall(names)


@then(parsers.parse("l'historique de diffusion garde le passage de « {sound} », à l'emplacement « {location} »"))
def kept_play(interface: Context, empty_database: Connection, sound: str, location: str) -> None:
	lines = empty_database.execute("SELECT artist, title, location FROM airplay").fetchall()
	artist, title = sound.split(" – ")
	assert lines == [(artist, title, interface.path(location))]


@then("les fichiers du scénario sont intacts")
def intact_list(interface: Context) -> None:
	assert interface.files != []
	file_dict = {}
	for file in interface.files:
		file_dict[file] = file.read_bytes()
	assert file_dict == interface.files


@then(parsers.parse("le dossier « {folder} » est toujours là"))
def folder_there(interface: Context, folder: str) -> None:
	assert Path(interface.path(folder)).is_dir()


@then(parsers.parse("le stream « {title} » n'a plus d'événement de secours"))
def without_fallback(empty_database: Connection, title: str) -> None:
	lines = empty_database.execute("SELECT fallback_event_id FROM sounds WHERE title = %s", (title,)).fetchall()
	assert lines == [(None,)]


# ─── Suppression différée (https://github.com/dascritch/machincast/issues/267) ───


@when(parsers.parse("une autre banque « {name} » est créée en base"))
def other_bank(empty_database: Connection, name: str) -> None:
	empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", (name,))


@then(parsers.re(r"les champs de la fiche (?P<no>ne )?se modifient(?: pas)?"))
def fields(interface: Context, no: str | None) -> None:
	"""Les champs de saisie ; la case et les boutons de la fiche en lecture seule, sauf « Restaurer »."""
	card = opened_card(interface)
	inputs = []
	for field in card.findChildren(QLineEdit):
		if field.parent() is not None:
			inputs.append(field)
	assert inputs != []
	active_list = []
	for field in inputs:
		if field.isEnabled():
			active_list.append(field.objectName())
	if no is None:
		assert active_list != [], "aucun champ modifiable"
	else:
		assert active_list == [], active_list


@then("la fiche se parcourt encore : ses barres de défilement ne sont pas figées")
def still_scrolls(interface: Context) -> None:
	"""https://github.com/dascritch/machincast/issues/978."""
	assert opened_card(interface).scrolling.verticalScrollBar().isEnabled()


@then(parsers.re(r"la fiche propose « (?P<yes>[^»]+) », pas « (?P<no>[^»]+) »"))
def offers(interface: Context, yes: str, no: str) -> None:
	texts = {}
	for button in opened_card(interface).findChildren(QPushButton):
		texts[button.text()] = button
	assert (yes in texts) and (texts[yes].isEnabled()), list(texts)
	assert no not in texts, list(texts)


@then(parsers.re(r"la liste montre les noms (?P<names>.+)"))
def shown_names(interface: Context, names: str) -> None:
	line_list = []
	for line in lines(interface):
		line_list.append(line["Nom"])
	assert line_list == NAME.findall(names), lines(interface)


@then(parsers.parse("la recherche de « {text} » ne trouve rien"))
def empty_search(interface: Context, text: str) -> None:
	answer = window(interface).searches.page(Criteria(text), 50, None, threading.Event())
	assert answer == Ok(FoundPage([]))


@then(parsers.parse("le choix des sonores d'une banque ne propose pas « {title} »"))
def choice_without(interface: Context, qtbot: QtBot, title: str) -> None:
	assert interface.connection is not None
	choice = choice_of(interface.connection, SOUNDS)
	qtbot.addWidget(choice)
	searched(choice)
	model = choice.list_.table.model()
	headers = []
	for rank in range(model.columnCount()):
		headers.append(model.headerData(rank, Qt.Orientation.Horizontal))
	column = headers.index("Titre")
	titles = []
	for row in range(model.rowCount()):
		titles.append(model.index(row, column).data())
	assert titles != []
	assert title not in titles, titles


# ─── Éléments supprimés (https://github.com/dascritch/machincast/issues/700) ───


def _deleted_window(interface: Context) -> DeletedElementsWindow:
	found = window(interface).deleted_window
	assert found is not None
	return found


@then("la fenêtre « Éléments supprimés » montre :")
def deleted_shown(interface: Context, datatable: list[list[str]]) -> None:
	table = _deleted_window(interface).table
	shown = [table.headerItem().text(0), table.headerItem().text(1), table.headerItem().text(2)]
	shown.append(table.headerItem().text(3))
	rows = [shown]
	for index in range(table.topLevelItemCount()):
		item = table.topLevelItem(index)
		rows.append([item.text(0), item.text(1), item.text(2), item.text(3)])
	expected = []
	for row in datatable:
		cells = []
		for cell in row:
			cells.append(cell.strip())
		expected.append(cells)
	assert rows == expected


@when(parsers.parse("je double-clique sur « {name} » dans la fenêtre « Éléments supprimés »"))
def open_deleted(interface: Context, name: str) -> None:
	table = _deleted_window(interface).table
	for index in range(table.topLevelItemCount()):
		item = table.topLevelItem(index)
		if item.text(1) == name:
			table.itemDoubleClicked.emit(item, 1)
			return
	raise AssertionError(name)


@when("la fenêtre « Éléments supprimés » se relit")
def reread_deleted(interface: Context) -> None:
	"""Ce qu'elle fait en revenant au premier plan."""
	_deleted_window(interface).reread()


@then(parsers.parse("l'événement « {old} » s'appelle désormais « {new} »"))
def renamed(empty_database: Connection, old: str, new: str) -> None:
	assert empty_database.execute("SELECT 1 FROM events WHERE internal_name = %s", (old,)).fetchone() is None
	found = empty_database.execute(
		"SELECT count(*) FROM events WHERE internal_name = %s AND deleted_at IS NULL", (new,)
	).fetchone()
	assert found == (1,)


@when(parsers.parse("un autre événement « {name} » est créé en base, le lundi de {start} à {end}, depuis le {day}"))
def other_event(empty_database: Connection, name: str, start: str, end: str, day: str) -> None:
	empty_database.execute(
		"INSERT INTO events (internal_name, priority, starts_at, ends_at, recurrence_days)"
		" VALUES (%s, 'show', %s, %s, '{monday}')",
		(name, date_or_none(f"{day} {start}"), date_or_none(f"{day} {end}")),
	)

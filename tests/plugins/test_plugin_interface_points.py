"""Scénarios des points d'extension des fiches et des menus de l'interface
(https://github.com/dascritch/machincast/issues/591).

Les plugins sont imités par des abonnés aux points des plugins chargés (machincast.plugins.active), que
tests/conftest.py remet à vide après chaque scénario ; les notifications sont attendues (Points.close) avant d'être
lues.
"""

import json
import re
from collections.abc import Callable, Mapping
from dataclasses import replace
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QLineEdit, QMenu, QTreeWidgetItem, QVBoxLayout, QWidget
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import plugins
from machincast.interface.bank_card import SOUND, BankCard
from machincast.interface.card import Card, CardSection
from machincast.interface.lists import IDENTIFIER, EventNote, ListColumn
from machincast.interface.search import SEARCH_FIELDS_POINT, SearchField, SearchScreen
from machincast.interface.search_repository import Criteria, Tagging
from tests.interface_steps import Connection, Context, found_in_tab, list_, open_tab, opened_card, window
from tests.plugin_steps import Recorder

scenarios("plugin_interface_points.feature")


class Remark(CardSection):
	"""La section du plugin « remarque » : une remarque, rangée sous son nom dans les propriétés de la banque."""

	def __init__(self, connection: Connection, parent: QWidget | None) -> None:
		super().__init__(parent)
		self.connection = connection
		self.setObjectName("remarque")
		self.text = QLineEdit(self)
		QVBoxLayout(self).addWidget(self.text)
		self.text.textChanged.connect(self.changed)
		self.text.textChanged.connect(self.warned)

	def warning(self) -> str:
		"""Une banque à trier le dit en haut de la fiche (https://github.com/dascritch/machincast/issues/433)."""
		if self.text.text() == "à trier":
			return "La banque est à trier."
		return ""

	def read(self, identifier: int | None) -> None:
		found = self.connection.execute("SELECT properties ->> 'remarque' FROM banks WHERE id = %s", (identifier,))
		line = found.fetchone()
		text = ""
		if (line is not None) and (line[0] is not None):
			text = str(line[0])
		self.text.setText(text)

	def write(self, identifier: int) -> None:
		self.connection.execute(
			"UPDATE banks SET properties = properties || jsonb_build_object('remarque', %s::text) WHERE id = %s",
			(self.text.text(), identifier),
		)


def _section(interface: Context) -> Remark:
	found = opened_card(interface).findChild(Remark, "remarque")
	assert isinstance(found, Remark)
	return found


LISTED = {
	"événements": ("event", "SELECT id FROM events WHERE internal_name = %s"),
	"séquences": ("sequence", "SELECT id FROM sequences WHERE internal_name = %s"),
	"banques": ("bank", "SELECT id FROM banks WHERE internal_name = %s"),
	"sonores": ("sound", "SELECT id FROM sounds WHERE title = %s"),
	"feeds": ("feed", "SELECT id FROM feeds WHERE name = %s"),
}
"""Le genre de chaque liste, et de quoi retrouver un de ses éléments par son nom."""


def _bank(database: Connection, name: str) -> int | None:
	_category, query = LISTED["banques"]
	line = database.execute(query, (name,)).fetchone()
	if line is None:
		return None
	return int(str(line[0]))


@given("le plugin « remarque », qui ajoute sa section à la fiche d'une banque")
def remark_plugin() -> None:
	def section(data: Mapping[str, Any]) -> CardSection:
		return Remark(data["repository"], data["parent"])

	plugins.active().points.repository("remarque", lambda connection: connection)
	plugins.active().points.subscribe("remarque", "interface.bank_card", section)


@given(parsers.parse("la banque « {name} » a pour propriétés « {properties} »"))
def properties_set(empty_database: Connection, name: str, properties: str) -> None:
	empty_database.execute("UPDATE banks SET properties = %s::jsonb WHERE internal_name = %s", (properties, name))


@given(parsers.parse("un plugin abonné à « {first} » et à « {second} »"))
def subscribed(recorder: Recorder, first: str, second: str) -> None:
	recorder.subscribe(plugins.active().points, "témoin", [first, second])


@given(parsers.parse("un plugin qui refuse, à « {point} », un nom interne sans majuscule : « {reason} »"))
def refusing(point: str, reason: str) -> None:
	def check(data: Mapping[str, Any]) -> str | None:
		name = str(data["row"]["internal_name"])
		if name[0].isupper():
			return None
		return reason

	plugins.active().points.subscribe("majuscule", point, check)


@given(parsers.parse("un plugin qui ajoute le menu « {title} » à la barre de menus"))
def menu_plugin(title: str) -> None:
	def menu(data: Mapping[str, Any]) -> QMenu:
		return QMenu(title, data["parent"])

	plugins.active().points.subscribe("outils", "interface.menu", menu)


@given(parsers.parse("un plugin qui ajoute l'entrée « {entry} » au clic droit sur une ligne"))
def context_plugin(recorder: Recorder, entry: str) -> None:
	def add(data: Mapping[str, Any]) -> None:
		action = data["menu"].addAction(entry)
		exported = {"category": data["category"], "identifiers": data["identifiers"]}
		action.triggered.connect(lambda: recorder.received.append(("export", exported)))
		action.triggered.connect(lambda: data["announce"](f"Exporté : {len(data['identifiers'])}"))

	plugins.active().points.subscribe("export", "interface.context_menu", add)


@given(
	parsers.re(
		r"un plugin qui ajoute la colonne « (?P<title>[^»]+) » à la liste des (?P<elements>\w+), (?P<given>«.+»)$"
	),
	target_fixture="column_values",
)
def column_plugin(empty_database: Connection, title: str, elements: str, given: str) -> dict[int, str]:
	"""https://github.com/dascritch/machincast/issues/711 : les valeurs se lisent à chaque lecture de la liste."""
	category, query = LISTED[elements]
	values = {}
	for value, name in re.findall(r"« ([^»]+) » pour « ([^»]+) »", given):
		((identifier,),) = empty_database.execute(query, (name,)).fetchall()
		values[int(str(identifier))] = value

	def columns(data: dict[str, object]) -> list[ListColumn]:
		if data["category"] != category:
			return []
		return [ListColumn(title, lambda _connection: dict(values))]

	plugins.active().points.subscribe("couleur", "interface.list_columns", columns)
	return values


@given(parsers.parse("un plugin qui refuse, à « {point} », le nom que son dépôt lit en base : « {reason} »"))
def refusing_by_repository(point: str, reason: str) -> None:
	"""Son dépôt est une simple fonction, qui lit le nom d'une banque sur la connexion que le cœur lui donne."""

	def names(connection: Connection) -> Callable[[int], str]:
		def name(bank: int) -> str:
			((found,),) = connection.execute("SELECT internal_name FROM banks WHERE id = %s", (bank,)).fetchall()
			return str(found)

		return name

	points = plugins.active().points
	points.repository("lecteur", names)
	points.subscribe("lecteur", point, lambda data: reason.format(nom=data["repository"](data["identifier"])))


@given(parsers.parse("un plugin dont la colonne « {title} » de la liste des banques échoue dans la base"))
def failing_column(title: str) -> None:
	"""Sa seule colonne, sans liste autour, comme le point le permet."""

	def fail(connection: Connection) -> dict[int, str]:
		connection.execute("SELECT 1 FROM table_du_plugin_absente")
		return {}

	plugins.active().points.subscribe("couleur", "interface.list_columns", lambda _data: ListColumn(title, fail))


@given(parsers.re(r"un plugin qui dit la récurrence (?P<given>«.+»)$"))
def recurrence_plugin(empty_database: Connection, given: str) -> None:
	"""https://github.com/dascritch/machincast/issues/661"""
	_category, query = LISTED["événements"]
	notes = {}
	for recurrence, name in re.findall(r"« ([^»]+) » de « ([^»]+) »", given):
		((identifier,),) = empty_database.execute(query, (name,)).fetchall()
		notes[int(str(identifier))] = EventNote(recurrence)
	plugins.active().points.subscribe("rythme", "interface.events_list", lambda _data: notes)


@when(parsers.parse("le plugin donne « {value} » à « {name} »"))
def column_value(empty_database: Connection, column_values: dict[int, str], value: str, name: str) -> None:
	identifier = _bank(empty_database, name)
	assert identifier is not None
	column_values[identifier] = value


@when(parsers.parse("je saisis « {text} » dans la section du plugin « remarque »"))
def enter(interface: Context, text: str) -> None:
	_section(interface).text.setText(text)


@when(parsers.parse("je choisis « {entry} » au clic droit sur la ligne « {name} » de l'onglet « {tab} »"))
def right_click(interface: Context, entry: str, name: str, tab: str) -> None:
	open_tab(interface, tab)
	opened = list_(interface)
	found = opened.model.match(opened.model.index(0, 0), IDENTIFIER + 1, name, -1, Qt.MatchFlag.MatchExactly)
	assert len(found) == 1, name
	menu = opened.line_menu(found[0])
	assert menu is not None
	_trigger(menu, entry)


def _trigger(menu: QMenu, entry: str) -> None:
	(action,) = [action for action in menu.actions() if action.text() == entry]
	action.trigger()


def _bank_line(interface: Context, title: str) -> QTreeWidgetItem:
	(line,) = opened_card(interface).ui.sounds.findItems(title, Qt.MatchFlag.MatchContains, 0)
	return line


@when("je choisis tous les sonores de la banque")
def choose_every_sound(interface: Context) -> None:
	opened_card(interface).ui.sounds.selectAll()


@when(parsers.parse("je ne choisis que le sonore « {title} » de la banque"))
def choose_one_sound(interface: Context, title: str) -> None:
	opened_card(interface).ui.sounds.setCurrentItem(_bank_line(interface, title))


@when(parsers.parse("je choisis « {entry} » au clic droit sur le sonore « {title} » de la banque"))
def right_click_in_bank(interface: Context, entry: str, title: str) -> None:
	card = opened_card(interface)
	assert isinstance(card, BankCard)
	_trigger(card.sound_menu(_bank_line(interface, title)), entry)


@when(parsers.parse("je cherche « {text} » et choisis tous les résultats"))
def search_and_choose(interface: Context, text: str) -> None:
	window(interface)._open_search(text)
	found_in_tab(interface)
	_search(interface).table.selectAll()


def _search(interface: Context) -> SearchScreen:
	opened = window(interface).ui.tabs.currentWidget()
	assert isinstance(opened, SearchScreen)
	return opened


@when(parsers.parse("je choisis « {entry} » au clic droit sur le résultat « {name} »"))
def right_click_in_search(interface: Context, entry: str, name: str) -> None:
	opened = _search(interface)
	names = [shown.found.name for shown in opened.model.rows]
	assert name in names, names
	row = names.index(name)
	place = opened.table.visualRect(opened.model.index(row, 0)).center()
	_trigger(opened.line_menu(place), entry)


@then(parsers.parse("la fiche a la section du plugin « remarque », au-dessus de ses boutons, qui montre « {text} »"))
def section_shown(interface: Context, text: str) -> None:
	card = opened_card(interface)
	section = _section(interface)
	assert section.text.text() == text
	# Au bout de ce qui défile, les boutons restant dessous (https://github.com/dascritch/machincast/issues/978).
	arrangement = card.scrolling.arrangement
	last = arrangement.itemAt(arrangement.count() - 1)
	assert (last is not None) and (last.layout() is card.section_area)
	assert card.section_area.indexOf(section) == 0
	assert not card.scrolling.isAncestorOf(card.button_save)


@then("la fiche n'est pas modifiée")
def unmodified(interface: Context) -> None:
	assert not opened_card(interface).modified


@then("la fiche est modifiée")
def modified(interface: Context) -> None:
	assert opened_card(interface).modified


@then(parsers.parse("la banque « {name} » a pour propriétés « {properties} »"))
def properties_read(empty_database: Connection, name: str, properties: str) -> None:
	found = empty_database.execute("SELECT properties FROM banks WHERE internal_name = %s", (name,)).fetchone()
	assert found is not None
	assert found[0] == json.loads(properties)


@then(parsers.parse("le plugin a été prévenu de « interface.load_bank » pour la banque « {name} »"))
def loaded(empty_database: Connection, recorder: Recorder, name: str) -> None:
	plugins.active().points.close()
	assert recorder.of("interface.load_bank") == [
		{"category": "bank", "identifier": _bank(empty_database, name), "copy": False}
	]


@then(parsers.parse("le plugin a été prévenu de « interface.save_bank » pour la banque « {name} », avec sa ligne"))
def saved(empty_database: Connection, recorder: Recorder, name: str) -> None:
	plugins.active().points.close()
	(data,) = recorder.of("interface.save_bank")
	assert (data["category"], data["identifier"]) == ("bank", _bank(empty_database, name))
	assert (data["row"]["internal_name"], data["row"]["id"]) == (name, data["identifier"])


@when(parsers.parse("je retire le sonore « {title} » de la fiche"))
def remove_sound(interface: Context, empty_database: Connection, title: str) -> None:
	line = empty_database.execute("SELECT id FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line is not None
	opened = opened_card(interface)
	sounds = opened.ui.sounds  # type: ignore[attr-defined]
	for row in range(sounds.topLevelItemCount()):
		if sounds.topLevelItem(row).data(0, SOUND) == line[0]:
			sounds.setCurrentItem(sounds.topLevelItem(row))
	opened.ui.remove_sound.click()  # type: ignore[attr-defined]


@then(parsers.parse("la fiche avertit en haut « {first} », puis « {second} »"))
def warns_twice(interface: Context, first: str, second: str) -> None:
	"""L'avertissement de la fiche, puis celui de la section du plugin, chacun sur sa ligne."""
	opened = opened_card(interface)
	assert isinstance(opened, Card)
	assert opened.warning.isVisibleTo(opened)
	assert opened.warning.text() == f"⚠️ {first}\n⚠️ {second}"


@then(parsers.parse("la fiche signale « {text} »"))
def card_says(interface: Context, text: str) -> None:
	card = opened_card(interface)
	assert isinstance(card, Card)
	assert card.error.text() == text


@then(parsers.parse("la banque « {name} » est toujours en base sous ce nom"))
@then(parsers.parse("la banque « {name} » est en base"))
def in_database(empty_database: Connection, name: str) -> None:
	assert _bank(empty_database, name) is not None


@then(parsers.parse("le plugin a exporté la banque « {name} »"))
def exported(empty_database: Connection, recorder: Recorder, name: str) -> None:
	assert recorder.received == [("export", {"category": "bank", "identifiers": (_bank(empty_database, name),)})]


# ─── Le champ d'un plugin dans la recherche (https://github.com/dascritch/machincast/issues/1099) ───


class Untagged(SearchField):
	"""Une case : les sonores sans aucune étiquette."""

	def __init__(self, parent: QWidget) -> None:
		super().__init__(parent)
		self.box = QCheckBox("sans étiquette", self)
		QVBoxLayout(self).addWidget(self.box)
		self.box.toggled.connect(self.changed)

	def complete(self, criteria: Criteria) -> Criteria:
		if self.box.isChecked():
			return replace(criteria, tagging=Tagging(None))
		return criteria

	def said(self) -> str:
		if self.box.isChecked():
			return self.box.text()
		return ""


@given("un plugin qui ajoute à la recherche le champ « sans étiquette »")
def field_plugin() -> None:
	plugins.active().points.subscribe("cases", SEARCH_FIELDS_POINT, lambda data: Untagged(data["parent"]))


@given(parsers.parse("un plugin qui répond « {answer} » à « {point} »"))
def answering_plugin(answer: str, point: str) -> None:
	plugins.active().points.subscribe("bavard", point, lambda _data: answer)


@given(parsers.parse("le sonore « {title} » porte une étiquette"))
def tagged_sound(empty_database: Connection, title: str) -> None:
	empty_database.execute("INSERT INTO tag_types (name) VALUES ('Ambiance')")
	empty_database.execute("INSERT INTO tags (tag_type_id, name) SELECT id, 'festif' FROM tag_types")
	empty_database.execute(
		"INSERT INTO sound_tags (sound_id, tag_id) SELECT s.id, t.id FROM sounds s CROSS JOIN tags t WHERE s.title = %s",
		(title,),
	)


@when("j'ouvre une recherche")
def open_search(interface: Context) -> None:
	window(interface)._open_search()


def _field(interface: Context) -> Untagged:
	(found,) = _search(interface).fields
	assert isinstance(found, Untagged)
	return found


@when(parsers.re("je (?P<done>coche|décoche) le champ du plugin"))
def tick_field(interface: Context, done: str) -> None:
	_field(interface).box.setChecked(done == "coche")


@when(parsers.parse("je tape « {text} » dans la recherche"))
def type_search(interface: Context, text: str) -> None:
	_search(interface).field.setText(text)


@then("la recherche demande au moins 2 caractères")
def asks_text(interface: Context) -> None:
	assert _search(interface).count.text() == "Tapez au moins 2 caractères."


@then(parsers.parse("la recherche trouve « {name} »"))
def finds(interface: Context, name: str) -> None:
	found_in_tab(interface)
	assert [row.found.name for row in _search(interface).model.rows] == [name]


@then("la recherche ne trouve rien")
def finds_nothing(interface: Context) -> None:
	found_in_tab(interface)
	assert _search(interface).count.text() == "aucun résultat"


@then(parsers.parse("l'onglet s'appelle « {title} »"))
def titled(interface: Context, title: str) -> None:
	tabs = window(interface).ui.tabs
	assert tabs.tabText(tabs.currentIndex()) == title


@then("la recherche n'a que son champ de texte")
def text_only(interface: Context) -> None:
	assert _search(interface).fields == []


@then(parsers.re(r"(?P<count>\d+) onglets? de recherche (est ouvert|sont ouverts)"))
def searches_open(interface: Context, count: str) -> None:
	assert len(window(interface)._screens(SearchScreen)) == int(count)


def _sounds(database: Connection, titles: str) -> tuple[int, ...]:
	found = []
	for title in re.findall(r"« ([^»]+) »", titles):
		((identifier,),) = database.execute("SELECT id FROM sounds WHERE title = %s", (title,)).fetchall()
		found.append(int(str(identifier)))
	return tuple(found)


@then(parsers.re(r"le plugin a (?:aussi )?exporté les? sonores? (?P<titles>«.+»)"))
def exported_sounds(empty_database: Connection, recorder: Recorder, titles: str) -> None:
	point, data = recorder.received[-1]
	assert (point, data["category"]) == ("export", "sound")
	assert sorted(data["identifiers"]) == sorted(_sounds(empty_database, titles))

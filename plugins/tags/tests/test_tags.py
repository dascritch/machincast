"""Scénarios des étiquettes (https://github.com/dascritch/machincast/issues/1096), des règles de leur encart, et de
l'étiquette posée à plusieurs sonores à la fois (https://github.com/dascritch/machincast/issues/1097).

Ceux des règles (tag_rules.feature, selection_rules.feature) se jouent sur des étiquettes en mémoire, sans PostgreSQL. Pour les autres, le sonore
est en base de test, et sa fiche s'y connecte au rôle machincast_interface, jamais à la base de production.
"""

import logging
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import machincast_tags
import psycopg
import pytest
from machincast_tags import file_genres
from machincast_tags.management import TagManager
from machincast_tags.search_field import TagSearchField
from machincast_tags.section import GROUP, TagSection
from machincast_tags.selection import TagDialog, offer
from machincast_tags.tag import Kind, Tag
from machincast_tags.vocabulary_postgres import PostgresVocabulary
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QGroupBox, QLineEdit, QMenu, QToolButton, QTreeWidgetItem, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tag_doubles import InMemoryVocabulary
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast import database, plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface import dialogs, expandable, sections
from machincast.interface.card import Refusal
from machincast.interface.flow import arranged
from machincast.interface.search_repository import Criteria, Tagging
from machincast.interface.sound_card import SoundCard
from machincast.interface.sound_card_ports_postgres import sound_card_ports
from machincast.interface.sound_ports import SoundPorts
from machincast.plugins.manifest import read
from machincast.plugins.points import CORE, Points

scenarios(
	str(PLUGIN / "tests" / "features" / "tags.feature"),
	str(PLUGIN / "tests" / "features" / "tag_rules.feature"),
	str(PLUGIN / "tests" / "features" / "selection_rules.feature"),
	str(PLUGIN / "tests" / "features" / "vocabulary_rules.feature"),
	str(PLUGIN / "tests" / "features" / "search_rules.feature"),
	str(PLUGIN / "tests" / "features" / "genre_rules.feature"),
)

Connection = psycopg.Connection[tuple[object, ...]]
NAME = re.compile(r"« ([^»]*) »")
SOUND, OTHER = 1, 2
CLOCK = FixedClock(datetime(2026, 12, 31, 14, tzinfo=UTC))


@dataclass
class Context:
	stored: InMemoryVocabulary = field(default_factory=InMemoryVocabulary)
	opened: TagSection | None = None
	changes: list[None] = field(default_factory=list)
	sound: int = 0
	"""Le sonore en base."""
	card: SoundCard | None = None
	connection: Connection | None = None
	points: Points = field(default_factory=Points)
	sounds: dict[str, int] = field(default_factory=dict)
	"""L'identifiant des sonores en mémoire, par nom."""
	window: QWidget | None = None
	menu: QMenu | None = None
	manager: TagManager | None = None
	searched: TagSearchField | None = None
	said: list[str] = field(default_factory=list)
	"""Ce que la barre d'état a dit."""
	questions: list[str] = field(default_factory=list)

	@property
	def section(self) -> TagSection:
		assert self.opened is not None
		return self.opened

	@property
	def removal(self) -> QMenu:
		"""Le sous-menu « Retirer une étiquette », tel qu'il s'ouvre."""
		assert self.menu is not None
		(found,) = [action.menu() for action in self.menu.actions() if action.text() == "Retirer une étiquette"]
		assert isinstance(found, QMenu)
		found.aboutToShow.emit()
		return found

	@property
	def dialog(self) -> TagDialog:
		(found,) = self.dialogs()
		return found

	def dialogs(self) -> list[TagDialog]:
		assert self.window is not None
		return [found for found in self.window.findChildren(TagDialog) if found.isVisible()]

	@property
	def sound_card(self) -> SoundCard:
		assert self.card is not None
		return self.card


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.card is not None:
		found.card.close()
	if found.connection is not None:
		found.connection.close()


def _tags(text: str) -> list[Tag]:
	"""« Ambiance : festif », « Genre : polka »."""
	found = []
	for name in NAME.findall(text):
		kind, tag = name.split(" : ")
		found.append(Tag(tag, kind))
	return found


def _shown(section: TagSection) -> list[str]:
	return [pill.toolTip().split("\n")[0] for pill in section.pills.pills if not pill.isHidden()]


def _remover(section: TagSection, text: str) -> QToolButton:
	(found,) = [pill.remover for pill in section.pills.pills if pill.toolTip() == text]
	return found


# ─── En mémoire ────────────────────────────────────────────


@given("les étiquettes en mémoire :")
def stored(context: Context, datatable: list[list[str]]) -> None:
	for kind, name in datatable[1:]:
		context.stored.keep(Tag(name, kind))


@given(parsers.parse("l'étiquette « {tag} » en mémoire"))
def stored_too(context: Context, tag: str) -> None:
	for found in _tags(f"« {tag} »"):
		context.stored.keep(found)


@given(parsers.parse("un sonore qui porte {tags}"))
def tagged(context: Context, tags: str) -> None:
	context.stored.write(SOUND, _tags(tags))


@when("l'encart de ce sonore s'ouvre")
def open_section(context: Context, qtbot: QtBot) -> None:
	_open_section(context, qtbot, SOUND)


@when(parsers.parse("l'encart de « {name} » s'ouvre"))
def open_named_section(context: Context, qtbot: QtBot, name: str) -> None:
	_open_section(context, qtbot, context.sounds[name])


def _open_section(context: Context, qtbot: QtBot, sound: int) -> None:
	context.opened = TagSection(context.stored)
	qtbot.addWidget(context.opened)
	context.opened.changed.connect(lambda: context.changes.append(None))
	context.opened.read(sound)
	context.opened.resize(600, 300)
	context.opened.show()
	with qtbot.waitActive(context.opened):
		context.opened.activateWindow()


@when(parsers.parse("je retire « {tag} »"))
def remove(context: Context, tag: str) -> None:
	_remover(context.section, tag).click()


@when(parsers.parse("j'ajoute une étiquette de {number:d} lettres au type « {kind} »"))
def add_long(context: Context, number: int, kind: str) -> None:
	entry = context.section.entry
	entry.name.setText("m" * number)
	entry.kind.setEditText(kind)
	entry.create_button.click()


@when("la fiche s'enregistre")
def write(context: Context) -> None:
	context.section.write(SOUND)


@when("la fiche s'enregistre pour un autre sonore")
def write_copy(context: Context) -> None:
	context.section.write(OTHER)


def _press(widget: QWidget, text: str) -> None:
	"""Chaque lettre au clavier : QTest.keyClicks arrête le programme sur une lettre accentuée."""
	for letter in text:
		event = QKeyEvent(QEvent.Type.KeyPress, 0, Qt.KeyboardModifier.NoModifier, letter)
		QApplication.sendEvent(widget, event)


def _type(context: Context, text: str) -> None:
	name = context.section.entry.name
	name.clear()
	name.setFocus()
	_press(name, text)


@when(parsers.re(r"je tape « ?(?P<text>[^»]*) »$"))
@when(parsers.re(r"je tape « ?(?P<text>[^»]*) » dans la saisie des étiquettes"))
def type_name(context: Context, text: str) -> None:
	_type(context, text)


@when(parsers.re(r"je tape « ?(?P<text>[^»]*) » puis Entrée"))
def type_and_enter(context: Context, qtbot: QtBot, text: str) -> None:
	_type(context, text)
	qtbot.keyClick(context.section.entry.name, Qt.Key.Key_Return)


def _proposed(context: Context) -> list[str]:
	model = context.section.entry.completer.completionModel()
	return [model.index(row, 0).data() for row in range(model.rowCount())]


@when(parsers.parse("je choisis la proposition « {text} »"))
def choose_proposal(context: Context, qtbot: QtBot, text: str) -> None:
	"""Au clavier, dans la vraie liste : la flèche du bas jusqu'à elle, puis Entrée."""
	name, popup = context.section.entry.name, context.section.entry.completer.popup()
	qtbot.waitUntil(popup.isVisible)
	for _row in range(_proposed(context).index(text) + 1):
		qtbot.keyClick(popup, Qt.Key.Key_Down)
	qtbot.keyClick(popup, Qt.Key.Key_Return)
	qtbot.waitUntil(lambda: (name.text() == "") and (not popup.isVisible()))


@when(parsers.parse("je choisis le type « {kind} »"))
def choose_kind(context: Context, kind: str) -> None:
	combo = context.section.entry.kind
	combo.setCurrentIndex(combo.findText(kind))


def _kind_line(context: Context) -> QLineEdit:
	line = context.section.entry.kind.lineEdit()
	assert line is not None
	return line


@when(parsers.re(r"j'écris le type « (?P<kind>[^»]*) »$"))
def type_kind(context: Context, kind: str) -> None:
	_press(_kind_line(context), kind)


@when(parsers.parse("j'écris le type « {kind} » puis Entrée"))
def write_kind(context: Context, qtbot: QtBot, kind: str) -> None:
	type_kind(context, kind)
	qtbot.keyClick(_kind_line(context), Qt.Key.Key_Return)


@when(parsers.parse("je clique sur « Créer « {name} » »"))
def create(context: Context, name: str) -> None:
	assert context.section.entry.create_button.text() == f"Créer « {name} »"
	context.section.entry.create_button.click()


@then(parsers.parse("il montre {tags}"))
def shows(context: Context, tags: str) -> None:
	assert _shown(context.section) == NAME.findall(tags)


@then("la fiche est modifiée")
def modified(context: Context) -> None:
	assert context.changes != []


@then("la fiche n'est pas modifiée")
def not_modified(context: Context) -> None:
	assert context.changes == []


@then(parsers.re(r"le sonore porte (?:encore )?(?P<tags>« .*)"))
def carries(context: Context, tags: str) -> None:
	assert context.stored.tags_of(SOUND) == _tags(tags)


@then(parsers.parse("cet autre sonore porte {tags}"))
def other_carries(context: Context, tags: str) -> None:
	assert context.stored.tags_of(OTHER) == _tags(tags)


@then(parsers.parse("son titre replié dit « {text} »"))
def summary(context: Context, text: str) -> None:
	assert context.section.group.property(sections.SUMMARY) == text


@then(parsers.parse("aucune pilule ne dépasse {width:d} pixels"))
def narrow(context: Context, width: int) -> None:
	assert max(pill.sizeHint().width() for pill in context.section.pills.pills) <= width


@then("l'infobulle de cette étiquette la dit en entier")
def whole(context: Context) -> None:
	assert f"Ambiance : {'m' * 200}" in _shown(context.section)


@then(parsers.re(r"la saisie propose (?P<labels>« .*)"))
def proposes(context: Context, qtbot: QtBot, labels: str) -> None:
	qtbot.waitUntil(context.section.entry.completer.popup().isVisible)
	assert _proposed(context) == NAME.findall(labels)


@then("la saisie est vide")
def empty(context: Context) -> None:
	assert context.section.entry.name.text() == ""


@then("la saisie ne demande pas de type")
def no_kind(context: Context) -> None:
	assert context.section.entry.new.isHidden()


@then(parsers.parse("la saisie demande un type parmi {kinds}, sans en choisir un"))
def asks_kind(context: Context, kinds: str) -> None:
	entry = context.section.entry
	assert not entry.new.isHidden()
	assert [entry.kind.itemText(rank) for rank in range(entry.kind.count())] == NAME.findall(kinds)
	assert entry.kind.currentText() == ""


@then(parsers.re(r"le bouton « Créer « (?P<name>[^»]*) » » est grisé(, et dit « (?P<reason>.*) »)?$"))
def greyed(context: Context, name: str, reason: str | None) -> None:
	button = context.section.entry.create_button
	assert (button.text(), button.isEnabled()) == (f"Créer « {name} »", False)
	assert button.toolTip() == ((reason) or (""))


@then(parsers.re(r"« (?P<tag>[^»]*) » n'a pas de ×, et dit « (?P<reason>.*) »$"))
def not_removable(context: Context, tag: str, reason: str) -> None:
	(pill,) = [pill for pill in context.section.pills.pills if pill.toolTip() == f"{tag}\n{reason}"]
	assert pill.remover.isHidden()


@then(parsers.parse("les types en mémoire sont {kinds}"))
def stored_kinds(context: Context, kinds: str) -> None:
	assert [kind.name for kind in context.stored.kinds()] == NAME.findall(kinds)


@then(parsers.re(r"la fiche refuse de s'enregistrer : « (?P<text>.*) »$"))
def refused(context: Context, text: str) -> None:
	before = context.stored.tags_of(SOUND)
	with pytest.raises(Refusal, match=re.escape(text)):
		context.section.write(SOUND)
	assert context.stored.tags_of(SOUND) == before


@when(parsers.parse("le sonore reçoit « {tag} » ailleurs"))
def tagged_elsewhere(context: Context, tag: str) -> None:
	(found,) = _tags(f"« {tag} »")
	context.stored.add([SOUND], found)


# ─── Plusieurs sonores à la fois ───────────────────────────


@given("les sonores en mémoire :")
def stored_sounds(context: Context, datatable: list[list[str]]) -> None:
	for rank, (name, tags) in enumerate(datatable[1:], start=1):
		context.sounds[name] = rank
		context.stored.write(rank, _tags(tags))


@given("une base injoignable")
def unreachable(context: Context) -> None:
	context.stored.error = "connexion refusée"


def _right_click(context: Context, qtbot: QtBot, category: str, identifiers: tuple[int, ...]) -> None:
	context.window = QWidget()
	qtbot.addWidget(context.window)
	context.window.show()
	context.menu = QMenu(context.window)
	data = {
		"menu": context.menu,
		"category": category,
		"identifiers": identifiers,
		"clicked": identifiers[0],
		"parent": context.window,
		"announce": context.said.append,
	}
	offer(context.stored.opened, data)


@when(parsers.re(r"je clique droit sur (?P<names>« .*)"))
def right_click(context: Context, qtbot: QtBot, names: str) -> None:
	_right_click(context, qtbot, "sound", tuple(context.sounds[name] for name in NAME.findall(names)))


@when("je clique droit sur une banque")
def right_click_bank(context: Context, qtbot: QtBot) -> None:
	_right_click(context, qtbot, "bank", (1,))


@when("je choisis « Ajouter une étiquette… »")
def ask_tag(context: Context) -> None:
	assert context.menu is not None
	(action,) = [action for action in context.menu.actions() if action.text() == "Ajouter une étiquette…"]
	action.trigger()


@when(parsers.parse("je tape « {text} » puis Entrée dans la fenêtre"))
def enter_in_dialog(context: Context, qtbot: QtBot, text: str) -> None:
	name = context.dialog.entry.name
	_press(name, text)
	qtbot.keyClick(name, Qt.Key.Key_Return)


@when(parsers.parse("je tape « {text} » puis le type « {kind} » dans la fenêtre"))
def enter_new_in_dialog(context: Context, qtbot: QtBot, text: str, kind: str) -> None:
	entry = context.dialog.entry
	_press(entry.name, text)
	line = entry.kind.lineEdit()
	assert line is not None
	_press(line, kind)
	qtbot.keyClick(line, Qt.Key.Key_Return)


@when("je clique sur « Ne pas ajouter d'étiquette »")
def give_up(context: Context) -> None:
	assert context.dialog.cancel.text() == "Ne pas ajouter d'étiquette"
	context.dialog.cancel.click()


@when(parsers.re(r"j'y choisis « (?P<text>[^»]*) »(?P<answer>, et confirme|, sans confirmer|)$"))
def choose_removal(context: Context, monkeypatch: pytest.MonkeyPatch, text: str, answer: str) -> None:
	def confirm(_parent: QWidget, _title: str, question: str, cancel: str) -> bool:
		assert cancel == "Garder l'étiquette"
		context.questions.append(question)
		return answer == ", et confirme"

	monkeypatch.setattr(dialogs, "confirm_action", confirm)
	(action,) = [action for action in context.removal.actions() if action.text() == text]
	action.trigger()
	assert (answer == "") is (context.questions == [])


@then("le menu est vide")
def empty_menu(context: Context) -> None:
	assert context.menu is not None
	assert context.menu.actions() == []


@then("la fenêtre est fermée")
@then("aucune fenêtre ne s'ouvre")
def no_dialog(context: Context) -> None:
	assert context.dialogs() == []


@then(parsers.re(r"« (?P<tag>[^»]*) » est sur (?P<names>« .*)"))
def carried_by(context: Context, tag: str, names: str) -> None:
	assert _carriers(context, tag) == NAME.findall(names)


@then(parsers.parse("« {tag} » n'est sur aucun sonore"))
def carried_by_none(context: Context, tag: str) -> None:
	assert _carriers(context, tag) == []


def _carriers(context: Context, tag: str) -> list[str]:
	(wanted,) = _tags(f"« {tag} »")
	return [name for name, sound in context.sounds.items() if wanted in context.stored.tags_of(sound)]


@then(parsers.re(r"« Retirer une étiquette » propose (?P<texts>« .*)"))
def removal_offers(context: Context, texts: str) -> None:
	assert [action.text() for action in context.removal.actions()] == NAME.findall(texts)


@then("« Retirer une étiquette » dit « aucune étiquette », grisé")
def removal_empty(context: Context) -> None:
	assert [(action.text(), action.isEnabled()) for action in context.removal.actions()] == [
		("aucune étiquette", False)
	]


@then(parsers.re(r"la question est « (?P<text>.*) »$"))
def asked(context: Context, text: str) -> None:
	assert context.questions == [text]


@then(parsers.re(r"la barre d'état dit « (?P<text>.*) »$"))
def said(context: Context, text: str) -> None:
	assert context.said[-1] == text


@then("la barre d'état ne dit rien")
def said_nothing(context: Context) -> None:
	assert context.said == []


# ─── Les types et les étiquettes (https://github.com/dascritch/machincast/issues/1098) ───


@given(parsers.parse("le type « {kind} » n'accepte qu'une étiquette"))
def single_kind(context: Context, kind: str) -> None:
	context.stored.add_kind(Kind(kind, single=True))


@given(parsers.parse("le type « {kind} » est réservé au plugin « {plugin} »"))
def owned_kind(context: Context, kind: str, plugin: str) -> None:
	context.stored.add_kind(Kind(kind, owner=plugin))


@when("j'ouvre la fenêtre des étiquettes")
def open_manager(context: Context, qtbot: QtBot) -> None:
	context.manager = TagManager(context.stored.opened)
	qtbot.addWidget(context.manager)
	context.manager.show()


def _manager(context: Context) -> TagManager:
	assert context.manager is not None
	return context.manager


def _row(context: Context, name: str) -> QTreeWidgetItem:
	(found,) = [item for item in _manager(context)._items() if item.text(0) == name]
	return found


def _answer(context: Context, monkeypatch: pytest.MonkeyPatch, answer: str) -> None:
	"""La réponse à la question, et le bouton qui y renonce, qui dit ce qu'il garde."""

	def confirm(_parent: QWidget, _title: str, question: str, cancel: str) -> bool:
		assert cancel in {"Garder les deux étiquettes", "Garder l'étiquette"}
		context.questions.append(question)
		return answer == ", et confirme"

	monkeypatch.setattr(dialogs, "confirm_action", confirm)


@when(
	parsers.re(
		r"je renomme « [^:»]* : (?P<old>[^»]*) » en « ?(?P<new>[^»]*) »(?P<answer>, et confirme|, sans confirmer|)$"
	)
)
@when(parsers.re(r"je renomme le type « (?P<old>[^»]*) » en « (?P<new>[^»]*) »(?P<answer>)$"))
def rename(context: Context, monkeypatch: pytest.MonkeyPatch, old: str, new: str, answer: str) -> None:
	_answer(context, monkeypatch, answer)
	_row(context, old).setText(0, new)
	QApplication.processEvents()


@when(parsers.re(r"je supprime « [^:»]* : (?P<name>[^»]*) »(?P<answer>, et confirme|)$"))
@when(parsers.re(r"je supprime le type « (?P<name>[^»]*) »(?P<answer>)$"))
def delete(context: Context, monkeypatch: pytest.MonkeyPatch, name: str, answer: str) -> None:
	_answer(context, monkeypatch, answer)
	manager = _manager(context)
	manager.tree.setCurrentItem(_row(context, name))
	assert manager.delete_button.isEnabled()
	manager.delete_button.click()


@when(parsers.parse("je coche « une seule par sonore » pour « {kind} »"))
def tick_single(context: Context, kind: str) -> None:
	_row(context, kind).setCheckState(2, Qt.CheckState.Checked)
	QApplication.processEvents()


@then("elle montre :")
def listed(context: Context, datatable: list[list[str]]) -> None:
	shown = []
	for item in _manager(context)._items():
		dash = {True: "", False: "— "}[item.parent() is None]
		shown.append([dash + item.text(0), item.text(1)])
	assert shown == datatable[1:]


@then(parsers.re(r"la fenêtre dit « (?P<text>.*) »$"))
def manager_says(context: Context, text: str) -> None:
	if context.manager is None:
		assert context.dialog.reach.text() == text
		return
	assert context.manager.message.text() == text


@then(parsers.parse("la fenêtre montre encore « {name} »"))
def still_listed(context: Context, name: str) -> None:
	assert _row(context, name).text(0) == name


@then("aucune question n'est posée")
def no_question(context: Context) -> None:
	assert context.questions == []


@then(parsers.parse("« {tag} » n'existe plus"))
def gone(context: Context, tag: str) -> None:
	assert _tags(f"« {tag} »")[0] not in context.stored.tags()


@then(parsers.parse("le type « {kind} » ne peut pas se supprimer"))
def kind_kept(context: Context, kind: str) -> None:
	manager = _manager(context)
	manager.tree.setCurrentItem(_row(context, kind))
	assert not manager.delete_button.isEnabled()
	assert manager.delete_button.toolTip() == "Un type se supprime une fois ses étiquettes supprimées"


@then(parsers.parse("le type « {kind} » n'accepte qu'une étiquette par sonore"))
def kind_single(context: Context, kind: str) -> None:
	assert Kind(kind, single=True) in context.stored.kinds()
	assert _row(context, kind).checkState(2) == Qt.CheckState.Checked


@then(parsers.parse("la case de « {kind} » n'est pas cochée"))
def not_ticked(context: Context, kind: str) -> None:
	assert _row(context, kind).checkState(2) == Qt.CheckState.Unchecked


@then(parsers.re(r"la ligne « (?P<name>[^»]*) » est grisée, et dit « (?P<reason>.*) »$"))
def row_greyed(context: Context, name: str, reason: str) -> None:
	row = _row(context, name)
	assert (row.flags(), row.toolTip(0)) == (Qt.ItemFlag.NoItemFlags, reason)


# ─── Le genre des fichiers (https://github.com/dascritch/machincast/issues/1100) ───


@given("l'option du genre des fichiers, cochée")
def genres_followed(context: Context) -> None:
	context.stored.tag_file_genres(on=True)


@when(parsers.re(r"je (?P<action>coche|décoche) la case du genre des fichiers$"))
def tick_genres(context: Context, action: str) -> None:
	box = _manager(context).genres
	assert box.isChecked() == (action == "décoche")
	box.click()


@then(parsers.re(r"la case du genre des fichiers (?P<ticked>est|n'est pas) cochée$"))
def genres_ticked(context: Context, ticked: str) -> None:
	assert _manager(context).genres.isChecked() == (ticked == "est")


def _read(context: Context, name: str, metadata: dict[str, object]) -> None:
	"""Ce que Machin indexer notifie aux plugins une fois le fichier lu."""
	data = {"sound": context.sounds[name], "location": f"/sons/{name}.flac", "metadata": metadata}
	file_genres.detailed(context.stored.opened, data)


@given(parsers.parse("Machin indexer a lu « {name} », de genre « {genre} »"))
@when(parsers.parse("Machin indexer lit « {name} », de genre « {genre} »"))
def file_read(context: Context, name: str, genre: str) -> None:
	_read(context, name, {"genre": genre, "year": 1867})


@when(parsers.parse("Machin indexer lit « {name} », sans genre"))
def file_without_genre(context: Context, name: str) -> None:
	_read(context, name, {"year": 1867})


@when(parsers.parse("Machin indexer lit « {name} », d'un genre de {number:d} lettres"))
def file_long_genre(context: Context, name: str, number: int) -> None:
	_read(context, name, {"genre": "a" * number})


@given(parsers.parse("« {name} » reçoit « {tag} »"))
def receives(context: Context, name: str, tag: str) -> None:
	context.stored.add([context.sounds[name]], _tags(f"« {tag} »")[0])


@when(parsers.parse("l'étiquette « {tag} » est retirée de « {name} »"))
def taken_off(context: Context, name: str, tag: str) -> None:
	assert context.stored.remove([context.sounds[name]], _tags(f"« {tag} »")[0]) == 1


@then(parsers.re(r"« (?P<name>[^»:]*) » porte (?P<tags>« .*)"))
def named_carries(context: Context, name: str, tags: str) -> None:
	assert context.stored.tags_of(context.sounds[name]) == _tags(tags)


@then(parsers.parse("« {name} » porte une étiquette de {number:d} lettres"))
def carries_long(context: Context, name: str, number: int) -> None:
	assert number in [len(tag.name) for tag in context.stored.tags_of(context.sounds[name])]


@then(parsers.parse("le journal dit « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert [(record.levelno, record.getMessage()) for record in caplog.records] == [(logging.ERROR, text)]


# ─── La recherche (https://github.com/dascritch/machincast/issues/1099) ───


@when("le champ de la recherche s'ouvre")
def open_field(context: Context, qtbot: QtBot) -> None:
	context.searched = TagSearchField(context.stored.opened)
	qtbot.addWidget(context.searched)
	context.searched.changed.connect(lambda: context.changes.append(None))


def _searched(context: Context) -> TagSearchField:
	assert context.searched is not None
	return context.searched


@when(parsers.parse("j'y cherche « {text} »"))
def search_tag(context: Context, text: str) -> None:
	choice = _searched(context).choice
	choice.setCurrentIndex(choice.findText(text))


@when(parsers.parse("« {tag} » est renommée « {name} » ailleurs, et l'onglet revient au premier plan"))
def renamed_elsewhere(context: Context, tag: str, name: str) -> None:
	context.stored.rename(_tags(f"« {tag} »")[0], name)
	_searched(context).reread()


@when(parsers.parse("« {tag} » est supprimée ailleurs, et l'onglet revient au premier plan"))
def deleted_elsewhere(context: Context, tag: str) -> None:
	context.stored.delete(_tags(f"« {tag} »")[0])
	_searched(context).reread()


@when("la base devient injoignable, et l'onglet revient au premier plan")
def field_unreachable(context: Context) -> None:
	context.stored.error = "connexion refusée"
	_searched(context).reread()


@then(parsers.re(r"il propose (?P<texts>« .*)"))
def field_offers(context: Context, texts: str) -> None:
	choice = _searched(context).choice
	assert [choice.itemText(rank) for rank in range(choice.count())] == NAME.findall(texts)


@then("il ne restreint pas la recherche, et le titre n'en dit rien")
def field_unset(context: Context) -> None:
	assert _searched(context).complete(Criteria("valse")) == Criteria("valse")
	assert _searched(context).said() == ""


@then(parsers.parse("la recherche se refait, pour les sonores qui portent « {tag} »"))
def field_set(context: Context, tag: str) -> None:
	(wanted,) = [known for known in context.stored.tags() if known == _tags(f"« {tag} »")[0]]
	assert _searched(context).complete(Criteria("valse")) == Criteria("valse", tagging=Tagging(wanted.identifier))
	assert context.changes == [None]


@then("la recherche se refait, pour les sonores qui n'en portent aucune")
def field_untagged(context: Context) -> None:
	assert _searched(context).complete(Criteria()) == Criteria(tagging=Tagging(None))
	assert context.changes == [None]


@then(parsers.parse("le titre dit « {text} »"))
def field_said(context: Context, text: str) -> None:
	assert _searched(context).said() == text


# ─── La disposition des pilules ────────────────────────────


@pytest.mark.parametrize(
	("width", "places", "height"),
	[
		(300, [(0, 0), (105, 0), (210, 0)], 20),
		(299, [(0, 0), (105, 0), (0, 25)], 45),
		(10, [(0, 0), (0, 25), (0, 50)], 70),
	],
)
def test_les_pilules_passent_a_la_ligne(width: int, places: list[tuple[int, int]], height: int) -> None:
	sizes = [QSize(100, 20), QSize(100, 20), QSize(90, 20)]

	found, total = arranged(QRect(0, 0, width, 0), sizes, spacing=5)

	assert ([(place.x(), place.y()) for place in found], total) == (places, height)


# ─── En base ───────────────────────────────────────────────


@given("un sonore en base")
def stored_sound(context: Context, empty_database: Connection) -> None:
	row = empty_database.execute(
		"INSERT INTO sounds (type, location, title, state) VALUES ('file', '/sons/valse.flac', 'Valse', 'active')"
		" RETURNING id"
	).fetchone()
	assert row is not None
	context.sound = int(str(row[0]))


def _plugin(executable: str, points: Points) -> plugins.Plugin:
	binary = plugins.Context("0.9", executable, configuration_test(), {}, {}, plugins.Live())
	return plugins.Plugin(read(PLUGIN), PLUGIN, binary, points)


@pytest.fixture
def test_database(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les connexions du plugin vont à la base de test, au rôle demandé : jamais à la base de production."""

	def opened(_socket: object, _database: object, role: Role) -> Connection:
		return open_connection(*sample_database_parameters(), role)

	monkeypatch.setattr(database, "open_connection", opened)


@given(parsers.parse("le plugin des étiquettes, chargé dans Machin {name}"))
def loaded(name: str, test_database: None) -> None:
	machincast_tags.register(_plugin(f"Machin_{name}", plugins.active().points))


@given("l'option du genre des fichiers, cochée en base")
def genres_followed_in_base() -> None:
	with open_connection(*sample_database_parameters(), Role.INTERFACE) as connection:
		PostgresVocabulary(connection).tag_file_genres(on=True)


@when(parsers.parse("Machin indexer dit avoir lu ce fichier, de genre « {genre} »"))
def stored_file_read(context: Context, genre: str) -> None:
	plugins.active().points.collect("indexer.sound_detailed", {"sound": context.sound, "metadata": {"genre": genre}})


@given(parsers.parse("le sonore porte « {tag} », et il est supprimé"))
def tagged_and_deleted(context: Context, empty_database: Connection, tag: str) -> None:
	((name, kind),) = [(found.name, found.kind) for found in _tags(f"« {tag} »")]
	empty_database.execute("INSERT INTO tag_types (name) VALUES (%s)", (kind,))
	empty_database.execute("INSERT INTO tags (name, tag_type_id) SELECT %s, id FROM tag_types", (name,))
	empty_database.execute("INSERT INTO sound_tags (sound_id, tag_id) SELECT %s, id FROM tags", (context.sound,))
	empty_database.execute("UPDATE sounds SET deleted_at = now() WHERE id = %s", (context.sound,))


@when(parsers.parse("le plugin s'enregistre dans « {executable} »"))
def registers(context: Context, executable: str) -> None:
	machincast_tags.register(_plugin(executable, context.points))


@when("j'ouvre sa fiche")
def open_card(sound_ports: SoundPorts, context: Context, qtbot: QtBot) -> None:
	context.connection = open_connection(*sample_database_parameters(), Role.INTERFACE)
	context.card = SoundCard(sound_card_ports(context.connection, sound_ports), context.sound, CLOCK)
	qtbot.addWidget(context.card)
	context.card.load()
	context.card.show()
	qtbot.waitExposed(context.card)
	context.opened = context.card.findChild(TagSection)


@when(parsers.parse("j'ajoute la nouvelle étiquette « {name} », de type « {kind} »"))
def add_new(context: Context, qtbot: QtBot, name: str, kind: str) -> None:
	_type(context, name)
	write_kind(context, qtbot, kind)


@when("j'enregistre la fiche")
def save_card(context: Context) -> None:
	assert context.sound_card.save(), context.sound_card.error.text()


@when("j'annule les modifications de la fiche")
def cancel_card(context: Context) -> None:
	context.sound_card.button_cancel.click()


@when("la fiche se relit, puis le sonore est restauré")
def reread_and_restored(context: Context, empty_database: Connection) -> None:
	"""Entre-temps, une autre fiche a retiré son étiquette au sonore."""
	empty_database.execute("DELETE FROM sound_tags")
	context.sound_card.load()
	empty_database.execute("UPDATE sounds SET deleted_at = NULL WHERE id = %s", (context.sound,))
	empty_database.execute("INSERT INTO sound_tags (sound_id, tag_id) SELECT %s, id FROM tags", (context.sound,))
	context.sound_card.load()


@then("elle n'a pas d'encart « Étiquettes »")
def no_group(context: Context) -> None:
	assert context.sound_card.findChild(QGroupBox, GROUP) is None


@then(parsers.parse("il s'abonne à {points}"))
def subscribed(context: Context, points: str) -> None:
	assert {point for point in CORE if context.points.subscribers(point) != []} == set(NAME.findall(points))


@then("l'encart « Étiquettes » est déplié, sous l'encart « Métadonnées »")
def placed(context: Context) -> None:
	column = context.sound_card.ui.left_column
	group = context.section.group
	assert column.indexOf(group) == column.indexOf(context.sound_card.ui.metadata_group) + 1
	assert not expandable.is_collapsed(group)


@then(parsers.parse("le sonore porte en base « {tag} »"))
def carries_in_database(context: Context, empty_database: Connection, tag: str) -> None:
	rows = empty_database.execute(
		"SELECT t.name, k.name FROM sound_tags s JOIN tags t ON t.id = s.tag_id"
		" JOIN tag_types k ON k.id = t.tag_type_id WHERE s.sound_id = %s",
		(context.sound,),
	).fetchall()
	assert [Tag(str(name), str(kind)) for name, kind in rows] == _tags(f"« {tag} »")


@then("la base n'a ni étiquette, ni type")
def nothing(empty_database: Connection) -> None:
	row = empty_database.execute(
		"SELECT (SELECT count(*) FROM sound_tags), (SELECT count(*) FROM tags), (SELECT count(*) FROM tag_types)"
	).fetchone()
	assert row == (0, 0, 0)


@then("l'encart « Étiquettes » n'en montre aucune")
def shows_none(context: Context) -> None:
	assert _shown(context.section) == []


@then(parsers.parse("l'encart « Étiquettes » montre « {tag} »"))
def shows_one(context: Context, tag: str) -> None:
	assert _shown(context.section) == [tag]


@then(parsers.parse("la fiche ne s'enregistre pas, et dit « {text} »"))
def not_saved(context: Context, text: str) -> None:
	assert not context.sound_card.save()
	assert text in context.sound_card.error.text()


def _answering(context: Context) -> list[bool]:
	section = context.section
	fields: list[QWidget] = [section.entry.name, _remover(section, "Ambiance : festif")]
	return [widget.isEnabledTo(context.sound_card) for widget in fields]


@then("ni la saisie, ni le retrait d'une étiquette ne répondent")
def frozen(context: Context) -> None:
	assert _answering(context) == [False, False]


@then("la saisie et le retrait d'une étiquette répondent")
def thawed(context: Context) -> None:
	assert _answering(context) == [True, True]

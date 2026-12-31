"""Scénarios des étiquettes (https://github.com/dascritch/machincast/issues/1096), et des règles de leur encart.

Ceux des règles (tag_rules.feature) se jouent sur des étiquettes en mémoire, sans PostgreSQL. Pour les autres, le sonore
est en base de test, et sa fiche s'y connecte au rôle machincast_interface, jamais à la base de production.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime

import machincast_tags
import psycopg
import pytest
from machincast_tags.flow import arranged
from machincast_tags.section import GROUP, TagSection
from machincast_tags.tag import Tag
from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QApplication, QGroupBox, QToolButton, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tag_doubles import InMemorySoundTags
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast import plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface import expandable, sections
from machincast.interface.card import Refusal
from machincast.interface.sound_card import SoundCard
from machincast.interface.sound_card_ports_postgres import sound_card_ports
from machincast.interface.sound_ports import SoundPorts
from machincast.plugins.manifest import read
from machincast.plugins.points import CORE, Points

scenarios(
	str(PLUGIN / "tests" / "features" / "tags.feature"),
	str(PLUGIN / "tests" / "features" / "tag_rules.feature"),
)

Connection = psycopg.Connection[tuple[object, ...]]
NAME = re.compile(r"« ([^»]*) »")
SOUND, OTHER = 1, 2
CLOCK = FixedClock(datetime(2026, 12, 31, 14, tzinfo=UTC))


@dataclass
class Context:
	stored: InMemorySoundTags = field(default_factory=InMemorySoundTags)
	opened: TagSection | None = None
	changes: list[None] = field(default_factory=list)
	sound: int = 0
	"""Le sonore en base."""
	card: SoundCard | None = None
	connection: Connection | None = None
	points: Points = field(default_factory=Points)

	@property
	def section(self) -> TagSection:
		assert self.opened is not None
		return self.opened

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
	return [pill.toolTip() for pill in section.pills.pills if not pill.isHidden()]


def _remover(section: TagSection, text: str) -> QToolButton:
	(found,) = [pill.remover for pill in section.pills.pills if pill.toolTip() == text]
	return found


# ─── En mémoire ────────────────────────────────────────────


@given("les étiquettes en mémoire :")
def stored(context: Context, datatable: list[list[str]]) -> None:
	for kind, name in datatable[1:]:
		context.stored.add(Tag(name, kind))


@given(parsers.parse("l'étiquette « {tag} » en mémoire"))
def stored_too(context: Context, tag: str) -> None:
	for found in _tags(f"« {tag} »"):
		context.stored.add(found)


@given(parsers.parse("un sonore qui porte {tags}"))
def tagged(context: Context, tags: str) -> None:
	context.stored.write(SOUND, _tags(tags))


@when("l'encart de ce sonore s'ouvre")
def open_section(context: Context, qtbot: QtBot) -> None:
	context.opened = TagSection(context.stored)
	qtbot.addWidget(context.opened)
	context.opened.changed.connect(lambda: context.changes.append(None))
	context.opened.read(SOUND)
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


@when(parsers.parse("j'écris le type « {kind} » puis Entrée"))
def write_kind(context: Context, qtbot: QtBot, kind: str) -> None:
	line = context.section.entry.kind.lineEdit()
	assert line is not None
	_press(line, kind)
	qtbot.keyClick(line, Qt.Key.Key_Return)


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


@then(parsers.parse("le bouton « Créer « {name} » » est grisé"))
def greyed(context: Context, name: str) -> None:
	button = context.section.entry.create_button
	assert (button.text(), button.isEnabled()) == (f"Créer « {name} »", False)


@then(parsers.parse("les types en mémoire sont {kinds}"))
def stored_kinds(context: Context, kinds: str) -> None:
	assert context.stored.kinds() == NAME.findall(kinds)


@then(parsers.re(r"la fiche refuse de s'enregistrer : « (?P<text>.*) »$"))
def refused(context: Context, text: str) -> None:
	before = context.stored.tags_of(SOUND)
	with pytest.raises(Refusal, match=re.escape(text)):
		context.section.write(SOUND)
	assert context.stored.tags_of(SOUND) == before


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


@given("le plugin des étiquettes, chargé dans Machin interface")
def loaded() -> None:
	machincast_tags.register(_plugin("Machin_interface", plugins.active().points))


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
	assert [point for point in CORE if context.points.subscribers(point) != []] == NAME.findall(points)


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

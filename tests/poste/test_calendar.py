"""Scénarios du calendrier de la grille (https://github.com/dascritch/machincast/issues/36,
https://github.com/dascritch/machincast/issues/118).

Les étapes de la fenêtre, de ses menus et de ses onglets sont dans tests/interface_steps.py. Le calendrier se montre
dans une fenêtre visible, hors écran, à une taille fixe : ses blocs y ont une place, où les étapes cliquent et
survolent.
"""

import re
import uuid
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta

import pytest
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QColor, QHelpEvent, QWheelEvent
from PySide6.QtWidgets import QApplication, QCheckBox, QComboBox, QMenu, QPushButton, QToolTip, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.i18n import _
from machincast.interface import dialogs
from machincast.interface.calendar import GAP, Block, Calendar, Strip, day_label, grid_day, opening
from machincast.interface.event_card import EventCard
from machincast.shared import week
from tests.interface_steps import NAME, Connection, Context, identifier, window

scenarios("calendar.feature")

SIZE = (1400, 900)
"""Taille de la fenêtre pendant les scénarios du calendrier."""
DELETED = "(supprimé)"
"""Un passage dont l'événement a été supprimé : son event_id est vide."""


def calendar(interface: Context) -> Calendar:
	"""Le calendrier ouvert, dans une fenêtre montrée à sa taille, ses blocs placés."""
	main = window(interface)
	if not main.isVisible():
		main.resize(*SIZE)
		main.show()
	QApplication.processEvents()
	opened = main.ui.tabs.currentWidget()
	assert isinstance(opened, Calendar), opened
	return opened


def named_day(view: Calendar, label: str) -> date:
	days = {}
	for day in view.days():
		days[view.day_caption(day)] = day
	assert label in days, list(days)
	return days[label]


def schedule(day: date, moment: datetime) -> str:
	"""« 07:00 », ou « 24:00 » pour la fin d'un jour qui finit à minuit."""
	if (moment == datetime.combine(day + timedelta(days=1), datetime.min.time())) and (week.day_start() == 0):
		return "24:00"
	return f"{moment:%H:%M}"


def table(datatable: list[list[str]]) -> list[list[str]]:
	table = []
	for row in datatable[1:]:
		value_list = []
		for value in row:
			value_list.append(value.strip())
		table.append(value_list)
	return table


def named_block(view: Calendar, name: str, label: str, whole_day: bool = False) -> Block:
	day = named_day(view, label)
	blocks = view.blocks()
	if whole_day:
		blocks = view.whole_day()
	found_list = []
	for block in blocks:
		if (block.day == day) and (block.event.name == name):
			found_list.append(block)
	assert len(found_list) == 1, found_list
	return found_list[0]


def named_strip(view: Calendar, name: str, start: str, label: str) -> Strip:
	day = named_day(view, label)
	found_list = []
	for b in view.strips():
		if (b.day == day) and (b.name == name) and (schedule(day, b.start) == start):
			found_list.append(b)
	assert len(found_list) == 1, view.strips()
	return found_list[0]


def tooltip(widget: QWidget, point: QPointF) -> str:
	"""Ce que montre le survol du point : l'infobulle que le widget affiche à l'événement ToolTip de Qt."""
	QToolTip.hideText()
	position = point.toPoint()
	hover = QHelpEvent(QEvent.Type.ToolTip, position, widget.mapToGlobal(position))
	QApplication.sendEvent(widget, hover)
	text = QToolTip.text()
	QToolTip.hideText()
	return text


def button(view: Calendar, text: str) -> QPushButton:
	buttons = []
	for b in view.findChildren(QPushButton):
		if b.text() == text:
			buttons.append(b)
	texts = []
	for b in view.findChildren(QPushButton):
		texts.append(b.text())
	assert len(buttons) == 1, texts
	return buttons[0]


def box(view: Calendar, text: str) -> QCheckBox:
	boxes = []
	for c in view.findChildren(QCheckBox):
		if c.text() == text:
			boxes.append(c)
	assert len(boxes) == 1, text
	return boxes[0]


# ─── Étant donné ───────────────────────────────────────────


@given("les passages de l'airplay :")
def plays(empty_database: Connection, datatable: list[list[str]]) -> None:
	"""Une ligne de début, et une de fin quand le passage est terminé ; « (supprimé) » : sans événement."""

	def insert_play(end, name, start) -> None:
		event = None
		if name != DELETED:
			event = identifier(empty_database, "events", "internal_name", name)
		play = uuid.uuid4()
		departure = datetime.fromisoformat(start).astimezone()
		empty_database.execute(
			"INSERT INTO airplay (play_id, started_at, event_id) VALUES (%s, %s, %s)",
			(play, departure, event),
		)
		if end == "":
			return
		arrival = datetime.fromisoformat(end).astimezone()
		empty_database.execute(
			"UPDATE airplay SET ended_at = %s, played_duration = %s, without_incident = true WHERE play_id = %s",
			(arrival, arrival - departure, play),
		)

	for name, start, end in table(datatable):
		insert_play(end, name, start)


@given(parsers.parse("l'événement « {name} » supprimé le « {moment} »"))
def deleted_event(empty_database: Connection, name: str, moment: str) -> None:
	empty_database.execute(
		"UPDATE events SET deleted_at = %s WHERE internal_name = %s",
		(datetime.fromisoformat(moment).astimezone(), name),
	)


@given(parsers.parse("je choisirai le jour « {day} » jusqu'où sauter"))
def chosen_day(interface: Context, day: str) -> None:
	interface.chosen_days.append(date.fromisoformat(day))


@given("j'annulerai le choix du jour jusqu'où sauter")
def abandoned_day(interface: Context) -> None:
	interface.chosen_days.append(None)


@dataclass
class Moments:
	"""Le choix d'un moment (https://github.com/dascritch/machincast/issues/631) : ce qu'il donnera, dans l'ordre, et
	ce qu'il a proposé, son texte, le moment proposé et le minimum."""

	chosen: list[datetime | None] = field(default_factory=list)
	shown: list[tuple[str, datetime, datetime]] = field(default_factory=list)


@pytest.fixture
def moments(monkeypatch: pytest.MonkeyPatch) -> Moments:
	found = Moments()

	def moment(
		_parent: QWidget, _title: str, text: str, proposed: datetime, minimum: datetime, **_keywords: object
	) -> datetime | None:
		found.shown.append((text, proposed, minimum))
		return found.chosen.pop(0)

	monkeypatch.setattr(dialogs, "choose_moment", moment)
	return found


@given(parsers.parse("je choisirai le moment « {moment} » où décaler la session"))
def chosen_moment(moments: Moments, moment: str) -> None:
	moments.chosen.append(datetime.fromisoformat(moment))


@given("j'annulerai le choix du moment où décaler la session")
def abandoned_moment(moments: Moments) -> None:
	moments.chosen.append(None)


@given(parsers.parse("l'événement « {name} » joue la séquence « {sequence} »"))
def event_with_sequence(empty_database: Connection, name: str, sequence: str) -> None:
	created = empty_database.execute(
		"INSERT INTO sequences (internal_name) VALUES (%s) RETURNING id", (sequence,)
	).fetchone()
	assert created is not None
	empty_database.execute(
		"INSERT INTO event_items (event_id, position, sequence_id)"
		" SELECT id, 1, %s FROM events WHERE internal_name = %s",
		(created[0], name),
	)


@given(parsers.parse("je répondrai « {response} » à la question de création"))
def creation_response(interface: Context, response: str) -> None:
	interface.creation = response == "Créer"


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.re(r"je (?P<action>coche|décoche) la case « (?P<text>[^»]+) » du calendrier"))
def tick(interface: Context, qtbot: QtBot, action: str, text: str) -> None:
	ticked = box(calendar(interface), text)
	assert ticked.isChecked() == (action == "décoche")
	qtbot.mouseClick(ticked, Qt.MouseButton.LeftButton, pos=QPoint(2, ticked.height() // 2))
	assert ticked.isChecked() == (action == "coche")


@when(parsers.re(r"je clique (?:(?P<times>\d+) fois )?sur « (?P<text>[^»]+) » du calendrier"))
def click_on(interface: Context, qtbot: QtBot, times: str | None, text: str) -> None:
	for _click in range(int((times) or ("1"))):
		qtbot.mouseClick(button(calendar(interface), text), Qt.MouseButton.LeftButton)


@when(parsers.parse("je double-clique sur le bloc « {name} » du {day}"))
def block_click_double(interface: Context, qtbot: QtBot, name: str, day: str) -> None:
	view = calendar(interface)
	centre = view.grid.rectangle(named_block(view, name, day)).center().toPoint()
	qtbot.mouseDClick(view.grid, Qt.MouseButton.LeftButton, pos=centre)


@when(parsers.parse("je double-clique sur la bande d'airplay « {name} » de {start} du {day}"))
def strip_click_double(interface: Context, qtbot: QtBot, name: str, start: str, day: str) -> None:
	view = calendar(interface)
	centre = view.grid.rectangle(named_strip(view, name, start, day)).center().toPoint()
	qtbot.mouseDClick(view.grid, Qt.MouseButton.LeftButton, pos=centre)


@when(parsers.re(r"je clique dans le calendrier le (?P<day>\w+ \d+(?:er)?) à (?P<hour>\d\d:\d\d)"))
def click_to(interface: Context, qtbot: QtBot, day: str, hour: str) -> None:
	view = calendar(interface)
	moment = datetime.combine(named_day(view, day), time.fromisoformat(hour))
	qtbot.mouseClick(view.grid, Qt.MouseButton.LeftButton, pos=view.grid.point(moment).toPoint())


@when(parsers.parse("l'événement « {name} » est effacé de la base"))
def erase_event(empty_database: Connection, name: str) -> None:
	empty_database.execute("DELETE FROM events WHERE internal_name = %s", (name,))


def block_menu(view: Calendar, name: str, label: str, whole_day: bool) -> QMenu | None:
	"""Le menu du clic droit au milieu du bloc."""
	block = named_block(view, name, label, whole_day)
	if whole_day:
		return view.header.menu_in(view.header.rectangle(block).center())
	return view.grid.menu_in(view.grid.rectangle(block).center())


@when(
	parsers.re(
		r"je choisis « (?P<entry>[^»]+) » au clic droit sur le bloc « (?P<name>[^»]+) »"
		r" (?:du|de la (?P<whole_day>journée) du) (?P<day>\w+ \d+(?:er)?)"
	)
)
def choose_to_right_click(interface: Context, entry: str, name: str, whole_day: str | None, day: str) -> None:
	menu = block_menu(calendar(interface), name, day, whole_day is not None)
	assert menu is not None
	action_list = []
	for candidate in menu.actions():
		if candidate.text() == entry:
			action_list.append(candidate)
	(action,) = action_list
	action.trigger()


@when(parsers.parse("je clique dans la colonne du calendrier « {day} » à {hour}"))
def click_in_column(interface: Context, qtbot: QtBot, day: str, hour: str) -> None:
	"""L'heure dite dans la colonne du jour : celle du lendemain, avant l'heure où commence un jour."""
	view = calendar(interface)
	moment = datetime.combine(named_day(view, day), time.fromisoformat(hour))
	if moment < opening(named_day(view, day)):
		moment += timedelta(days=1)
	qtbot.mouseClick(view.grid, Qt.MouseButton.LeftButton, pos=view.grid.point(moment).toPoint())


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la grille du calendrier a les heures de « {first} » à « {last} »"))
def hour_labels(interface: Context, first: str, last: str) -> None:
	labels = calendar(interface).grid.hour_labels()
	assert (len(labels), labels[0], labels[-1]) == (24, first, last), labels


@then(parsers.parse("le bloc « {name} » du {day} va de « {start} » à « {end} »"))
def block_bounds(interface: Context, name: str, day: str, start: str, end: str) -> None:
	"""https://github.com/dascritch/machincast/issues/756"""
	block = named_block(calendar(interface), name, day)
	assert (schedule(block.day, block.start), schedule(block.day, block.end)) == (start, end)


@then(parsers.parse("la session du bloc « {name} » du {day} commence le « {start} »"))
def session_start(interface: Context, name: str, day: str, start: str) -> None:
	"""Le début d'un jour n'est que d'affichage : l'émission garde son jour et son heure
	(https://github.com/dascritch/machincast/issues/787)."""
	occurrence = named_block(calendar(interface), name, day).planned.occurrence
	assert occurrence.start == datetime.fromisoformat(start)


@then(parsers.parse("le jour en gras du calendrier est « {label} »"))
def bold_day(interface: Context, label: str) -> None:
	view = calendar(interface)
	assert day_label(grid_day(view.now())) == label


@then(parsers.parse("le trait de l'heure actuelle est dans la colonne du « {label} », {hours} heures sous son début"))
def now_line(interface: Context, label: str, hours: str) -> None:
	view = calendar(interface)
	line = view.grid.now_line()
	assert line is not None
	left = view.grid.point(opening(named_day(view, label))).x() - 2 * GAP
	assert abs(line.x1() - left) < 1, (line, left)
	assert abs(line.y1() - float(hours.replace(",", ".")) * view.hour_height()) < 1, line


@then(parsers.parse("le calendrier montre « {title} »"))
def title(interface: Context, title: str) -> None:
	assert calendar(interface).title.text() == title


@then(parsers.re(r"le calendrier a les jours (?P<days>«.+)"))
def days(interface: Context, days: str) -> None:
	view = calendar(interface)
	day_list = []
	for day in view.days():
		day_list.append(view.day_caption(day))
	assert day_list == NAME.findall(days)
	assert view.header.labels() == NAME.findall(days)


@then("le calendrier montre les blocs :")
def blocks(interface: Context, datatable: list[list[str]]) -> None:
	view = calendar(interface)
	fetched_list = []
	for b in view.blocks():
		fetched_list.append(
			[view.day_caption(b.day), schedule(b.day, b.start), schedule(b.day, b.end), b.event.name, _(b.state)]
		)
	assert fetched_list == table(datatable)
	for block in view.blocks():
		assert view.grid.rect().contains(view.grid.rectangle(block).toRect()), block


@then("la bande de la journée entière montre :")
def whole_day(interface: Context, datatable: list[list[str]]) -> None:
	view = calendar(interface)
	found = []
	for drawn in view.whole_day():
		found.append([view.day_caption(drawn.day), drawn.event.name, _(drawn.state)])
	assert found == table(datatable)
	for block in view.whole_day():
		assert view.header.rect().contains(view.header.rectangle(block).toRect()), block


@then("le calendrier montre les bandes d'airplay :")
def strips(interface: Context, datatable: list[list[str]]) -> None:
	view = calendar(interface)
	fetched_list = []
	for b in view.strips():
		fetched_list.append([day_label(b.day), schedule(b.day, b.start), schedule(b.day, b.end), b.name, str(b.plays)])
	assert fetched_list == table(datatable)


@then("le calendrier ne montre aucune bande d'airplay")
def no_strip(interface: Context) -> None:
	"""https://github.com/dascritch/machincast/issues/757"""
	assert calendar(interface).strips() == []


@then("le calendrier ne montre aucun bloc")
def no_block(interface: Context) -> None:
	view = calendar(interface)
	assert (view.blocks(), view.whole_day()) == ([], [])


@then(parsers.parse("le calendrier montre {count:d} blocs"))
def block_count(interface: Context, count: int) -> None:
	assert len(calendar(interface).blocks()) == count


@then(parsers.parse("les blocs « {first} » et « {second} » du {day} sont côte à côte"))
def side_to_side(interface: Context, first: str, second: str, day: str) -> None:
	view = calendar(interface)
	left = view.grid.rectangle(named_block(view, first, day))
	right = view.grid.rectangle(named_block(view, second, day))
	assert left.right() <= right.left(), (left, right)
	assert (left.width() > 0) and (right.width() > 0)


@then(parsers.parse("le bloc « {name} » du {day} a toute la largeur des blocs prévus"))
def full_width(interface: Context, name: str, day: str) -> None:
	view = calendar(interface)
	block = named_block(view, name, day)
	only = view.grid.rectangle(block)
	neighbours = []
	for b in view.blocks():
		if (b.day == block.day) and (b != block):
			neighbours.append(view.grid.rectangle(b))
	every_one = True
	for other in neighbours:
		if not (only.width() >= other.width()):
			every_one = False
			break
	assert every_one, (only, neighbours)
	found = False
	for other in neighbours:
		if only.width() > other.width():
			found = True
			break
	assert found, (only, neighbours)


@then(parsers.parse("le bloc « {name} » du {day} est à la place du bloc « {other} »"))
def same_place(interface: Context, name: str, day: str, other: str) -> None:
	view = calendar(interface)
	first = view.grid.rectangle(named_block(view, name, day))
	second = view.grid.rectangle(named_block(view, other, day))
	assert (first.left(), first.width()) == (second.left(), second.width())


@then(parsers.parse("le bloc « {name} » du {day} a l'infobulle :"))
def block_tooltip(interface: Context, name: str, day: str, docstring: str) -> None:
	view = calendar(interface)
	assert tooltip(view.grid, view.grid.rectangle(named_block(view, name, day)).center()) == docstring


@then(parsers.parse("le bloc « {name} » de la journée du {day} a l'infobulle :"))
def whole_day_tooltip(interface: Context, name: str, day: str, docstring: str) -> None:
	view = calendar(interface)
	centre = view.header.rectangle(named_block(view, name, day, whole_day=True)).center()
	assert tooltip(view.header, centre) == docstring


@then(parsers.parse("la bande d'airplay « {name} » de {start} du {day} a l'infobulle :"))
def strip_tooltip(interface: Context, name: str, start: str, day: str, docstring: str) -> None:
	view = calendar(interface)
	assert tooltip(view.grid, view.grid.rectangle(named_strip(view, name, start, day)).center()) == docstring


@then(parsers.re(r"le calendrier a les cases cochées (?P<texts>«.+)"))
def ticked_boxes(interface: Context, texts: str) -> None:
	view = calendar(interface)
	ticked_texts = []
	for checkbox in view.findChildren(QCheckBox):
		if checkbox.isChecked():
			ticked_texts.append(checkbox.text())
	assert ticked_texts == NAME.findall(texts)


@then(parsers.parse("la case « {box} » du calendrier porte un carré de la couleur du bloc « {name} » du {day}"))
def coloured_box(interface: Context, box: str, name: str, day: str) -> None:
	"""https://github.com/dascritch/machincast/issues/293 : la couleur de l'icône de la case, au milieu, est celle du
	bloc dessiné, au milieu, là où il joue."""
	view = calendar(interface)
	named_boxes = []
	for candidate in view.findChildren(QCheckBox):
		if candidate.text() == box:
			named_boxes.append(candidate)
	(ticked,) = named_boxes
	icon = ticked.icon().pixmap(16, 16).toImage()
	assert not icon.isNull()
	middle = view.grid.rectangle(named_block(view, name, day)).center().toPoint()
	drawing = view.grid.grab().toImage()
	assert icon.pixelColor(8, 8).name() == drawing.pixelColor(middle).name()


@then(parsers.parse("la bande d'airplay « {name} » de {start} du {day} est dessinée en « {colour} » assombri"))
def strip_colour(interface: Context, name: str, start: str, day: str, colour: str) -> None:
	"""Le milieu de la bande, dans le dessin de la grille, a la couleur de sa priorité assombrie, comme toute bande
	d'airplay ; le dessin ne lève rien, ce que pytest-qt vérifie."""
	view = calendar(interface)
	found = []
	for candidate in view.strips():
		if (candidate.name == name) and (day_label(candidate.day) == day):
			found.append(candidate)
	(strip,) = found
	assert schedule(strip.day, strip.start) == start
	drawing = view.grid.grab().toImage()
	assert drawing.pixelColor(view.grid.rectangle(strip).center().toPoint()).name() == QColor(colour).darker(130).name()


@then(parsers.parse("la case « {box} » du calendrier a l'infobulle « {tooltip} »"))
def box_tooltip(interface: Context, box: str, tooltip: str) -> None:
	named_boxes = []
	for candidate in calendar(interface).findChildren(QCheckBox):
		if candidate.text() == box:
			named_boxes.append(candidate)
	(ticked,) = named_boxes
	assert ticked.toolTip() == tooltip


@then(parsers.re(r"le calendrier grise les jours (?P<days>«.+)"))
def greyed_days(interface: Context, days: str) -> None:
	view = calendar(interface)
	day_list = []
	for day in view.outdated_days():
		day_list.append(day_label(day))
	assert day_list == re.findall(r"« ([^»]+) »", days)


@then(
	parsers.re(
		r"le clic droit sur le bloc « (?P<name>[^»]+) » (?:du|de la (?P<whole_day>journée) du)"
		r" (?P<day>\w+(?: \d+(?:er)?)?) (?:propose (?P<entries>«.+)|ne propose rien)"
	)
)
def right_click_entries(interface: Context, name: str, whole_day: str | None, day: str, entries: str | None) -> None:
	menu = block_menu(calendar(interface), name, day, whole_day is not None)
	offered_list = []
	if menu is not None:
		offered_list = []
		for action in menu.actions():
			offered_list.append(action.text())
	assert offered_list == re.findall(r"« ([^»]+) »", (entries) or (""))


@then(parsers.parse("le choix du jour a proposé « {text} », à partir du « {day} »"))
def day_choice(interface: Context, text: str, day: str) -> None:
	assert interface.day_choice == [(text, date.fromisoformat(day))]


def skipped_sessions(database: Connection, name: str) -> list[str]:
	lines = database.execute(
		"SELECT s.day FROM event_skips s JOIN events e ON e.id = s.event_id WHERE e.internal_name = %s ORDER BY s.day",
		(name,),
	).fetchall()
	skipped_sessions = []
	for (day,) in lines:
		skipped_sessions.append(str(day))
	return skipped_sessions


@then(parsers.re(r"les sessions sautées de « (?P<name>[^»]+) » sont (?P<days>«.+)"))
def skipped_list(empty_database: Connection, name: str, days: str) -> None:
	assert skipped_sessions(empty_database, name) == re.findall(r"« ([^»]+) »", days)


@then(parsers.parse("aucune session de « {name} » n'est sautée"))
def no_skipped(empty_database: Connection, name: str) -> None:
	assert skipped_sessions(empty_database, name) == []


@then(parsers.parse("le bloc « {name} » du {day} est « {state} »"))
def block_state(interface: Context, name: str, day: str, state: str) -> None:
	assert _(named_block(calendar(interface), name, day).state) == state


@then(parsers.parse("le bouton « {text} » du calendrier est inactif"))
def inactive_button(interface: Context, text: str) -> None:
	assert not button(calendar(interface), text).isEnabled()


@then(parsers.parse("la question de création a dit « {text} »"))
def creation_question(interface: Context, text: str) -> None:
	assert interface.questions == [f"création : {text}"]


@then(parsers.parse("la fiche de l'événement a pour début « {start} » et pour fin « {end} »"))
def card_dates(interface: Context, start: str, end: str) -> None:
	card = window(interface).ui.tabs.currentWidget()
	assert isinstance(card, EventCard)
	ui = card.ui
	assert (ui.has_start.isChecked(), ui.has_end.isChecked()) == (True, True)
	fetched_list = [ui.start.dateTime().toString("yyyy-MM-dd HH:mm"), ui.end.dateTime().toString("yyyy-MM-dd HH:mm")]
	assert fetched_list == [start, end]


@then(parsers.parse("la base a toujours {count:d} événements"))
def events_in_database(empty_database: Connection, count: int) -> None:
	line = empty_database.execute("SELECT count(*) FROM events").fetchone()
	assert line is not None
	assert line[0] == count


# ─── Navigation et zoom (https://github.com/dascritch/machincast/issues/326) ───


def _texts_of(list_: QComboBox) -> list[str]:
	texts_of = []
	for rank in range(list_.count()):
		texts_of.append(list_.itemText(rank))
	return texts_of


@when(parsers.parse("je choisis la vue « {text} » du calendrier"))
def choose_view(interface: Context, text: str) -> None:
	view = calendar(interface)
	rank = _texts_of(view.view).index(text)
	view.view.setCurrentIndex(rank)
	view.view.activated.emit(rank)


@when(parsers.parse("je choisis le zoom « {text} » du calendrier"))
def choose_zoom(interface: Context, text: str) -> None:
	view = calendar(interface)
	rank = _texts_of(view.zoom).index(text)
	view.zoom.setCurrentIndex(rank)
	view.zoom.activated.emit(rank)


@when(
	parsers.re(
		r"je tourne (?:(?P<times>\d+) fois )?la molette vers le (?P<direction>haut|bas), avec Maj,"
		r" dans la grille du calendrier"
	)
)
def wheel(interface: Context, times: str | None, direction: str) -> None:
	grid = calendar(interface).grid
	notch = -120
	if direction == "haut":
		notch = 120
	for _click in range(int((times) or ("1"))):
		centre = QPointF(grid.width() / 2, grid.height() / 2)
		event = QWheelEvent(
			centre,
			grid.mapToGlobal(centre),
			QPoint(0, 0),
			QPoint(0, notch),
			Qt.MouseButton.NoButton,
			Qt.KeyboardModifier.ShiftModifier,
			Qt.ScrollPhase.NoScrollPhase,
			False,
		)
		QApplication.sendEvent(grid, event)


@then(parsers.re(r"la première ligne du calendrier commence par (?P<buttons>«.+)"))
def first_buttons(interface: Context, buttons: str) -> None:
	view = calendar(interface)
	bar = view.layout().itemAt(0).layout()
	widgets = []
	for rank in range(bar.count()):
		widgets.append(bar.itemAt(rank).widget())
	texts = []
	for widget in widgets[:3]:
		if isinstance(widget, QPushButton):
			texts.append(widget.text())
	assert texts == NAME.findall(buttons)


@then(
	parsers.re(
		r"elle finit par la liste (?P<views>«.+), sur « (?P<view>[^»]+) », puis « (?P<magnifier>[^»]+) » et la liste"
		r" (?P<zooms>«.+), sur « (?P<zoom>[^»]+) »"
	)
)
def line_end(interface: Context, views: str, view: str, magnifier: str, zooms: str, zoom: str) -> None:
	screen = calendar(interface)
	bar = screen.layout().itemAt(0).layout()
	last_list = []
	for rank in range(bar.count() - 3, bar.count()):
		last_list.append(bar.itemAt(rank).widget())
	assert last_list == [screen.view, screen.magnifier, screen.zoom]
	assert (_texts_of(screen.view), screen.view.currentText()) == (NAME.findall(views), view)
	assert screen.magnifier.text() == magnifier
	assert (_texts_of(screen.zoom), screen.zoom.currentText()) == (NAME.findall(zooms), zoom)


@then(parsers.parse("le bouton « {text} » du calendrier a l'infobulle « {tooltip} »"))
def button_tooltip(interface: Context, text: str, tooltip: str) -> None:
	assert button(calendar(interface), text).toolTip() == tooltip


@then(parsers.parse("la grille du calendrier montre {hours:d} heures, à partir de {top}"))
def shown_hours(interface: Context, hours: int, top: str) -> None:
	"""Les heures montrées dans la hauteur visible de la grille, et l'heure de son bord haut, à la minute."""
	view = calendar(interface)
	visible = view.scrolling.viewport().height()
	assert abs(view.hour_height() * hours - visible) <= 1, (view.hour_height(), visible)
	assert view.grid.height() == int(24 * view.hour_height()) + 1
	# Depuis le début du jour (https://github.com/dascritch/machincast/issues/756).
	minutes = (round(view.scrolling.verticalScrollBar().value() / view.hour_height() * 60) + week.day_start() * 60) % (
		24 * 60
	)
	assert f"{minutes // 60:02d}:{minutes % 60:02d}" == top


@then(parsers.parse("le zoom du calendrier est sur « {text} »"))
def chosen_zoom(interface: Context, text: str) -> None:
	assert calendar(interface).zoom.currentText() == text


@then(parsers.parse("le choix du moment a proposé « {text} », à partir du « {moment} »"))
def moment_choice(moments: Moments, text: str, moment: str) -> None:
	"""Le moment proposé est le début de la session ; le minimum, maintenant."""
	(shown,) = moments.shown
	assert (shown[0], shown[1]) == (text, datetime.fromisoformat(moment)), shown
	assert shown[2] == datetime(2026, 10, 20, 16, 40), shown


@then(
	parsers.parse(
		"l'événement « {name} » joue du « {start} » au « {end} », sans jour de récurrence, avec le nom public, la"
		" priorité et les éléments de « {original} »"
	)
)
def moved_copy(empty_database: Connection, name: str, start: str, end: str, original: str) -> None:
	"""https://github.com/dascritch/machincast/issues/631"""
	line = empty_database.execute(
		"SELECT c.starts_at, c.ends_at, c.recurrence_days::text[], c.public_name = o.public_name,"
		" c.priority = o.priority FROM events c CROSS JOIN events o WHERE c.internal_name = %s AND o.internal_name = %s",
		(name, original),
	).fetchone()
	assert line is not None, f"« {name} » absent de la base"
	assert (line[0].astimezone().replace(tzinfo=None), line[1].astimezone().replace(tzinfo=None)) == (
		datetime.fromisoformat(start),
		datetime.fromisoformat(end),
	)
	assert (line[2], line[3], line[4]) == ([], True, True), line
	items = empty_database.execute(
		"SELECT e.internal_name, i.position, i.bank_id, i.sound_id, i.sequence_id FROM event_items i"
		" JOIN events e ON e.id = i.event_id WHERE e.internal_name IN (%s, %s) ORDER BY e.internal_name, i.position",
		(name, original),
	).fetchall()
	copied, kept = [], []
	for owner, *rest in items:
		if owner == name:
			copied.append(rest)
		else:
			kept.append(rest)
	assert kept
	assert copied == kept


# ─── Noms des blocs (https://github.com/dascritch/machincast/issues/666) ───


@when(parsers.parse("je choisis les noms « {text} » du calendrier"))
def choose_titles(interface: Context, text: str) -> None:
	view = calendar(interface)
	rank = _texts_of(view.titles).index(text)
	view.titles.setCurrentIndex(rank)
	view.titles.activated.emit(rank)


@then(parsers.parse("le choix des noms du calendrier est « {text} »"))
def chosen_titles(interface: Context, text: str) -> None:
	assert calendar(interface).titles.currentText() == text


@then(
	parsers.parse(
		"le calendrier nomme le bloc « {first} » du {first_day} « {first_name} », et le bloc « {second} » du"
		" {second_day} « {second_name} »"
	)
)
def block_names(
	interface: Context,
	first: str,
	first_day: str,
	first_name: str,
	second: str,
	second_day: str,
	second_name: str,
) -> None:
	view = calendar(interface)
	found = {}
	for block in view.blocks():
		found[(block.event.name, view.day_caption(block.day))] = view.block_name(block)
	# Un nom sur deux lignes, celui d'un bloc de la semaine type (https://github.com/dascritch/machincast/issues/757).
	expected = (first_name.replace("\\n", "\n"), second_name.replace("\\n", "\n"))
	assert (found[(first, first_day)], found[(second, second_day)]) == expected


# ─── Titre trop long ───────────────────────────────────────


@when(parsers.parse("la fenêtre du calendrier est réduite à {width:d} pixels de large"))
def narrowed(interface: Context, qtbot: QtBot, width: int) -> None:
	calendar(interface)
	main = window(interface)
	main.resize(width, SIZE[1])
	qtbot.waitUntil(lambda: main.width() <= width, timeout=2000)
	QApplication.processEvents()


@when(parsers.parse("le titre du calendrier n'a que la place de « {text} »"))
def narrow_title(interface: Context, text: str) -> None:
	title = calendar(interface).title
	title.resize(title.fontMetrics().horizontalAdvance(text) + 2, title.height())


@then(parsers.parse("le titre du calendrier affiche « {text} »"))
def title_shown(interface: Context, text: str) -> None:
	assert calendar(interface).title.shown() == text


@then(parsers.parse("la fenêtre a {width:d} pixels de large"))
def window_width(interface: Context, width: int) -> None:
	assert window(interface).width() == width


@then(parsers.parse("le titre du calendrier se termine par « {end} » à l'écran"))
def title_elided(interface: Context, end: str) -> None:
	shown = calendar(interface).title.shown()
	assert shown.endswith(end), shown


@then(parsers.parse("l'infobulle du titre du calendrier est « {text} »"))
def title_tooltip(interface: Context, text: str) -> None:
	title = calendar(interface).title
	# L'infobulle suit ce que le titre affiche : il se dessine d'abord.
	title.grab()
	assert title.toolTip() == text

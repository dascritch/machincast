"""La section « Rediffusions » de la fiche d'un événement, dans Machin interface
(https://github.com/dascritch/machincast/issues/664), par le point « interface.event_card »
(https://github.com/dascritch/machincast/issues/611).

- Dans la fiche d'une émission ou d'un spécial, ses rediffusions, une par ligne : le jour, « Le même jour », « J+1
  (mardi) »… jusqu'à J+15, l'heure, ce qu'elle rejoue, les mêmes sonores ou la liste, et à chaque session, ou une seule
  fois, pour l'une des prochaines sessions. Chacune est un événement, nommé « Matinale ® J+1 », que la section crée, met à jour ou supprime à
  l'enregistrement de sa source, dans sa transaction : sa priorité, celle de la source, ses jours, ceux de la source
  décalés, sa durée, celle d'une session de la source.
- La section ne se montre que pour une émission ou un spécial d'une durée fixée : elle suit la priorité et la case
  « Fin » de la fiche ; un événement qui a déjà des rediffusions la garde, pour les retirer, et son enregistrement
  sans fin est refusé (https://github.com/dascritch/machincast/issues/721).
- L'enregistrement est refusé si une rediffusion chevauche, sur les douze semaines à venir, un événement de même
  priorité ou plus haute (machincast_rerun.checking).
- Dans la fiche d'une rediffusion, la section fixe ses réglages (replaces_settings,
  https://github.com/dascritch/machincast/issues/693) : nom public, priorité, artiste et titre, fin de liste, secours,
  liste et sections des autres plugins sont ceux de la session rejouée ; elle dit ce qu'elle rediffuse, le nom de la
  source étant un lien qui ouvre sa fiche.
"""

import html
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from PySide6.QtCore import QTime, Signal
from PySide6.QtWidgets import (
	QComboBox,
	QGroupBox,
	QHBoxLayout,
	QLabel,
	QPushButton,
	QTimeEdit,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.i18n import short_date
from machincast.interface import intents
from machincast.interface.card import CardSection, Refusal
from machincast.interface.event_card import BREAKING, PRIORITIES, EventCard
from machincast.shared import grid
from machincast.shared.grid_postgres import current_grid
from machincast_rerun import checking, queries, replay
from machincast_rerun.queries import Connection
from machincast_rerun.replay import MOST_OFFSET, Rerun
from machincast_rerun.texts import t

RERUN_PRIORITIES = ("show", "special")
RERUN_MARK = "®"
"""La marque du nom interne d'une rediffusion (https://github.com/dascritch/machincast/issues/701)."""
COMING_SESSIONS = 8
"""Les prochaines sessions de la source qu'une rediffusion « une seule fois » propose."""
LOOKAHEAD = timedelta(weeks=26)
DEFAULT_HOUR = time(22, 0)


def offset_label(offset: int, weekday: int | None) -> str:
	"""« Le même jour », « J+1 (mardi) » après un lundi, ou « J+1 » sans jour connu."""
	if offset == 0:
		return t("The same day")
	if weekday is None:
		return t("D+{offset}").format(offset=offset)
	day = grid.day_in_text((weekday + offset) % 7)
	return t("D+{offset} ({day})").format(offset=offset, day=day)


def internal_name(name: str, offset: int) -> str:
	"""Le nom interne d'une rediffusion, toujours marqué « ® » : « Matinale ® J+1 »
	(https://github.com/dascritch/machincast/issues/701)."""
	return f"{name} {RERUN_MARK} " + t("D+{offset}").format(offset=offset)


def mode_label(*, sounds: bool) -> str:
	if sounds:
		return t("its same sounds")
	return t("its list")


def _weekday(event: grid.Event | None) -> int | None:
	"""Le jour de la semaine de la source, si elle n'en a qu'un : celui de ses jours, ou de sa seule session."""
	if event is None:
		return None
	if len(event.days) == 1:
		(day,) = tuple(event.days)
		return day
	if (not event.days) and (event.start is not None):
		return grid.wall_hour(event.start).weekday()
	return None


class RerunLine(QWidget):
	"""Une rediffusion de la source : son jour, son heure, ce qu'elle rejoue, et quand."""

	changed = Signal()
	removed = Signal(QWidget)

	def __init__(self, weekday: int | None, coming: list[date], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("rerun_line")
		self.rerun_event: int | None = None
		"""L'événement de la rediffusion, déjà en base ; None pour une nouvelle."""
		self.offset = QComboBox(self)
		self.offset.setObjectName("rerun_offset")
		for offset in range(MOST_OFFSET + 1):
			self.offset.addItem(offset_label(offset, weekday), offset)
		self.offset.setCurrentIndex(1)
		self.hour = QTimeEdit(QTime(DEFAULT_HOUR.hour, DEFAULT_HOUR.minute), self)
		self.hour.setObjectName("rerun_hour")
		self.hour.setDisplayFormat("HH:mm")
		self.mode = QComboBox(self)
		self.mode.setObjectName("rerun_mode")
		self.mode.addItem(t("Its same sounds"), True)
		self.mode.addItem(t("Its list, drawn again"), False)
		self.when = QComboBox(self)
		self.when.setObjectName("rerun_when")
		self.when.addItem(t("After each session"), None)
		for day in coming:
			self.when.addItem(t("Once, after the session of {day}").format(day=short_date(day)), day.isoformat())
		remove = QPushButton(intents.label(intents.REMOVE, t("Remove")), self)
		remove.setObjectName("rerun_remove")
		remove.clicked.connect(lambda: self.removed.emit(self))
		arrangement = QHBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.offset)
		arrangement.addWidget(QLabel(t("at"), self))
		arrangement.addWidget(self.hour)
		arrangement.addWidget(self.mode)
		arrangement.addWidget(self.when, 1)
		arrangement.addWidget(remove)
		self.offset.currentIndexChanged.connect(self.changed)
		self.hour.timeChanged.connect(self.changed)
		self.mode.currentIndexChanged.connect(self.changed)
		self.when.currentIndexChanged.connect(self.changed)

	def chosen_offset(self) -> int:
		return int(self.offset.currentData())

	def chosen_hour(self) -> time:
		value = self.hour.time()
		return time(value.hour(), value.minute())

	def sounds(self) -> bool:
		return bool(self.mode.currentData())

	def once(self) -> date | None:
		"""Le jour de la seule session rediffusée ; None, chaque session."""
		chosen = self.when.currentData()
		if chosen is None:
			return None
		return date.fromisoformat(str(chosen))

	def show_stored(self, event: int, found: Rerun, hour: time, once: date | None) -> None:
		"""La rediffusion telle qu'elle est en base."""
		self.rerun_event = event
		self.offset.setCurrentIndex(max(self.offset.findData(found.offset), 0))
		self.hour.setTime(QTime(hour.hour, hour.minute))
		self.mode.setCurrentIndex(max(self.mode.findData(found.sounds), 0))
		if once is not None:
			index = self.when.findData(once.isoformat())
			if index < 0:
				self.when.addItem(t("Once, after the session of {day}").format(day=short_date(once)), once.isoformat())
				index = self.when.count() - 1
			self.when.setCurrentIndex(index)


@dataclass(frozen=True)
class Planned:
	"""Une rediffusion à écrire : son nom, son début, sa fin et ses jours."""

	name: str
	start: datetime
	end: datetime | None
	days: list[str]


class RerunSection(CardSection):
	def __init__(
		self, connection: Connection, clock: Clock, parent: QWidget | None = None, card: EventCard | None = None
	) -> None:
		"""card, la fiche de l'événement, dont la section suit la priorité et la case « Fin » ; sans elle, ce qui est
		en base."""
		super().__init__(parent)
		self.setObjectName("rerun")
		self.connection = connection
		self.card = card
		self.eligible = True
		"""Sans fiche, l'événement en base est une émission ou un spécial d'une durée fixée."""
		self.clock = clock
		self.identifier: int | None = None
		self.rerun: Rerun | None = None
		"""Les réglages de l'événement de la fiche, s'il est une rediffusion."""
		self.weekday: int | None = None
		self.coming: list[date] = []
		self.lines: list[RerunLine] = []
		self.source_name = ""
		"""Le nom interne de la source d'une rediffusion, pour ouvrir sa fiche."""
		self.info = QLabel(self)
		self.info.setObjectName("rerun_info")
		self.info.setWordWrap(True)
		self.info.linkActivated.connect(self._open_source)
		self.box = QGroupBox(t("Reruns"), self)
		self.box.setObjectName("reruns")
		self.rows = QVBoxLayout()
		self.add_button = QPushButton(intents.label(intents.ADD, t("Add a rerun")), self.box)
		self.add_button.setObjectName("rerun_add")
		self.add_button.clicked.connect(self.add_line)
		note = QLabel(
			t(
				"Each rerun replays the previous session of this event, a few days later: its same sounds, or its"
				" list, drawn again. It does not play after a cancelled session."
			),
			self.box,
		)
		note.setWordWrap(True)
		box_arrangement = QVBoxLayout(self.box)
		box_arrangement.addWidget(note)
		box_arrangement.addLayout(self.rows)
		box_arrangement.addWidget(self.add_button)
		arrangement = QVBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.info)
		arrangement.addWidget(self.box)
		if card is not None:
			card.ui.priority.currentIndexChanged.connect(self._follow)
			card.ui.has_end.toggled.connect(self._follow)

	# ─── Lecture ───────────────────────────────────────────

	def read(self, identifier: int | None) -> None:
		self.identifier = identifier
		self.rerun = None
		self._clear()
		event = None
		if identifier is not None:
			self.rerun = replay.read(queries.properties(self.connection, identifier))
			event = current_grid(self.connection).event(identifier)
		self.eligible = self._eligible_in_database(identifier)
		self.weekday = _weekday(event)
		self.coming = self._coming(event)
		if self.rerun is not None:
			self._describe(self.rerun)
		if (self.rerun is None) and (identifier is not None):
			for row in queries.reruns(self.connection, identifier):
				self._show_line(row)
		self._follow()
		self.replaces_settings.emit(self.rerun is not None)

	def _eligible_in_database(self, identifier: int | None) -> bool:
		"""Un nouvel événement est une émission sans fin."""
		if identifier is None:
			return False
		source = queries.source(self.connection, identifier)
		if source is None:
			return False
		_name, priority, _start, end, _days = source
		return (str(priority) in RERUN_PRIORITIES) and (isinstance(end, datetime))

	def eligible_now(self) -> bool:
		"""L'événement, tel que la fiche le montre, ou en base sans fiche, est une émission ou un spécial d'une durée
		fixée."""
		if self.card is None:
			return self.eligible
		ui = self.card.ui
		priority = (*PRIORITIES, BREAKING)[ui.priority.currentIndex()][0]
		return (priority in RERUN_PRIORITIES) and (ui.has_end.isChecked())

	def _follow(self) -> None:
		"""Les rediffusions se montrent pour une émission ou un spécial d'une durée fixée, ou tant qu'il en a ; la
		fiche d'une rediffusion dit ce qu'elle rediffuse."""
		boxed = (self.rerun is None) and ((self.eligible_now()) or (self.lines != []))
		self.box.setVisible(boxed)
		self.info.setVisible(self.rerun is not None)
		self.setVisible((boxed) or (self.rerun is not None))

	def _coming(self, event: grid.Event | None) -> list[date]:
		"""Les prochaines sessions de la source, non sautées, pour une rediffusion « une seule fois »."""
		if event is None:
			return []
		now = grid.wall_hour(self.clock.now())
		found: list[date] = []
		for start, _end in grid.sessions(event, now.date(), (now + LOOKAHEAD).date()):
			if (start.date() not in event.skipped_list) and (len(found) < COMING_SESSIONS):
				found.append(start.date())
		return found

	def _show_line(self, line: tuple[object, ...]) -> None:
		identifier, start, days, stored = line
		found = replay.read({replay.KEY: stored})
		if (found is None) or (not isinstance(start, datetime)):
			return
		wall = grid.wall_hour(start)
		once = None
		if not days:
			once = wall.date() - timedelta(days=found.offset)
		self.add_line().show_stored(int(str(identifier)), found, wall.time(), once)

	def _describe(self, found: Rerun) -> None:
		"""« Rediffusion de « Matinale », J+1 (mardi) : ses mêmes sonores. », le nom un lien vers sa fiche."""
		with self.connection.transaction():
			source = queries.source(self.connection, found.source)
			event = current_grid(self.connection).event(found.source)
		name = t("an event that is no longer in the database")
		if source is not None:
			name = f'<a href="event:{found.source}">{html.escape(str(source[0]))}</a>'
		self.source_name = ""
		if source is not None:
			self.source_name = str(source[0])
		self.info.setText(
			t("Rerun of “{name}”, {offset}: {mode}. Its settings are those of the replayed session.").format(
				name=name, offset=offset_label(found.offset, _weekday(event)), mode=mode_label(sounds=found.sounds)
			)
		)

	def _open_source(self, link: str) -> None:
		"""Le lien de la source, « event:12 », ouvre sa fiche."""
		self.opens.emit("event", int(link.removeprefix("event:")), self.source_name)

	# ─── Lignes ─────────────────────────────────────────────

	def add_line(self) -> RerunLine:
		"""Une nouvelle rediffusion : J+1, à 22:00, ses mêmes sonores, après chaque session."""
		line = RerunLine(self.weekday, self.coming, self.box)
		line.changed.connect(self.changed)
		line.removed.connect(self._remove)
		self.rows.addWidget(line)
		self.lines.append(line)
		self._follow()
		self.changed.emit()
		return line

	def _remove(self, line: QWidget) -> None:
		if (isinstance(line, RerunLine)) and (line in self.lines):
			self.lines.remove(line)
			self.rows.removeWidget(line)
			line.deleteLater()
			self._follow()
			self.changed.emit()

	def _clear(self) -> None:
		for line in self.lines:
			self.rows.removeWidget(line)
			line.deleteLater()
		self.lines = []

	# ─── Enregistrement ────────────────────────────────────

	def write(self, identifier: int) -> None:
		"""Les rediffusions de la source, créées, mises à jour ou supprimées, puis vérifiées ; rien pour une
		rediffusion, dont les réglages sont fixés."""
		if self.rerun is not None:
			return
		existing = []
		for row in queries.reruns(self.connection, identifier):
			existing.append(int(str(row[0])))
		if (not self.lines) and (not existing):
			return
		source = queries.source(self.connection, identifier)
		assert source is not None
		name, priority, start, end, days = source
		if (self.lines) and (str(priority) not in RERUN_PRIORITIES):
			raise Refusal(t("Only a show or a special is rerun."), self.add_button)
		if (self.lines) and (not isinstance(start, datetime)):
			raise Refusal(t("Give the event a start, to rerun its sessions."), self.add_button)
		if (self.lines) and (not isinstance(end, datetime)):
			raise Refusal(t("Give the event an end, to rerun its sessions."), self.add_button)
		written: list[int] = []
		taken: list[str] = []
		for line in self.lines:
			assert isinstance(start, datetime)
			planned = self._planned(line, str(name), start, end, days, taken)
			taken.append(planned.name)
			stored = Rerun(identifier, line.chosen_offset(), line.sounds()).stored()
			event = line.rerun_event
			if (event is None) or (event not in existing):
				event = queries.create(
					self.connection, planned.name, str(priority), planned.start, planned.end, planned.days, stored
				)
			else:
				queries.update(
					self.connection,
					event,
					planned.name,
					str(priority),
					planned.start,
					planned.end,
					planned.days,
					stored,
				)
			line.rerun_event = event
			written.append(event)
		for gone in existing:
			if gone not in written:
				queries.delete(self.connection, gone, self.clock.now())
		conflict = checking.first_conflict(self.connection, written, self.clock.now())
		if conflict is not None:
			self._refuse(conflict)

	def _refuse(self, conflict: checking.Conflict) -> None:
		field: QWidget = self.add_button
		for line in self.lines:
			if line.rerun_event == conflict.rerun:
				field = line.hour
		raise Refusal(
			t("The rerun of {day} at {hour} overlaps “{name}”, of the same priority or higher.").format(
				day=short_date(conflict.start.date()), hour=f"{conflict.start:%H:%M}", name=conflict.other
			),
			field,
		)

	def _planned(
		self, line: RerunLine, name: str, start: datetime, end: object, days: object, taken: list[str]
	) -> Planned:
		"""La rediffusion d'une ligne : le jour de la première session de la source, ou de la seule session choisie,
		décalé, à son heure ; la durée d'une session de la source ; ses jours décalés, ou aucun."""
		first = grid.wall_hour(start)
		once = line.once()
		day = first.date()
		if once is not None:
			day = once
		departure = datetime.combine(day + timedelta(days=line.chosen_offset()), line.chosen_hour()).astimezone()
		arrival = None
		if isinstance(end, datetime):
			arrival = departure + (grid.wall_hour(end) - first)
		shifted: list[str] = []
		if (once is None) and (isinstance(days, list)):
			for weekday in grid.DAYS:
				if weekday in days:
					shifted.append(grid.DAYS[(grid.DAYS.index(weekday) + line.chosen_offset()) % 7])
		label = internal_name(name, line.chosen_offset())
		found = label
		number = 1
		while (found in taken) or (queries.name_taken(self.connection, found, line.rerun_event)):
			number += 1
			found = f"{label} {number}"
		return Planned(found, departure, arrival, sorted(shifted, key=grid.DAYS.index))

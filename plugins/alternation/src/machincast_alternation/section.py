"""La section « Émissions en alternance » de la fiche d'un événement, dans Machin interface
(https://github.com/dascritch/machincast/issues/609), par le point « interface.event_card »
(https://github.com/dascritch/machincast/issues/611).

Sous les jours de la récurrence, deux listes (https://github.com/dascritch/machincast/issues/661) : le rythme, et la
semaine où joue l'événement.

- « Hebdomadaire » : chaque jour coché, sans le plugin ;
- « Créneau en alternance » : la section remplace la liste de lecture de l'événement, ses émissions qui se partagent
  le créneau, leur rotation, et ses prochains passages, chacun selon la rotation ou choisi à la main ;
- « Quinzomadaire » (semaine paire ou impaire), « Toutes les 3 semaines », « Toutes les 4 semaines » (semaine 1, 2…,
  selon le numéro ISO de la semaine) et « Mensuel » (1er jeudi du mois…) : l'événement ne joue que la semaine choisie,
  préchoisie selon le jour de son début ; la section montre les semaines à venir, et, au clic droit de l'une, « Annuler
  cette session », « Rétablir cette session », ou, une semaine où il ne joue pas, « Programmer une session », une
  copie ponctuelle de l'événement.

Elle s'enregistre avec l'événement, dans sa colonne properties, sous la clé du plugin.
"""

from dataclasses import replace
from datetime import date, datetime, timedelta

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import (
	QAbstractItemView,
	QComboBox,
	QFormLayout,
	QGroupBox,
	QHBoxLayout,
	QLabel,
	QListWidget,
	QListWidgetItem,
	QMenu,
	QPushButton,
	QTableWidget,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.conformation import conform
from machincast.i18n import date_and_hour
from machincast.interface import dialogs, row_hover, sessions
from machincast.interface.calendar import day_and_month
from machincast.interface.card import CardSection, Refusal
from machincast.shared import grid
from machincast.shared import week as first_day
from machincast_alternation import queries, rotation, sharing
from machincast_alternation.labels import (
	MODE_LABELS,
	RECURRENCE_LABELS,
	RECURRENCES,
	SLOT,
	WEEKLY,
	cycle_label,
	rank_label,
	week_choices,
)
from machincast_alternation.queries import Connection
from machincast_alternation.texts import t

IDENTIFIER = Qt.ItemDataRole.UserRole
NAME_COLUMN = 2
"""La colonne du nom de l'émission, dans le tableau du créneau partagé."""
COMING = 8
"""Les prochains passages montrés."""
HORIZON = timedelta(days=7 * 26)
"""Jusqu'où les chercher : une émission mensuelle en a huit en six mois."""
COMING_WEEKS = 12
"""Les semaines à venir montrées pour un événement qui s'espace lui-même
(https://github.com/dascritch/machincast/issues/661)."""
SESSION = Qt.ItemDataRole.UserRole + 1
"""Le début de la session d'une semaine à venir, dans son tableau."""


class AlternationSection(CardSection):
	def __init__(self, connection: Connection, clock: Clock, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("alternation")
		self.connection = connection
		self.clock = clock
		self.identifier: int | None = None
		self.kept_choices: dict[date, int] = {}
		self.days: list[date] = []
		self.weekday: int | None = None
		self.weekdays: frozenset[int] = frozenset()
		"""Les jours de la récurrence cochés dans la fiche."""
		self.first: date | None = None
		"""Le jour de la première occurrence de l'événement, d'où part la quinzaine."""
		self._loading = False
		self.start_day: date | None = None
		"""Le jour du début dans la fiche, qui préchoisit la semaine d'un rythme."""
		self.saved_event: grid.Event | None = None
		"""L'événement tel qu'enregistré, pour ses semaines à venir."""
		self.recurrence_box = QWidget(self)
		self.recurrence = QComboBox(self.recurrence_box)
		self.recurrence.setObjectName("recurrence")
		for value in RECURRENCES:
			self.recurrence.addItem(t(RECURRENCE_LABELS[value]), value)
		self.week = QComboBox(self.recurrence_box)
		self.week.setObjectName("recurrence_week")
		recurrence_arrangement = QHBoxLayout(self.recurrence_box)
		recurrence_arrangement.setContentsMargins(0, 0, 0, 0)
		recurrence_arrangement.addWidget(QLabel(t("Recurrence"), self.recurrence_box))
		recurrence_arrangement.addWidget(self.recurrence)
		recurrence_arrangement.addWidget(self.week, 1)
		self.weeks_box = QWidget(self)
		self.weeks_box.setObjectName("coming_weeks_box")
		self.weeks = QTableWidget(0, 2, self.weeks_box)
		self.weeks.setObjectName("coming_weeks")
		self.weeks.setHorizontalHeaderLabels([t("Week"), t("Broadcast")])
		self.weeks.verticalHeader().hide()
		self.weeks.horizontalHeader().setStretchLastSection(True)
		self.weeks.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		row_hover.install(self.weeks)
		self.weeks.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.weeks.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		self.weeks.customContextMenuRequested.connect(self._weeks_menu)
		self.weeks_note = QLabel(self.weeks_box)
		self.weeks_note.setWordWrap(True)
		weeks_arrangement = QVBoxLayout(self.weeks_box)
		weeks_arrangement.setContentsMargins(0, 0, 0, 0)
		weeks_arrangement.addWidget(QLabel(t("Coming weeks"), self.weeks_box))
		weeks_arrangement.addWidget(self.weeks)
		weeks_arrangement.addWidget(self.weeks_note)
		self.content = QWidget(self)
		self.candidates = QListWidget(self.content)
		self.candidates.setObjectName("candidates")
		self.candidates_caption = QLabel(t("Shows that share the slot"), self.content)
		self.creation = QPushButton(t("Create a show on this shared slot"), self.content)
		self.creation.setObjectName("creation")
		self.creation.setToolTip(
			t("A new show, created with the event, on its slot: fill in its play list in its own card afterwards")
		)
		self.candidates_note = QLabel(self.content)
		self.candidates_note.setWordWrap(True)
		self.to_create: dict[int, str] = {}
		"""Les émissions à créer, à l'enregistrement : un identifiant provisoire, négatif, et leur nom."""
		self.mode = QComboBox(self.content)
		self.mode.setObjectName("mode")
		for value in rotation.MODES:
			self.mode.addItem(t(MODE_LABELS[value]), value)
		self.rotation_boxes: list[QComboBox] = []
		self.coming_boxes: list[QComboBox] = []
		self.rotation_form = QFormLayout()
		self.coming_form = QFormLayout()
		self.coming_note = QLabel(self.content)
		self.coming_note.setWordWrap(True)
		inner = QVBoxLayout(self.content)
		inner.setContentsMargins(0, 0, 0, 0)
		header = QHBoxLayout()
		header.addWidget(self.candidates_caption)
		header.addStretch()
		header.addWidget(self.creation)
		inner.addLayout(header)
		inner.addWidget(self.candidates)
		inner.addWidget(self.candidates_note)
		inner.addWidget(QLabel(t("Rhythm"), self.content))
		inner.addWidget(self.mode)
		inner.addWidget(QLabel(t("Rotation"), self.content))
		inner.addLayout(self.rotation_form)
		inner.addWidget(QLabel(t("Coming broadcasts"), self.content))
		inner.addLayout(self.coming_form)
		inner.addWidget(self.coming_note)
		inner.addStretch()
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.recurrence_box)
		arrangement.addWidget(self.content)
		arrangement.addWidget(self.weeks_box)
		for rank in rotation.WEEKS:
			box = QComboBox(self.content)
			box.setObjectName(f"rotation_{rank}")
			box.currentIndexChanged.connect(self._changed)
			box.currentIndexChanged.connect(self._show_rotation)
			self.rotation_boxes.append(box)
			self.rotation_form.addRow(rank_label(rank, None), box)
		self.recurrence.currentIndexChanged.connect(self._recurrence_changed)
		self.week.currentIndexChanged.connect(self._week_changed)
		self.mode.currentIndexChanged.connect(self._mode_changed)
		self.candidates.itemChanged.connect(self._candidates_changed)
		self.creation.clicked.connect(self._create)
		self.content.setVisible(False)
		self.weeks_box.setVisible(False)
		# Sans alternance, la section ne montre rien à côté de la liste de lecture : cachée, elle ne la décale pas.
		self.setVisible(False)
		self.shared_box = QGroupBox(t("Shared slot"))
		self.shared_box.setObjectName("shared_slot")
		self.shared_text = QLabel(self.shared_box)
		self.shared_text.setWordWrap(True)
		# Le nom du créneau est un lien vers sa fiche (https://github.com/dascritch/machincast/issues/661).
		self.shared_text.setTextFormat(Qt.TextFormat.RichText)
		self.shared_text.linkActivated.connect(self._open_slot)
		self.shared_table = QTableWidget(0, 3, self.shared_box)
		self.shared_table.setObjectName("shared_shows")
		self.shared_table.setHorizontalHeaderLabels([t("Rotation"), t("Next broadcast"), t("Show")])
		self.shared_table.verticalHeader().hide()
		self.shared_table.horizontalHeader().setStretchLastSection(True)
		self.shared_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		row_hover.install(self.shared_table)
		self.shared_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.shared_table.cellDoubleClicked.connect(self._open_member)
		shared_arrangement = QVBoxLayout(self.shared_box)
		shared_arrangement.addWidget(self.shared_text)
		shared_arrangement.addWidget(self.shared_table)

	def grid_widget(self) -> QWidget | None:
		"""Le rythme de la récurrence et sa semaine, sous les jours de la récurrence, dans la fiche."""
		return self.recurrence_box

	def chosen_recurrence(self) -> str:
		return str(self.recurrence.currentData())

	def is_slot(self) -> bool:
		"""Le créneau en alternance : la section remplace la liste de lecture."""
		return self.chosen_recurrence() == SLOT

	def chosen_frequency(self) -> rotation.Frequency | None:
		"""Le rythme d'un événement qui s'espace lui-même, et sa semaine ; None chaque semaine, ou en alternance."""
		if (self.chosen_recurrence() not in rotation.FREQUENCIES) or (self.week.currentData() is None):
			return None
		return rotation.Frequency(self.chosen_recurrence(), int(self.week.currentData()))

	# ─── Lecture ───────────────────────────────────────────

	def read(self, identifier: int | None) -> None:
		self._loading = True
		self.identifier = identifier
		self.to_create = {}
		self.candidates_note.clear()
		properties: dict[str, object] = {}
		event = None
		if identifier is not None:
			properties = queries.properties(self.connection, identifier)
			event = grid.read_event(self.connection, identifier)
		found = rotation.read(properties)
		if found is None:
			found = rotation.Alternation()
		self._fill_candidates(found.candidates)
		self.weekday = _weekday(event)
		self.weekdays = frozenset()
		if event is not None:
			self.weekdays = event.days
		self.first = None
		if event is not None:
			self.first = rotation.first_day(event)
		self.mode.setCurrentIndex(max(self.mode.findData(found.mode), 0))
		self._fill_boxes()
		for rank, box in zip(rotation.WEEKS, self.rotation_boxes, strict=True):
			box.setCurrentIndex(max(box.findData(found.rotation.get(rank)), 0))
		self.kept_choices = dict(found.choices)
		self._fill_coming(event)
		self._show_mode()
		self.saved_event = event
		self.start_day = self.first
		frequency = rotation.read_frequency(properties)
		chosen = WEEKLY
		if rotation.read(properties) is not None:
			chosen = SLOT
		if frequency is not None:
			chosen = frequency.mode
		self.recurrence.setCurrentIndex(max(self.recurrence.findData(chosen), 0))
		self._fill_weeks_choices()
		if frequency is not None:
			self.week.setCurrentIndex(max(self.week.findData(frequency.week), 0))
		self._loading = False
		self._toggled()
		self._fill_shared(identifier)

	# ─── Le créneau partagé, dans la fiche d'une de ses émissions ───

	def grid_replacement(self) -> QWidget | None:
		"""L'encadré du créneau partagé, à la place de celui de la grille de la fiche d'une émission de l'alternance."""
		return self.shared_box

	def _fill_shared(self, identifier: int | None) -> None:
		"""Le créneau que l'émission partage, et les autres émissions de son alternance, une par ligne
		(https://github.com/dascritch/machincast/issues/609) ; rien pour un autre événement."""
		found: list[sharing.Slot] = []
		if identifier is not None:
			found = sharing.slots(self.connection, identifier, self.clock)
		texts = []
		members = []
		for slot in found:
			texts.append(slot.linked)
			members.extend(slot.members)
		self.shared_text.setText("<br>".join(texts))
		self.shared_table.setRowCount(len(members))
		for row, member in enumerate(members):
			for column, text in enumerate((member.rule, member.following(), member.name)):
				cell = QTableWidgetItem(text)
				cell.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
				cell.setData(IDENTIFIER, member.identifier)
				cell.setToolTip(t("Double-click to open the card of “{name}”").format(name=member.name))
				if member.current:
					font = cell.font()
					font.setBold(True)
					cell.setFont(font)
					cell.setToolTip(t("The show of this card"))
				self.shared_table.setItem(row, column, cell)
		self.shared_table.setVisible(bool(members))
		self.shared_table.resizeColumnsToContents()
		self.replaces_grid.emit(bool(found))

	def _open_slot(self, link: str) -> None:
		"""Le lien du créneau, « event:12 », ouvre la fiche de son événement méta."""
		identifier = int(link.removeprefix("event:"))
		with self.connection.transaction():
			found = queries.names(self.connection, [identifier])
		if identifier in found:
			self.opens.emit("event", identifier, found[identifier])

	def _open_member(self, row: int, _column: int) -> None:
		"""Le double clic sur une ligne ouvre la fiche de son émission ; rien sur celle de la fiche affichée."""
		cell = self.shared_table.item(row, NAME_COLUMN)
		if (cell is not None) and (int(cell.data(IDENTIFIER)) != self.identifier):
			self.opens.emit("event", int(cell.data(IDENTIFIER)), cell.text())

	# ─── Seulement avec un jour de la semaine ──────────────

	def days_changed(self, days: frozenset[int]) -> None:
		"""Les jours de la récurrence cochés dans la fiche : sans eux, pas d'alternance."""
		self.weekdays = days
		self._allow()

	def start_changed(self, start: date | None) -> None:
		"""Le jour du début dans la fiche : il préchoisit la semaine d'un rythme qu'on choisit."""
		self.start_day = start

	def _allow(self) -> None:
		"""Le rythme ne se choisit qu'avec un jour de la semaine ; choisi, il peut toujours revenir à « Hebdomadaire »."""
		self.recurrence.setEnabled((bool(self.weekdays)) or (self.chosen_recurrence() != WEEKLY))
		tip = t("How often the event plays, on the days of the recurrence")
		if not self.weekdays:
			tip = t("Tick a day of the week first: the event recurs on the days of the recurrence")
		self.recurrence.setToolTip(tip)

	def _fill_candidates(self, chosen: tuple[int, ...]) -> None:
		self.candidates.clear()
		offered = queries.candidates(self.connection, self.identifier)
		for identifier, name in offered:
			item = QListWidgetItem(name, self.candidates)
			item.setData(IDENTIFIER, identifier)
			item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
			state = Qt.CheckState.Unchecked
			if identifier in chosen:
				state = Qt.CheckState.Checked
			item.setCheckState(state)
		if not offered:
			self.coming_note.setText(t("No show or special to share the slot: create them first."))

	# ─── Créer une émission sur le créneau partagé ─────────

	def ask_name(self, parent: QWidget) -> str | None:
		"""Le nom de l'émission à créer ; None, abandonnée."""
		return dialogs.ask_text(
			parent, t("Create a show on this shared slot"), t("Name of the show"), t("Cancel the creation")
		)

	def _create(self) -> None:
		"""Une émission à créer, cochée, enregistrée avec l'événement méta ; un nom vide ou pris est refusé."""
		answer = self.ask_name(self)
		if answer is None:
			return
		name = conform(answer.strip())
		if name == "":
			self.candidates_note.setText(t("A name is required."))
			return
		with self.connection.transaction():
			taken = queries.name_taken(self.connection, name)
		if (taken) or (name in self.to_create.values()):
			self.candidates_note.setText(t("Another event is already called “{name}”.").format(name=name))
			return
		self.candidates_note.clear()
		provisional = -(len(self.to_create) + 1)
		self.to_create[provisional] = name
		item = QListWidgetItem(t("{name} (to create)").format(name=name), self.candidates)
		item.setData(IDENTIFIER, provisional)
		item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
		item.setCheckState(Qt.CheckState.Checked)
		# Elle prend le premier rang vide de la rotation (https://github.com/dascritch/machincast/issues/661).
		for box in self.rank_boxes():
			if box.currentData() is None:
				box.setCurrentIndex(max(box.findData(provisional), 0))
				break

	# ─── Le rythme ─────────────────────────────────────────

	def chosen_mode(self) -> str:
		return str(self.mode.currentData())

	def rank_boxes(self) -> list[QComboBox]:
		"""Les listes de la rotation du rythme choisi : cinq semaines du mois, ou celles de son cycle."""
		return self.rotation_boxes[: len(rotation.RANKS[self.chosen_mode()])]

	def _alternation_rank(self, day: date) -> int:
		return rotation.Alternation(mode=self.chosen_mode()).rank(day, self.first)

	def _show_mode(self) -> None:
		"""Les rangs du rythme, chacun nommé ; une semaine sur deux, trois ou quatre, avec son prochain passage."""
		period = rotation.PERIODS.get(self.chosen_mode())
		for index, box in enumerate(self.rotation_boxes):
			rank = index + 1
			self.rotation_form.setRowVisible(index, rank in rotation.RANKS[self.chosen_mode()])
			text = rank_label(rank, self.weekday)
			if period is not None:
				text = cycle_label(rank, period, self._following(rank))
			caption = self.rotation_form.labelForField(box)
			if isinstance(caption, QLabel):
				caption.setText(text)
		self._show_rotation()

	def _following(self, rank: int) -> date | None:
		for day in self.days:
			if self._alternation_rank(day) == rank:
				return day
		return None

	def _mode_changed(self) -> None:
		self._show_mode()
		self._changed()

	def _fill_coming(self, event: grid.Event | None) -> None:
		while self.coming_form.rowCount() > 0:
			self.coming_form.removeRow(0)
		self.coming_boxes = []
		self.days = []
		if (event is None) or (event.start is None):
			self.coming_note.setText(t("Save the event to see its coming broadcasts."))
			return
		self.coming_note.clear()
		today = grid.wall_hour(self.clock.now()).date()
		for start, _end in grid.sessions(event, today, today + HORIZON)[:COMING]:
			box = QComboBox(self.content)
			box.setObjectName(f"coming_{start.date().isoformat()}")
			box.currentIndexChanged.connect(self._changed)
			self.coming_boxes.append(box)
			self.days.append(start.date())
			self.coming_form.addRow(f"{grid.DAY_NAMES[start.weekday()].lower()} {date_and_hour(start)}", box)
		self._fill_boxes()
		for day, box in zip(self.days, self.coming_boxes, strict=True):
			box.setCurrentIndex(max(box.findData(self.kept_choices.get(day)), 0))

	# ─── Changements ───────────────────────────────────────

	def chosen_candidates(self) -> list[tuple[int, str]]:
		found = []
		for index in range(self.candidates.count()):
			item = self.candidates.item(index)
			if (item is not None) and (item.checkState() == Qt.CheckState.Checked):
				found.append((int(item.data(IDENTIFIER)), item.text()))
		return found

	def _fill_boxes(self) -> None:
		"""Les émissions choisies, dans chaque liste ; chacune garde son choix s'il y est encore."""
		loading = self._loading
		self._loading = True
		chosen = self.chosen_candidates()
		for box in self.rotation_boxes:
			kept = box.currentData()
			box.clear()
			box.addItem(t("— the event itself"), None)
			for identifier, name in chosen:
				box.addItem(name, identifier)
			box.setCurrentIndex(max(box.findData(kept), 0))
		for box in self.coming_boxes:
			kept = box.currentData()
			box.clear()
			box.addItem("", None)
			for identifier, name in chosen:
				box.addItem(name, identifier)
			box.setCurrentIndex(max(box.findData(kept), 0))
		self._loading = loading
		self._show_rotation()

	def _show_rotation(self) -> None:
		"""Le premier choix d'un passage dit qui joue selon la rotation."""
		for day, box in zip(self.days, self.coming_boxes, strict=True):
			rotated = self.rotation_boxes[self._alternation_rank(day) - 1]
			box.setItemText(0, t("According to the rotation: {name}").format(name=rotated.currentText()))

	def _candidates_changed(self) -> None:
		if self._loading:
			return
		self._fill_boxes()
		self.changed.emit()

	def _changed(self) -> None:
		if not self._loading:
			self.changed.emit()

	def _toggled(self) -> None:
		"""Le créneau en alternance remplace la liste de lecture ; un rythme montre ses semaines à venir ; chaque
		semaine, la section est cachée."""
		self._allow()
		slot = self.is_slot()
		spaced = self.chosen_recurrence() in rotation.FREQUENCIES
		self.week.setEnabled(spaced)
		self.content.setVisible(slot)
		self.weeks_box.setVisible(spaced)
		self.setVisible((slot) or (spaced))
		self.replaces_items.emit(slot)
		self._fill_weeks()
		self._changed()

	def _recurrence_changed(self) -> None:
		if self._loading:
			return
		self._fill_weeks_choices()
		self._toggled()

	def _week_changed(self) -> None:
		if self._loading:
			return
		self._fill_weeks()
		self._changed()

	# ─── Les semaines d'un rythme (https://github.com/dascritch/machincast/issues/661) ───

	def _fill_weeks_choices(self) -> None:
		"""Les semaines du rythme choisi, la semaine du jour du début préchoisie : paire ou impaire, semaine 1, 2…, ou
		1er jeudi du mois ; aucune chaque semaine, ou en alternance."""
		loading = self._loading
		self._loading = True
		self.week.clear()
		mode = self.chosen_recurrence()
		if mode in rotation.FREQUENCIES:
			for text, rank in week_choices(mode, self._day()):
				self.week.addItem(text, rank)
			day = (self.start_day) or (grid.wall_hour(self.clock.now()).date())
			self.week.setCurrentIndex(max(self.week.findData(rotation.rank_of(mode, day)), 0))
		self._loading = loading

	def _day(self) -> int | None:
		"""Le jour de l'événement, s'il n'en a qu'un coché dans la fiche, sinon celui qu'il avait à la lecture."""
		if len(self.weekdays) == 1:
			(day,) = tuple(self.weekdays)
			return day
		return self.weekday

	def _coming_sessions(self) -> list[tuple[date, sessions.Session | None]]:
		"""Chacune des COMING_WEEKS semaines à venir, de son premier jour, lundi ou dimanche selon [grid] first_day
		(https://github.com/dascritch/machincast/issues/762), avec sa session, ou None s'il n'en a pas, comme si
		l'événement jouait chaque semaine : la première de ses jours."""
		if (self.saved_event is None) or (self.saved_event.start is None):
			return []
		weekly = replace(self.saved_event, occurs=None)
		today = grid.wall_hour(self.clock.now()).date()
		week_start = first_day.start(today)
		found: list[tuple[date, sessions.Session | None]] = []
		for index in range(COMING_WEEKS):
			first = week_start + timedelta(weeks=index)
			session = None
			for start, end in grid.sessions(weekly, first, first + timedelta(weeks=1)):
				if (session is None) and (start.date() >= today):
					session = sessions.Session(weekly, start, end)
			found.append((first, session))
		return found

	def _week_state(self, session: sessions.Session | None) -> str:
		frequency = self.chosen_frequency()
		if session is None:
			return t("No session")
		if (frequency is not None) and (not frequency.occurs(session.start.date())):
			return t("Does not play")
		if session.start.date() in session.event.skipped_list:
			return t("Cancelled")
		return t("Plays")

	def _fill_weeks(self) -> None:
		"""Les semaines à venir, et ce que l'événement y fait : il joue, il ne joue pas, ou sa session est annulée."""
		coming = []
		if self.chosen_recurrence() in rotation.FREQUENCIES:
			coming = self._coming_sessions()
		self.weeks_note.clear()
		if (self.chosen_recurrence() in rotation.FREQUENCIES) and (not coming):
			self.weeks_note.setText(t("Save the event to see its coming broadcasts."))
		self.weeks.setRowCount(len(coming))
		for row, (week_start, session) in enumerate(coming):
			when = t("week of {day}").format(day=day_and_month(week_start))
			if session is not None:
				when = f"{grid.DAY_NAMES[session.start.weekday()].lower()} {date_and_hour(session.start)}"
			for column, text in enumerate((when, self._week_state(session))):
				cell = QTableWidgetItem(text)
				cell.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
				if session is not None:
					cell.setData(SESSION, session.start)
				self.weeks.setItem(row, column, cell)
		self.weeks.resizeColumnsToContents()

	def _session_at(self, row: int) -> sessions.Session | None:
		cell = self.weeks.item(row, 0)
		for _week_start, session in self._coming_sessions():
			if (session is not None) and (cell is not None) and (cell.data(SESSION) == session.start):
				return session
		return None

	def week_menu(self, row: int) -> QMenu | None:
		"""Le menu d'une semaine à venir : « Annuler cette session » ou « Rétablir cette session » une semaine où
		l'événement joue, « Programmer une session » une semaine où il ne joue pas ; rien sans session."""
		session = self._session_at(row)
		if session is None:
			return None
		menu = QMenu(self.weeks)
		frequency = self.chosen_frequency()
		if (frequency is not None) and (not frequency.occurs(session.start.date())):
			entry = menu.addAction(t("Schedule a session"))
			entry.triggered.connect(lambda _ticked=False: self._schedule(session))
			return menu
		if session.start.date() in session.event.skipped_list:
			entry = menu.addAction(t("Reinstate this session"))
			entry.triggered.connect(lambda _ticked=False: self._reinstate(session))
			return menu
		entry = menu.addAction(t("Cancel this session"))
		entry.triggered.connect(lambda _ticked=False: self._cancel(session))
		return menu

	def _weeks_menu(self, position: QPoint) -> None:
		menu = self.week_menu(self.weeks.rowAt(position.y()))
		if menu is not None:
			menu.exec(self.weeks.viewport().mapToGlobal(position))

	def _reread(self, text: str) -> None:
		"""La grille a changé : l'événement relu, ses semaines remontrées, la barre d'état l'annonce."""
		if self.identifier is not None:
			with self.connection.transaction():
				self.saved_event = grid.read_event(self.connection, self.identifier)
		self._fill_weeks()
		self.modified_grid.emit(text)

	def _cancel(self, session: sessions.Session) -> None:
		with self.connection.transaction():
			sessions.skip(self.connection, session)
		self._reread(
			t("Session of “{name}” of {day} cancelled.").format(name=session.event.name, day=_day(session.start))
		)

	def _reinstate(self, session: sessions.Session) -> None:
		with self.connection.transaction():
			sessions.reinstate(self.connection, session)
		self._reread(
			t("Session of “{name}” of {day} reinstated.").format(name=session.event.name, day=_day(session.start))
		)

	def _schedule(self, session: sessions.Session) -> None:
		"""Une copie ponctuelle de l'événement, une semaine où il ne joue pas, sauf si elle chevaucherait un événement
		de même priorité."""
		now = self.clock.now()
		name, day = session.event.name, _day(session.start)
		with self.connection.transaction():
			found = sessions.moved_overlap(self.connection, session, session.start, now)
			if found is None:
				copy = sessions.moved_name(
					self.connection, t("{name} (session scheduled on {day})").format(name=name, day=day)
				)
				sessions.schedule(self.connection, session, copy)
		if found is not None:
			other, instant = found
			self.weeks_note.setText(
				t("Session not scheduled: it would overlap “{other}” on {day}.").format(
					other=other.name, day=_day(instant)
				)
			)
			return
		self._reread(t("Session of “{name}” scheduled on {day}.").format(name=name, day=day))

	# ─── Écriture ──────────────────────────────────────────

	def alternation(self) -> rotation.Alternation:
		"""L'alternance montrée ; les choix des dates qui ne sont pas montrées, à venir, sont gardés."""
		candidates = []
		for identifier, _name in self.chosen_candidates():
			candidates.append(identifier)
		ranks: dict[int, int | None] = {}
		for rank, box in enumerate(self.rank_boxes(), start=1):
			ranks[rank] = box.currentData()
		choices: dict[date, int] = {}
		today = grid.wall_hour(self.clock.now()).date()
		for day, chosen in self.kept_choices.items():
			if (day >= today) and (day not in self.days):
				choices[day] = chosen
		for day, box in zip(self.days, self.coming_boxes, strict=True):
			if box.currentData() is not None:
				choices[day] = int(box.currentData())
		return rotation.Alternation(tuple(candidates), ranks, choices, self.chosen_mode())

	def write(self, identifier: int) -> None:
		if self.chosen_recurrence() == WEEKLY:
			queries.write(self.connection, identifier, None)
			return
		if not self.weekdays:
			raise Refusal(t("Tick a day of the week: the event recurs on the days of the recurrence."), self.recurrence)
		frequency = self.chosen_frequency()
		if frequency is not None:
			queries.write(self.connection, identifier, frequency.stored())
			return
		found = self.alternation()
		if not found.candidates:
			raise Refusal(t("Choose at least one show that shares the slot."), self.candidates)
		queries.write(self.connection, identifier, self._created(found, identifier).stored())

	def _created(self, found: rotation.Alternation, meta: int) -> rotation.Alternation:
		"""Les émissions à créer qui sont cochées, créées sur le créneau : leurs identifiants à la place des
		provisoires."""
		real: dict[int, int] = {}
		for provisional, name in self.to_create.items():
			if provisional in found.candidates:
				real[provisional] = queries.create(self.connection, name, meta)

		def actual(value: int | None) -> int | None:
			if value is None:
				return None
			return real.get(value, value)

		candidates = []
		for candidate in found.candidates:
			candidates.append(real.get(candidate, candidate))
		ranks: dict[int, int | None] = {}
		for rank, chosen in found.rotation.items():
			ranks[rank] = actual(chosen)
		choices: dict[date, int] = {}
		for day, chosen_day in found.choices.items():
			choices[day] = real.get(chosen_day, chosen_day)
		return rotation.Alternation(tuple(candidates), ranks, choices, found.mode)


def _weekday(event: grid.Event | None) -> int | None:
	"""Le jour de l'événement, s'il n'en a qu'un : celui de ses jours, ou de sa seule occurrence."""
	if event is None:
		return None
	if len(event.days) == 1:
		(day,) = tuple(event.days)
		return day
	if (not event.days) and (event.start is not None):
		return grid.wall_hour(event.start).weekday()
	return None


def _day(moment: datetime) -> str:
	"""« mercredi 9 décembre »."""
	return day_and_month(moment.date())

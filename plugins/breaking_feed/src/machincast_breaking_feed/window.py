"""La fenêtre de l'imprévu vers un feed, dans Machin interface (https://github.com/dascritch/machincast/issues/473).

Elle fait choisir le nom interne de l'imprévu, son titre public, le feed, parmi ceux qu'un stream actif suit, et la
durée : jusqu'à la prochaine émission ou le prochain spécial, sur sept jours, pendant quelques heures, ou jusqu'à la
coupure du feed. Pour vérifier le feed avant de couper, elle l'écoute sans le jouer (machincast_breaking_feed.probe) :
son VU-mètre, et le remplissage de sa mémoire tampon ; « Pré-écoute » l'ouvre dans la pré-écoute de l'interface.

« Couper vers le feed » crée l'imprévu (machincast_breaking_feed.queries.create), dans une transaction, au rôle
machincast_interface : il commence à l'instant, à la seconde, et sa liste est le stream du feed. Machin player relit
aussitôt la grille, et la barre d'état l'annonce. Un nom vide, ou déjà pris, est refusé, et rien n'est créé.
"""

from collections.abc import Callable
from datetime import datetime, timedelta

import psycopg
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
	QButtonGroup,
	QComboBox,
	QDialog,
	QDoubleSpinBox,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QRadioButton,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.i18n import date_and_hour, decimal
from machincast.interface.vu_meter import VuMeter
from machincast.shared import grid
from machincast.shared.grid import Priority
from machincast_breaking_feed import queries
from machincast_breaking_feed.probe import Probe
from machincast_breaking_feed.texts import t

SHOWS = (Priority.SHOW, Priority.SPECIAL)
"""Ce qu'est la prochaine émission : une émission ou un spécial."""
DEFAULT_HOURS = 1.0


def _seconds(value: float) -> str:
	return decimal(f"{value:g}")


class BreakingWindow(QDialog):
	"""Couper l'antenne vers un feed, en imprévu."""

	def __init__(
		self,
		connection: queries.Connection,
		clock: Clock,
		modified_grid: Callable[[], None],
		announce: Callable[[str], None],
		preview: Callable[[int], None],
		parent: QWidget | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName("breaking_feed")
		self.setWindowTitle(t("Breaking event towards a feed"))
		self.connection = connection
		self.clock = clock
		self.modified_grid = modified_grid
		self.announce = announce
		self.ask_preview = preview
		self.next_show: datetime | None = None
		self._named = False
		"""Le nom a été écrit : il ne suit plus le feed choisi."""
		self.name = QLineEdit(self)
		self.name.setObjectName("name")
		self.public_name = QLineEdit(self)
		self.public_name.setObjectName("public_name")
		self.feed = QComboBox(self)
		self.feed.setObjectName("feed")
		self.preview_button = QPushButton(t("Pre-listen"), self)
		self.preview_button.setObjectName("preview")
		self.vu_meter = VuMeter(self)
		self.vu_meter.setObjectName("vu_meter")
		self.vu_meter.setMinimumHeight(40)
		self.buffer = QLabel(self)
		self.buffer.setObjectName("buffer")
		self.until_show = QRadioButton(t("Until the next show"), self)
		self.during = QRadioButton(t("For"), self)
		self.hours = QDoubleSpinBox(self)
		self.hours.setRange(0.25, 24)
		self.hours.setSingleStep(0.25)
		self.hours.setSuffix(t(" hours"))
		self.hours.setValue(DEFAULT_HOURS)
		self.until_cut = QRadioButton(t("Until the feed stops"), self)
		self.durations = QButtonGroup(self)
		for button in (self.until_show, self.during, self.until_cut):
			self.durations.addButton(button)
		self.message = QLabel(
			t(
				"The breaking event goes before every other event, at once: its list is the stream of the feed."
				" Without end, the antenna comes back to what is under it when the stream stops."
			),
			self,
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.confirm = QPushButton(t("Cut towards the feed"), self)
		self.confirm.setObjectName("confirm")
		self.cancel = QPushButton(t("Cancel"), self)
		self.probe = Probe(self)
		self._layout()
		self.name.textEdited.connect(self._name_written)
		self.feed.currentIndexChanged.connect(self._follow_feed)
		self.preview_button.clicked.connect(self._preview)
		self.hours.valueChanged.connect(lambda: self.during.setChecked(True))
		self.probe.changed.connect(self._show_probe)
		self.confirm.clicked.connect(self.cut)
		self.cancel.clicked.connect(self.reject)
		self._read()

	def _layout(self) -> None:
		form = QFormLayout()
		form.addRow(t("Name"), self.name)
		form.addRow(t("Public title"), self.public_name)
		line = QHBoxLayout()
		line.addWidget(self.feed, 1)
		line.addWidget(self.preview_button)
		form.addRow(t("Feed"), line)
		form.addRow("", self.vu_meter)
		form.addRow("", self.buffer)
		durations = QVBoxLayout()
		durations.addWidget(self.until_show)
		during = QHBoxLayout()
		during.addWidget(self.during)
		during.addWidget(self.hours)
		during.addStretch()
		durations.addLayout(during)
		durations.addWidget(self.until_cut)
		form.addRow(t("On air"), durations)
		layout = QVBoxLayout(self)
		layout.addLayout(form)
		layout.addWidget(self.message)
		buttons = QHBoxLayout()
		buttons.addStretch()
		buttons.addWidget(self.cancel)
		buttons.addWidget(self.confirm)
		layout.addLayout(buttons)

	# ─── Lecture ───────────────────────────────────────────

	def _read(self) -> None:
		"""Les feeds qu'un stream actif suit, et la prochaine émission."""
		try:
			with self.connection.transaction():
				found = queries.feeds(self.connection)
				events = grid.read_grid(self.connection)
		except psycopg.Error as error:
			self._refuse(t("Without database: {error}").format(error=error))
			return
		for identifier, name, stream, address, buffer in found:
			self.feed.addItem(str(name), (int(identifier), int(stream), str(address), float(buffer)))
		self._offer_show(events)
		if found == []:
			self._refuse(t("No feed has an active stream."))
			return
		self._follow_feed()

	def _offer_show(self, events: list[grid.Event]) -> None:
		"""« Jusqu'à la prochaine émission », choisi par défaut, s'il y en a une dans les sept jours ; sinon,
		pendant DEFAULT_HOURS."""
		shows = []
		for event in events:
			if event.priority in SHOWS:
				shows.append(event)
		now = self.clock.now()
		following = grid.following_event(shows, now)
		if (following is None) or (following.start is None):
			self.until_show.setEnabled(False)
			self.until_show.setToolTip(t("No show within seven days."))
			self.during.setChecked(True)
			return
		# L'heure murale de la grille, rendue avec le fuseau du poste.
		self.next_show = following.start.astimezone()
		wall = grid.wall_hour(following.start)
		if wall.date() == grid.wall_hour(now).date():
			text = t("Until the next show, “{name}”, at {hour}").format(name=following.event.name, hour=f"{wall:%H:%M}")
		else:
			text = t("Until the next show, “{name}”, on {moment}").format(
				name=following.event.name, moment=date_and_hour(wall)
			)
		self.until_show.setText(text)
		self.until_show.setChecked(True)

	def _name_written(self) -> None:
		self._named = True

	def chosen(self) -> tuple[int, int, str, float] | None:
		"""Le feed choisi : son identifiant, son stream, l'adresse du stream et sa mémoire tampon."""
		data = self.feed.currentData()
		if not isinstance(data, tuple):
			return None
		return data

	def _follow_feed(self) -> None:
		"""Le feed choisi s'écoute ; le nom suit son nom, tant qu'il n'a pas été écrit."""
		chosen = self.chosen()
		if chosen is None:
			return
		if not self._named:
			self.name.setText(t("Breaking {feed}").format(feed=self.feed.currentText()))
		_identifier, _stream, address, buffer = chosen
		self.probe.listen(address, buffer)

	def _show_probe(self) -> None:
		self.vu_meter.display(self.probe.levels, self.probe.peaks)
		probe = self.probe
		text = ""
		if probe.error is not None:
			text = t("The stream does not answer: {error}").format(error=probe.error)
		else:
			if probe.filling is not None:
				text = t("Buffer: {filling} % of {seconds} s").format(
					filling=probe.filling, seconds=_seconds(probe.buffer)
				)
		self.buffer.setText(text)

	def _preview(self) -> None:
		chosen = self.chosen()
		if chosen is not None:
			self.ask_preview(chosen[1])

	def _refuse(self, text: str) -> None:
		self.message.setText(text)
		if self.feed.count() == 0:
			self.confirm.setEnabled(False)
			self.preview_button.setEnabled(False)

	# ─── Création ──────────────────────────────────────────

	def _end(self, start: datetime) -> datetime | None:
		if (self.until_show.isChecked()) and (self.next_show is not None):
			return self.next_show
		if self.during.isChecked():
			return start + timedelta(hours=self.hours.value())
		return None

	def cut(self) -> bool:
		"""Crée l'imprévu, fait relire la grille à Machin player, et l'annonce ; refusé, la fenêtre dit pourquoi."""
		chosen = self.chosen()
		name = self.name.text().strip()
		if chosen is None:
			self._refuse(t("No feed has an active stream."))
			return False
		if name == "":
			self._refuse(t("Give the breaking event a name."))
			return False
		public_name = (self.public_name.text().strip()) or (None)
		start = self.clock.now().replace(microsecond=0)
		try:
			with self.connection.transaction():
				if queries.name_taken(self.connection, name):
					self._refuse(t("The name “{name}” is already taken.").format(name=name))
					return False
				queries.create(self.connection, (name, public_name), start, self._end(start), chosen[1])
		except psycopg.Error as error:
			self._refuse(t("Without database: {error}").format(error=error))
			return False
		self.modified_grid()
		self.announce(
			t("The breaking event “{name}” takes the antenna, on the feed “{feed}”.").format(
				name=name, feed=self.feed.currentText()
			)
		)
		self.accept()
		return True

	def done(self, result: int) -> None:
		"""Fermée, la fenêtre n'écoute plus le feed."""
		self.probe.halt()
		super().done(result)

	def closeEvent(self, event: QCloseEvent) -> None:
		self.probe.halt()
		super().closeEvent(event)

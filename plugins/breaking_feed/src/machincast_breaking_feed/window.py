"""La fenêtre de l'imprévu vers un feed, dans Machin interface (https://github.com/dascritch/machincast/issues/473).

Elle fait choisir le titre public de l'émission, le feed, parmi tous ceux en base, et la durée : jusqu'à la prochaine
émission ou le prochain spécial, sur sept jours, pendant quelques heures, ou jusqu'à la coupure du feed. Pour vérifier
le feed avant de couper, elle l'écoute sans le jouer (machincast_breaking_feed.probe) : son VU-mètre, et le remplissage
de sa mémoire tampon ; « Pré-écoute » l'ouvre dans la pré-écoute de l'interface.

« Couper vers le feed » crée l'imprévu, en une transaction du dépôt du plugin
(machincast_breaking_feed.breakings_repository) : il commence à l'instant, à la seconde, et sa liste est le stream actif du feed, créé au besoin,
titré du nom du feed ; la pré-écoute aussi le crée au besoin. Son nom interne n'est pas demandé : « Breaking feed »
suivi de la date et de l'heure ISO de son début, numéroté s'il est déjà pris
(https://github.com/dascritch/machincast/issues/725). Machin player relit aussitôt la grille, et la barre d'état
l'annonce, sous le titre public, sinon le nom interne.
"""

from collections.abc import Callable, Iterable
from datetime import datetime, timedelta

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
from machincast.configuration import Audio
from machincast.i18n import date_and_hour, decimal
from machincast.interface import forms
from machincast.interface.display import NUMBERS
from machincast.interface.vu_meter import VuMeter
from machincast.plugins.repository import Opener, Unreachable
from machincast.shared import grid
from machincast_breaking_feed.breaking import Breaking, Feed, free_name, next_show
from machincast_breaking_feed.breakings_repository import BreakingsRepository
from machincast_breaking_feed.probe import Probe
from machincast_breaking_feed.texts import t

DEFAULT_HOURS = 1.0

Requests = tuple[Callable[[], None], Callable[[str], None], Callable[[int], None]]
"""Ce que la fenêtre demande à l'interface : relire la grille, annoncer dans la barre d'état, pré-écouter un sonore."""


def _seconds(value: float) -> str:
	return decimal(f"{value:g}")


class BreakingWindow(QDialog):
	"""Couper l'antenne vers un feed, en imprévu."""

	def __init__(
		self,
		open_breakings: Opener[BreakingsRepository],
		clock: Clock,
		audio: Audio,
		requests: Requests,
		parent: QWidget | None = None,
	) -> None:
		super().__init__(parent)
		self.setObjectName("breaking_feed")
		self.setWindowTitle(t("Breaking event towards a feed"))
		self.open_breakings = open_breakings
		self.clock = clock
		self.audio = audio
		self.modified_grid, self.announce, self.ask_preview = requests
		self.next_show: datetime | None = None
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
		self.hours.setLocale(NUMBERS)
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
		self.cancel = QPushButton(t("Cancel the breaking event"), self)
		self.probe = Probe(self)
		self._layout()
		self.feed.currentIndexChanged.connect(self._follow_feed)
		self.preview_button.clicked.connect(self._preview)
		self.hours.valueChanged.connect(lambda: self.during.setChecked(True))
		self.probe.changed.connect(self._show_probe)
		self.confirm.clicked.connect(self.cut)
		self.cancel.clicked.connect(self.reject)
		self._read()

	def _layout(self) -> None:
		form = QFormLayout()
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
		forms.align(self)

	# ─── Lecture ───────────────────────────────────────────

	def _read(self) -> None:
		"""Les feeds, et la prochaine émission."""
		try:
			with self.open_breakings() as repository:
				feeds, events = repository.feeds(), repository.grid()
		except Unreachable as error:
			self._refuse(t("Without database: {error}").format(error=error))
			return
		for feed in feeds:
			self.feed.addItem(feed.name, feed)
		self._offer_show(events)
		if feeds == []:
			self._refuse(t("No feed in the database."))
			return
		self._follow_feed()

	def _offer_show(self, events: Iterable[grid.Event]) -> None:
		"""« Jusqu'à la prochaine émission », choisi par défaut, s'il y en a une dans les sept jours ; sinon,
		pendant DEFAULT_HOURS."""
		now = self.clock.now()
		following = next_show(events, now)
		if following is None:
			self.until_show.setEnabled(False)
			self.until_show.setToolTip(t("No show within seven days."))
			self.during.setChecked(True)
			return
		name, start = following
		# L'heure murale de la grille, rendue avec le fuseau du poste.
		self.next_show = start.astimezone()
		wall = grid.wall_hour(start)
		if wall.date() == grid.wall_hour(now).date():
			text = t("Until the next show, “{name}”, at {hour}").format(name=name, hour=f"{wall:%H:%M}")
		else:
			text = t("Until the next show, “{name}”, on {moment}").format(name=name, moment=date_and_hour(wall))
		self.until_show.setText(text)
		self.until_show.setChecked(True)

	def chosen(self) -> Feed | None:
		data = self.feed.currentData()
		if not isinstance(data, Feed):
			return None
		return data

	def _follow_feed(self) -> None:
		"""Le feed choisi s'écoute."""
		chosen = self.chosen()
		if chosen is None:
			return
		self.probe.listen(chosen.address, chosen.buffer, self.audio)

	def _show_probe(self) -> None:
		self.vu_meter.display(self.probe.levels, self.probe.peaks)
		probe = self.probe
		text = ""
		if probe.error is not None:
			text = t("The stream does not answer: {error}").format(error=probe.error)
		else:
			if probe.input:
				text = t("Audio input, without buffer")
			if probe.filling is not None:
				text = t("Buffer: {filling} % of {seconds} s").format(
					filling=probe.filling, seconds=_seconds(probe.buffer)
				)
		self.buffer.setText(text)

	def _stream(self) -> int | None:
		"""Le stream actif du feed choisi, créé au besoin, dans sa propre transaction ; None sans base."""
		chosen = self.chosen()
		if chosen is None:
			return None
		try:
			with self.open_breakings() as repository:
				return repository.stream_of(chosen)
		except Unreachable as error:
			self._refuse(t("Without database: {error}").format(error=error))
			return None

	def _preview(self) -> None:
		stream = self._stream()
		if stream is not None:
			self.ask_preview(stream)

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
		if chosen is None:
			self._refuse(t("No feed in the database."))
			return False
		public_name = (self.public_name.text().strip()) or (None)
		# L'instant exact : arrondi à la seconde, il précéderait un sonore commencé dans la même seconde, et ne le
		# couperait pas (https://github.com/dascritch/machincast/issues/1039).
		start = self.clock.now()
		try:
			with self.open_breakings() as repository:
				name = free_name(repository.name_taken, start)
				repository.create(Breaking(name, public_name, start, self._end(start), chosen))
		except Unreachable as error:
			self._refuse(t("Without database: {error}").format(error=error))
			return False
		self.modified_grid()
		self.announce(
			t("The breaking event “{name}” takes the antenna, on the feed “{feed}”.").format(
				name=(public_name) or (name), feed=chosen.name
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

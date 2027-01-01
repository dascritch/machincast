"""La fenêtre du plugin, menu « Plugins » (point « interface.plugin_window ») : la frise de l'onglet Antenne prend, ou non, la
couleur de la banque du sonore (https://github.com/dascritch/machincast/issues/1312). La case s'enregistre aussitôt."""

from collections.abc import Callable

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QCheckBox, QLabel, QVBoxLayout, QWidget

from machincast.plugins.repository import Opener, Unreachable
from machincast_color_the_banks.banks_repository import ColoursRepository
from machincast_color_the_banks.texts import t


class ColoursSettings(QWidget):
	def __init__(
		self, open_colours: Opener[ColoursRepository], written: Callable[[], None], parent: QWidget | None = None
	) -> None:
		super().__init__(parent)
		self.setObjectName("color_the_banks")
		self.open_colours = open_colours
		self.written = written
		self.message = QLabel(
			t("The colour of a bank is chosen in its card. The tables show it in the cells of the bank.")
		)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.timeline = QCheckBox(t("Colour the timeline of the On-air tab too"))
		self.timeline.setObjectName("timeline")
		note = QLabel(t("If the plugin “Spectrum wave” is enabled, the timeline keeps its colours."))
		note.setWordWrap(True)
		layout = QVBoxLayout(self)
		for widget in (self.message, self.timeline, note):
			layout.addWidget(widget)
		try:
			with open_colours() as repository:
				self.timeline.setChecked(repository.on_timeline())
		except Unreachable as error:
			self.message.setText(t("The colours cannot be read: {error}").format(error=error))
			self.timeline.setEnabled(False)
		self.timeline.toggled.connect(self._save)

	def _save(self, on: bool) -> None:  # noqa: FBT001  # signal de Qt, qui passe sa valeur par position
		try:
			with self.open_colours() as repository:
				repository.colour_timeline(on=on)
		except Unreachable as error:
			self.message.setText(t("The colour of the timeline cannot be saved: {error}").format(error=error))
			with QSignalBlocker(self.timeline):
				self.timeline.setChecked(not on)
		self.written()

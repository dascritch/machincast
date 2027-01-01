"""La couleur d'une banque, dans sa fiche (https://github.com/dascritch/machincast/issues/1312), par le point
« interface.bank_card » (https://github.com/dascritch/machincast/issues/591).

La section, cachée, ne prend pas de place sous la fiche : elle ajoute la ligne « Couleur » à son formulaire, sous le mode. Un
bouton, peint de la couleur, ouvre le sélecteur ; un autre la retire.
"""

from collections.abc import Callable
from typing import cast

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QColorDialog, QFormLayout, QHBoxLayout, QLabel, QPushButton, QWidget

from machincast.interface import intents
from machincast.interface.card import CardSection
from machincast.shared.colours import readable_text
from machincast_color_the_banks.banks_repository import ColoursRepository
from machincast_color_the_banks.texts import t


def choose_colour(parent: QWidget, current: str) -> str | None:
	"""La couleur choisie dans le sélecteur de Qt, ou None s'il est annulé."""
	chosen = QColorDialog.getColor(QColor(current), parent, t("Colour of the bank"))
	if not chosen.isValid():
		return None
	return chosen.name()


class ColourSection(CardSection):
	def __init__(
		self,
		repository: ColoursRepository,
		form: QFormLayout,
		above: QWidget,
		written: Callable[[], None],
		parent: QWidget | None = None,
	) -> None:
		"""La ligne va dans form, sous le champ above ; written est appelé après l'écriture."""
		super().__init__(parent)
		self.setObjectName("color_the_banks")
		self.hide()
		self.repository = repository
		self.written = written
		self.colour = ""
		"""« #rrggbb » ; vide, la banque n'en a pas."""
		field = QWidget(form.parentWidget())
		self.choice = QPushButton(field)
		self.choice.setObjectName("bank_colour")
		self.choice.setToolTip(t("The colour of the bank in the tables"))
		self.choice.clicked.connect(self._choose)
		self.removal = QPushButton(intents.label(intents.REMOVE, t("Remove the colour")), field)
		self.removal.setObjectName("remove_bank_colour")
		self.removal.clicked.connect(lambda: self._change(""))
		line = QHBoxLayout(field)
		line.setContentsMargins(0, 0, 0, 0)
		line.addWidget(self.choice)
		line.addWidget(self.removal)
		line.addStretch()
		caption = QLabel(t("Co&lour"), form.parentWidget())
		caption.setBuddy(self.choice)
		row, _role = cast(tuple[int, object], form.getWidgetPosition(above))
		form.insertRow(row + 1, caption, field)

	def read(self, identifier: int | None) -> None:
		found = None
		if identifier is not None:
			found = self.repository.colour(identifier)
		self._show((found) or (""))

	def write(self, identifier: int) -> None:
		self.repository.write_colour(identifier, (self.colour) or (None))
		self.written()

	def _show(self, colour: str) -> None:
		self.colour = colour
		self.choice.setText((colour) or (t("Choose…")))
		self.removal.setHidden(colour == "")
		style = ""
		if colour != "":
			style = f"QPushButton {{ background: {colour}; color: {readable_text(colour)}; }}"
		self.choice.setStyleSheet(style)

	def _change(self, colour: str) -> None:
		self._show(colour)
		self.changed.emit()

	def _choose(self) -> None:
		chosen = choose_colour(self.choice, self.colour)
		if chosen is not None:
			self._change(chosen)

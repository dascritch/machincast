"""Le titrage public (https://github.com/dascritch/machincast/issues/374) : le masquage de l'artiste et du titre et le nom
public, que les fiches n'offrent que si un plugin active cette fonction.

Un nom public est un texte fixe, ou un format qui cite {artiste} ou {titre}
(https://github.com/dascritch/machincast/issues/170, machincast.shared.public_text). Sous ces champs, un aperçu dit ce que
liront les auditeurs d'un sonore fictif ; l'icône d'aide du nom public ouvre une fenêtre d'exemples à reprendre.
"""

from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
	QComboBox,
	QDialog,
	QFormLayout,
	QGridLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QVBoxLayout,
	QWidget,
)

from machincast.configuration import Metadata
from machincast.i18n import _
from machincast.interface import icons, scrolling
from machincast.shared.public_text import fixed_name, shown_text

ARTIST = _("The Electric Waffles")
TITLE = _("Midnight Coffee")
"""Le sonore fictif de l'aperçu et des exemples."""
STATION = Metadata(hide=False, public_text=_("(public text of the station)"))
HIDDEN = 1
"""Le rang de « Masqués » dans le choix du masquage de chaque fiche."""
PREVIEW = _("Preview")
HELP = _("Help on the public name: fixed text or format")
EXPLANATION = _(
	"The public name is either:\n"
	"• a fixed text: listeners read it instead of a hidden artist and title;\n"
	"• a format, which quotes {{artist}} or {{title}}: it lays out the artist and the title when they are shown. It is never"
	" used when they are hidden.\n\n"
	"The first format that fits is used: that of the event, then of the sequence, then of the bank. It fits when the sound"
	" has everything it quotes.\n\n"
	"Examples, and what listeners read:"
).format()
EXAMPLES = (
	_("♪ {{artist}} - {{title}} - My Station").format(),
	_("{{title}}, by {{artist}}").format(),
	_("The Morning Show: {{title}}").format(),
	_("The Morning Show"),
)
"""Des formats, puis un texte fixe. Les accolades à montrer sont doublées dans les messages, comme pour tout format."""
USE = _("Use")
OPENING_WIDTH = 620
"""Pixels de la fenêtre d'aide à son ouverture, au moins."""


def conceal(offered: frozenset[str], form: QFormLayout, *fields: QWidget) -> None:
	"""Cache les lignes du formulaire de ces champs, sauf si la fonction « public_titles » est offerte ; leurs valeurs
	sont lues et réécrites telles quelles."""
	if "public_titles" not in offered:
		for field in fields:
			form.setRowVisible(field, False)


def offer(offered: frozenset[str], form: QFormLayout, public_name: QLineEdit, hiding: QComboBox) -> None:
	"""Le nom public et le masquage d'une fiche, avec leur aperçu et leur aide ; cachés sans la fonction."""
	preview = Preview(public_name, hiding)
	position = cast("tuple[int, QFormLayout.ItemRole]", form.getWidgetPosition(hiding))
	form.insertRow(position[0] + 1, PREVIEW, preview)
	action = QAction(icons.icon("help"), HELP, public_name)
	action.triggered.connect(lambda: Help(public_name).show())
	public_name.addAction(action, QLineEdit.ActionPosition.TrailingPosition)
	conceal(offered, form, public_name, hiding, preview)


def _plain(text: str, parent: QWidget) -> QLabel:
	"""Un texte à copier, montré tel quel, sans y lire de HTML."""
	label = QLabel(text, parent)
	label.setTextFormat(Qt.TextFormat.PlainText)
	label.setWordWrap(True)
	label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
	return label


class Preview(QLabel):
	"""Ce que liront les auditeurs du sonore fictif, selon ce que la fiche montre."""

	def __init__(self, public_name: QLineEdit, hiding: QComboBox) -> None:
		super().__init__()
		self.setObjectName("public_preview")
		self.setTextFormat(Qt.TextFormat.PlainText)
		self.setWordWrap(True)
		self.public_name = public_name
		self.hiding = hiding
		public_name.textChanged.connect(self.refresh)
		hiding.currentIndexChanged.connect(self.refresh)
		self.refresh()

	def refresh(self) -> None:
		hidden = self.hiding.currentIndex() == HIDDEN
		self.setText(shown_text(ARTIST, TITLE, [self.public_name.text()], [hidden], STATION))


class Help(QDialog):
	"""Les deux sortes de nom public, et des exemples à copier, ou à reprendre d'un clic."""

	def __init__(self, public_name: QLineEdit) -> None:
		super().__init__(public_name.window())
		self.setObjectName("public_name_help")
		self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
		self.setWindowTitle(HELP)
		self.public_name = public_name
		self.explanation = _plain(EXPLANATION, self)
		self.examples = QGridLayout()
		self.examples.setColumnStretch(0, 1)
		self.examples.setColumnStretch(1, 1)
		for row, example in enumerate(EXAMPLES):
			read = shown_text(ARTIST, TITLE, [example], [fixed_name(example) is not None], STATION)
			use = QPushButton(USE, self)
			use.clicked.connect(lambda _checked, text=example: self._use(text))
			self.examples.addWidget(_plain(example, self), row, 0)
			self.examples.addWidget(_plain(read, self), row, 1)
			self.examples.addWidget(use, row, 2)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.explanation)
		arrangement.addLayout(self.examples)
		arrangement.addStretch()
		scrolling.Fitted(self, OPENING_WIDTH)

	def _use(self, example: str) -> None:
		self.public_name.setText(example)
		self.close()

"""Le titrage public (https://github.com/dascritch/machincast/issues/374) : le masquage de l'artiste et du titre et le nom
public, que les fiches n'offrent que si un plugin active cette fonction.

Un nom public est un texte fixe, ou un format qui cite {artiste} ou {titre}
(https://github.com/dascritch/machincast/issues/170, machincast.shared.public_text). Sous ces champs, un aperçu dit ce que
liront les auditeurs d'un sonore fictif ; l'icône d'aide du nom public ouvre une fenêtre d'exemples à reprendre. Le format
général, celui de tous les sonores, se règle de même dans la fenêtre du plugin (SoundsFormat).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import cast

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QHideEvent
from PySide6.QtWidgets import (
	QComboBox,
	QDialog,
	QFormLayout,
	QGridLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QPushButton,
	QVBoxLayout,
	QWidget,
)

from machincast.configuration import Metadata
from machincast.i18n import _
from machincast.interface import icons, scrolling
from machincast.interface.public_format_repository import PublicFormatRepository
from machincast.interface.reading import read_or
from machincast.plugins.repository import Unreachable
from machincast.shared.public_text import fixed_name, shown_text

ARTIST = _("The Electric Waffles")
TITLE = _("Midnight Coffee")
"""Le sonore fictif de l'aperçu et des exemples."""
STATION = Metadata(hide=False, public_text=_("(public text of the station)"))
HIDDEN = 1
"""Le rang de « Masqués » dans le choix du masquage de chaque fiche."""
PREVIEW = _("Preview")
USE = _("Use")
MUST_QUOTE = _("The format must quote {{artist}} or {{title}}.").format()
OPENING_WIDTH = 620
"""Pixels de la fenêtre d'aide à son ouverture, au moins."""


@dataclass(frozen=True)
class Topic:
	"""Ce que dit l'aide d'un champ. Les accolades à montrer sont doublées dans les messages, comme pour tout format."""

	title: str
	explanation: str
	examples: tuple[str, ...]


FORMATS = (_("♪ {{artist}} - {{title}} - My Station").format(), _("{{title}}, by {{artist}}").format())
PUBLIC_NAME = Topic(
	_("Help on the public name: fixed text or format"),
	_(
		"The public name is either:\n"
		"• a fixed text: listeners read it instead of a hidden artist and title;\n"
		"• a format, which quotes {{artist}} or {{title}}: it lays out the artist and the title when they are shown. It"
		" is never used when they are hidden.\n\n"
		"The first format that fits is used: that of the event, then of the sequence, then of the bank, then that of the"
		" “Public titling” plugin, for all sounds. It fits when the sound has everything it quotes.\n\n"
		"Examples, and what listeners read:"
	).format(),
	(*FORMATS, _("The Morning Show: {{title}}").format(), _("The Morning Show")),
)
SOUNDS = Topic(
	_("Help on the format of the sounds"),
	_(
		"This format quotes {{artist}} or {{title}}, and lays out the artist and the title of all sounds when they are"
		" shown. It is never used when they are hidden.\n\n"
		"The format of an event, of a sequence or of a bank, its public name, comes before this one.\n\n"
		"Examples, and what listeners read:"
	).format(),
	FORMATS,
)


def conceal(offered: frozenset[str], form: QFormLayout, *fields: QWidget) -> None:
	"""Cache les lignes du formulaire de ces champs, sauf si la fonction « public_titles » est offerte ; leurs valeurs
	sont lues et réécrites telles quelles."""
	if "public_titles" not in offered:
		for field in fields:
			form.setRowVisible(field, False)


def offer(
	offered: frozenset[str],
	form: QFormLayout,
	public_name: QLineEdit,
	hiding: QComboBox,
	public_format: PublicFormatRepository,
) -> None:
	"""Le nom public et le masquage d'une fiche, avec leur aperçu et leur aide ; cachés sans la fonction."""
	general = _read(public_format)

	def read_text() -> str:
		hidden = hiding.currentIndex() == HIDDEN
		return shown_text(ARTIST, TITLE, [public_name.text(), general], [hidden], STATION)

	preview = Preview(read_text)
	public_name.textChanged.connect(preview.refresh)
	hiding.currentIndexChanged.connect(preview.refresh)
	position = cast("tuple[int, QFormLayout.ItemRole]", form.getWidgetPosition(hiding))
	form.insertRow(position[0] + 1, PREVIEW, preview)
	_add_help(public_name, PUBLIC_NAME)
	conceal(offered, form, public_name, hiding, preview)


def _read(public_format: PublicFormatRepository) -> str:
	return read_or("", public_format.sounds_format, _("formats of the sounds"))


def _add_help(field: QLineEdit, topic: Topic) -> None:
	"""L'icône d'aide, au bout du champ."""
	action = QAction(icons.icon("help"), topic.title, field)
	action.triggered.connect(lambda: Help(field, topic).show())
	field.addAction(action, QLineEdit.ActionPosition.TrailingPosition)


def _plain(text: str, parent: QWidget) -> QLabel:
	"""Un texte à copier, montré tel quel, sans y lire de HTML."""
	label = QLabel(text, parent)
	label.setTextFormat(Qt.TextFormat.PlainText)
	label.setWordWrap(True)
	label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
	return label


class Preview(QLabel):
	"""Ce que liront les auditeurs du sonore fictif, selon ce que l'écran montre."""

	def __init__(self, read_text: Callable[[], str]) -> None:
		super().__init__()
		self.setObjectName("public_preview")
		self.setTextFormat(Qt.TextFormat.PlainText)
		self.setWordWrap(True)
		self.read_text = read_text
		self.refresh()

	def refresh(self) -> None:
		self.setText(self.read_text())


class Help(QDialog):
	"""Ce qu'accepte un champ, et des exemples à copier, ou à reprendre d'un clic. Elle disparaît avec son champ."""

	def __init__(self, field: QLineEdit, topic: Topic) -> None:
		super().__init__(field)
		self.setObjectName("public_name_help")
		self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
		self.setWindowTitle(topic.title)
		self.field = field
		self.explanation = _plain(topic.explanation, self)
		self.examples = QGridLayout()
		self.examples.setColumnStretch(0, 1)
		self.examples.setColumnStretch(1, 1)
		for row, example in enumerate(topic.examples):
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
		self.field.setText(example)
		self.close()


class SoundsFormat(QWidget):
	"""Le format général, dans la fenêtre du plugin : il met en forme les sonores dont ni l'événement, ni la séquence, ni
	la banque n'ont de format qui convienne. La diffusion le prend au sonore suivant."""

	def __init__(self, public_format: PublicFormatRepository, parent: QWidget) -> None:
		super().__init__(parent)
		self.public_format = public_format
		self.field = QLineEdit(_read(public_format), self)
		self.field.setObjectName("sounds_format")
		self.preview = Preview(lambda: shown_text(ARTIST, TITLE, [self.field.text()], [], STATION))
		self.message = QLabel(self)
		self.message.setObjectName("message")
		self.message.setWordWrap(True)
		self.save_button = QPushButton(_("Save"), self)
		self.save_button.setEnabled(False)
		_add_help(self.field, SOUNDS)
		form = QFormLayout(self)
		form.addRow(_("Format of the sounds"), self.field)
		form.addRow(PREVIEW, self.preview)
		form.addRow(self.message)
		end = QHBoxLayout()
		end.addStretch()
		end.addWidget(self.save_button)
		form.addRow(end)
		self.field.textChanged.connect(self._edited)
		self.save_button.clicked.connect(self.save)

	def hideEvent(self, event: QHideEvent) -> None:
		"""L'aide se ferme avec la fenêtre."""
		for opened in self.findChildren(Help):
			opened.close()
		super().hideEvent(event)

	def _edited(self) -> None:
		self.preview.refresh()
		self.message.clear()
		self.save_button.setEnabled(True)

	def save(self) -> None:
		"""Un texte fixe est refusé : le texte public de la station en tient lieu."""
		text = self.field.text().strip()
		if fixed_name(text):
			self.message.setText(MUST_QUOTE)
			return
		try:
			self.public_format.keep_sounds_format(text)
		except Unreachable as error:
			self.message.setText(_("Settings not saved: {error}").format(error=error))
			return
		self.window().close()

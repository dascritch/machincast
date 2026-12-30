"""Les écrans vides de la prise en main (https://github.com/dascritch/machincast/issues/882).

Tant qu'aucun élément d'un genre n'existe, son onglet remplace son tableau, ou son écran, par une invitation centrée : un
texte qui dit à quoi sert le genre, et des boutons qui créent le premier élément. Chaque bouton demande, par `requested`,
un genre et un préréglage : « continuous » et « show » préremplissent la fiche d'un événement, rien n'est préréglé sinon.
"""

from dataclasses import dataclass

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.interface.intents import ADD, label

MAX_WIDTH = 640
"""La largeur du texte, en pixels : au-delà, les lignes se lisent mal."""


@dataclass(frozen=True)
class Button:
	"""Un bouton d'invitation : son texte, le genre de l'élément qu'il crée, et son préréglage."""

	text: str
	category: str
	preset: str = ""


@dataclass(frozen=True)
class Invitation:
	"""Ce que dit un écran vide : ses paragraphes, puis ses boutons."""

	paragraphs: tuple[str, ...]
	buttons: tuple[Button, ...]


ANTENNA = Invitation(
	(
		_(
			"To start building your antenna, you need at least one continuous programming thread, and probably a bank "
			"of sounds."
		),
		_("Where do you want to start?"),
	),
	(
		Button(label(ADD, _("Create a first event for the continuous programming")), "event", "continuous"),
		Button(label(ADD, _("Create a bank of sounds")), "bank"),
	),
)
EVENTS = Invitation(
	(
		_(
			"Here, you manage the events of your antenna. Your programming outside shows, the regular shows, the "
			"special events and the handling of technical incidents."
		),
		_("What do you want to create first?"),
	),
	(
		Button(label(ADD, _("The continuous programming")), "event", "continuous"),
		Button(label(ADD, _("A regular show")), "event", "show"),
		Button(label(ADD, _("A blank event")), "event"),
	),
)
BANKS = Invitation(
	(
		_(
			"Here, you manage the banks of sounds. A bank draws, randomly or not, in a group of sounds, usually placed "
			"in a directory."
		),
		_("When you call a bank in an event or a sequence, a single sound is broadcast."),
		_("To start, create at least one bank for your continuous programming."),
	),
	(Button(label(ADD, _("Create a bank")), "bank"),),
)
SEQUENCES = Invitation(
	(
		_(
			"Here, you manage the sequences, which build recurring and complex programming elements with sounds and "
			"banks. For example to chain a radio station identifier, then a partnership, then a show trailer."
		),
		_("If the feature interests you, start by creating a sequence."),
	),
	(Button(label(ADD, _("Create a sequence")), "sequence"),),
)
FEEDS = Invitation(
	(
		_("Here, you manage the insertion of external feeds, as streaming or as sound card inputs."),
		_("If the feature interests you, start by creating a feed."),
	),
	(Button(label(ADD, _("Create a feed")), "feed"),),
)
INVITATIONS = {"event": EVENTS, "bank": BANKS, "sequence": SEQUENCES, "feed": FEEDS}
"""L'invitation de la liste de chaque genre ; l'onglet Antenne a la sienne, ANTENNA."""


class EmptyScreen(QWidget):
	"""Une invitation, centrée au milieu de son onglet."""

	requested = Signal(str, str)
	"""Un bouton cliqué : le genre de l'élément à créer, et son préréglage."""

	def __init__(self, invitation: Invitation, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("empty_screen")
		outer = QVBoxLayout(self)
		outer.addStretch(1)
		outer.addLayout(self._text(invitation))
		row = QHBoxLayout()
		row.addStretch(1)
		for button in invitation.buttons:
			shown = QPushButton(button.text, self)
			shown.clicked.connect(
				lambda _ticked=False, button=button: self.requested.emit(button.category, button.preset)
			)
			row.addWidget(shown)
		row.addStretch(1)
		outer.addLayout(row)
		outer.addStretch(1)

	def _text(self, invitation: Invitation) -> QHBoxLayout:
		"""Les paragraphes, dans une colonne centrée de largeur limitée.

		Un paragraphe aligné seul dans le formulaire perd le calcul de sa hauteur selon sa largeur : le texte est écrasé
		(https://github.com/dascritch/machincast/issues/898). La colonne, elle, laisse chaque ligne prendre la hauteur
		que sa largeur demande."""
		column = QWidget(self)
		column.setMaximumWidth(MAX_WIDTH)
		lines = QVBoxLayout(column)
		for text in invitation.paragraphs:
			paragraph = QLabel(text, column)
			paragraph.setWordWrap(True)
			paragraph.setAlignment(Qt.AlignmentFlag.AlignCenter)
			lines.addWidget(paragraph)
		centered = QHBoxLayout()
		centered.addStretch(1)
		centered.addWidget(column, 4)
		centered.addStretch(1)
		return centered

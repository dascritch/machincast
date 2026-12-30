"""Choix d'éléments déjà en base, sonores ou banques, pour les ajouter à une fiche
(https://github.com/dascritch/machincast/issues/31, https://github.com/dascritch/machincast/issues/112).

La liste filtrable de ces éléments (machincast.interface.lists), où plusieurs lignes se sélectionnent à la fois ;
ouvrir une ligne (double-clic ou Entrée) la choisit et valide. L'ajout de nouveaux fichiers est l'affaire de
https://github.com/dascritch/machincast/issues/30.
"""

from dataclasses import dataclass

from PySide6.QtWidgets import QAbstractItemView, QDialog, QDialogButtonBox, QWidget

from machincast.i18n import _
from machincast.interface.intents import ADD, label
from machincast.interface.lists import List, Source
from machincast.interface.ui.choice import Ui_Choice


@dataclass(frozen=True)
class Texts:
	"""Ce que dit la fenêtre, selon qu'elle ajoute des éléments ou en choisit un seul."""

	title: str
	explanation: str
	accept: str
	cancel: str


SEVERAL = Texts(
	_("Add {plural}"),
	_("Choose among the {plural} already in the database (Ctrl or Shift to take several)."),
	label(ADD, _("Add")),
	_("Cancel the addition"),
)
ONE = Texts(
	_("Choose among the {plural}"),
	_("Choose one of the {plural} already in the database."),
	_("Choose"),
	_("Cancel the choice"),
)
MODES = {
	False: (SEVERAL, QAbstractItemView.SelectionMode.ExtendedSelection),
	True: (ONE, QAbstractItemView.SelectionMode.SingleSelection),
}


class Choice(QDialog):
	def __init__(
		self, source: Source, list_: List, remark: str = "", parent: QWidget | None = None, *, one: bool = False
	) -> None:
		"""list_ : la liste des éléments proposés, sans ses actions (machincast.interface.choice_postgres). remarque : ce
		que la fiche fait d'un élément qu'elle a déjà, à la suite de l'explication. one : un seul se choisit
		(https://github.com/dascritch/machincast/issues/1006)."""
		super().__init__(parent)
		self.ui = Ui_Choice()
		self.ui.setupUi(self)
		texts, mode = MODES[one]
		self.setWindowTitle(texts.title.format(plural=source.plural))
		explanation = texts.explanation.format(plural=source.plural)
		self.ui.explanation.setText(f"{explanation} {remark}".strip())
		self.list_ = list_
		self.list_.table.setSelectionMode(mode)
		self.ui.arrangement.insertWidget(1, self.list_)
		self.ui.buttons.button(QDialogButtonBox.StandardButton.Ok).setText(texts.accept)
		self.ui.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(texts.cancel)
		self.ui.buttons.accepted.connect(self.accept)
		self.ui.buttons.rejected.connect(self.reject)
		self.list_.opened.connect(self.accept)
		self.finished.connect(self.list_.shut_down)
		self.list_.refresh()

	def selection(self) -> list[int]:
		return self.list_.selection()

"""Choix d'éléments déjà en base, sonores ou banques, pour les ajouter à une fiche
(https://github.com/dascritch/machincast/issues/31, https://github.com/dascritch/machincast/issues/112).

La liste filtrable de ces éléments (machincast.interface.lists), où plusieurs lignes se sélectionnent à la fois ;
ouvrir une ligne (double-clic ou Entrée) la choisit et valide. L'ajout de nouveaux fichiers est l'affaire de
https://github.com/dascritch/machincast/issues/30.
"""

from PySide6.QtWidgets import QAbstractItemView, QDialog, QDialogButtonBox, QWidget

from machincast.i18n import _
from machincast.interface.intents import ADD, label
from machincast.interface.lists import List, Source
from machincast.interface.ui.choice import Ui_Choice


class Choice(QDialog):
	def __init__(self, source: Source, list_: List, remark: str = "", parent: QWidget | None = None) -> None:
		"""list_ : la liste des éléments proposés, sans ses actions (machincast.interface.choice_postgres). remarque : ce
		que la fiche fait d'un élément qu'elle a déjà, à la suite de l'explication."""
		super().__init__(parent)
		self.ui = Ui_Choice()
		self.ui.setupUi(self)
		self.setWindowTitle(_("Add {plural}").format(plural=source.plural))
		explanation = _("Choose among the {plural} already in the database (Ctrl or Shift to take several).").format(
			plural=source.plural
		)
		self.ui.explanation.setText(f"{explanation} {remark}".strip())
		self.list_ = list_
		self.list_.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
		self.ui.arrangement.insertWidget(1, self.list_)
		self.ui.buttons.button(QDialogButtonBox.StandardButton.Ok).setText(label(ADD, _("Add")))
		self.ui.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(_("Cancel the addition"))
		self.ui.buttons.accepted.connect(self.accept)
		self.ui.buttons.rejected.connect(self.reject)
		self.list_.opened.connect(self.accept)
		self.finished.connect(self.list_.shut_down)
		self.list_.refresh()

	def selection(self) -> list[int]:
		return self.list_.selection()

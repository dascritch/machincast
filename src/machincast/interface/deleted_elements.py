"""La fenêtre « Éléments supprimés », du menu « Maintenance » (https://github.com/dascritch/machincast/issues/700).

Les événements, séquences, banques et sonores supprimés, que la base garde jusqu'à leur péremption
(https://github.com/dascritch/machincast/issues/267) : leur genre, leur nom, le jour de leur suppression et celui
après lequel Machin purge les efface. Un double-clic ouvre la fiche de l'élément, qui le restaure ; la liste se relit
quand la fenêtre revient au premier plan. Rien n'est écrit ici.
"""

import logging
from datetime import timedelta

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
	QDialog,
	QDialogButtonBox,
	QLabel,
	QTreeWidget,
	QTreeWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast.i18n import _, date_and_hour, pgettext, short_date
from machincast.interface import preferences
from machincast.interface.columns import Columns
from machincast.interface.maintenance_repository import DeletedElementsRepository
from machincast.plugins.repository import Unreachable

log = logging.getLogger(__name__)

TITLE = _("Deleted elements")
CATEGORY_LABELS = {
	"event": pgettext("deleted element", "Event"),
	"sequence": pgettext("deleted element", "Sequence"),
	"bank": pgettext("deleted element", "Bank"),
	"sound": pgettext("deleted element", "Sound"),
}
COLUMNS = [_("Kind"), _("Name"), _("Deleted on"), _("Erased after")]
NONE_DELETED = _("No deleted element: the database keeps them until they expire.")
HINT = _("Double-click an element to open its card, which restores it.")
VIEW = "elements-supprimes"
"""Le nom sous lequel ses colonnes sont gardées (machincast.interface.columns)."""


class DeletedElementsWindow(QDialog):
	"""Les éléments supprimés, du plus récent au plus ancien."""

	opened = Signal(str, int)
	"""Le genre et l'identifiant de l'élément dont ouvrir la fiche."""

	def __init__(self, repository: DeletedElementsRepository, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setWindowTitle(TITLE)
		self.resize(720, 480)
		self.repository = repository
		arrangement = QVBoxLayout(self)
		hint = QLabel(HINT, self)
		hint.setWordWrap(True)
		arrangement.addWidget(hint)
		self.table = QTreeWidget(self)
		self.table.setObjectName("elements-supprimes")
		self.table.setRootIsDecorated(False)
		self.table.setHeaderLabels(COLUMNS)
		# Colonnes retenues et lignes alternées, comme tout tableau (https://github.com/dascritch/machincast/issues/710).
		self.table.setAlternatingRowColors(True)
		self.columns = Columns(self.table, VIEW)
		self.table.itemDoubleClicked.connect(self._open)
		arrangement.addWidget(self.table, 1)
		self.empty = QLabel(NONE_DELETED, self)
		self.empty.hide()
		arrangement.addWidget(self.empty)
		buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
		buttons.rejected.connect(self.reject)
		arrangement.addWidget(buttons)
		self.reread()

	def reread(self) -> None:
		"""Relit les éléments supprimés ; un élément restauré ou effacé n'y est plus. Sans réponse de la base, la liste reste
		telle quelle (https://github.com/dascritch/machincast/issues/1243)."""
		try:
			elements = self.repository.deleted_elements()
		except Unreachable as error:
			log.error(_("unreadable list of {plural}: {error}").format(plural=_("deleted elements"), error=error))
			return
		self.table.clear()
		retention = timedelta(days=preferences.retention())
		for category, identifier, name, deleted_at in elements:
			item = QTreeWidgetItem(
				self.table,
				[
					CATEGORY_LABELS.get(category, category),
					name,
					date_and_hour(deleted_at.astimezone()),
					short_date((deleted_at + retention).astimezone()),
				],
			)
			item.setData(0, Qt.ItemDataRole.UserRole, (category, identifier))
		self.empty.setVisible(elements == [])

	def _open(self, item: QTreeWidgetItem) -> None:
		category, identifier = item.data(0, Qt.ItemDataRole.UserRole)
		self.opened.emit(category, identifier)

	def changeEvent(self, event: QEvent) -> None:  # méthode de Qt
		"""Revenue au premier plan, après la fiche qui a restauré un élément, la fenêtre se relit."""
		super().changeEvent(event)
		if (event.type() == QEvent.Type.ActivationChange) and (self.isActiveWindow()):
			self.reread()

"""Les vues enregistrées d'un tableau (https://github.com/dascritch/machincast/issues/827) : ses filtres, son texte et son
tri, sous un nom, pour toute la station.

L'entonnoir du tableau (machincast.interface.table_filters) les propose ; une vue choisie remplace ce que montre le
tableau. Une fenêtre les renomme et les supprime.
"""

import logging
from collections.abc import Callable, Sequence
from dataclasses import replace
from functools import partial

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import (
	QDialog,
	QDialogButtonBox,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QMenu,
	QPushButton,
	QTableView,
	QVBoxLayout,
	QWidget,
)

from machincast.i18n import _
from machincast.interface import dialogs
from machincast.interface.columns import Columns
from machincast.interface.filters import Filter
from machincast.interface.inherited import inherited
from machincast.interface.reading import read_or
from machincast.interface.saved_views_repository import SavedView, SavedViewsRepository
from machincast.plugins.repository import Unreachable

log = logging.getLogger(__name__)

SAVE = _("Save this view…")
MANAGE = _("Rename or delete a view…")
NAMED = _("Name of the view, for the whole station:")


class SavedViews(QObject):
	"""Les vues de la station, que tout tableau trouve en remontant ses parents, comme les formats d'export
	(machincast.interface.table_formats)."""

	said = Signal(str)
	"""Ce que la barre d'état dit d'une vue enregistrée, renommée ou supprimée, ou de ce qui l'empêche."""

	def __init__(self, repository: SavedViewsRepository, parent: QWidget) -> None:
		super().__init__(parent)
		self.repository = repository

	def views(self, table: str) -> Sequence[SavedView]:
		return read_or([], partial(self.repository.views, table), _("saved views"))

	def save(self, view: SavedView) -> None:
		self._write(self.repository.save, view, _("View “{name}” saved.").format(name=view.name))

	def delete(self, view: SavedView) -> None:
		self._write(self.repository.delete, view, _("View “{name}” deleted.").format(name=view.name))

	def _write(self, write: Callable[[SavedView], None], view: SavedView, said: str) -> None:
		try:
			write(view)
		except Unreachable as error:
			said = _("View “{name}”: {error}").format(name=view.name, error=error)
			log.error(said)
		self.said.emit(said)


class TableViews:
	"""Les vues d'un tableau, dans son entonnoir."""

	def __init__(
		self, table: str, field: QLineEdit, columns: Columns, put: Callable[[tuple[Filter, ...]], None]
	) -> None:
		"""table : SavedView.table. field : le texte tapé. put : pose ces filtres à la place des précédents."""
		self.table = table
		self.field = field
		self.columns = columns
		self.put = put
		self.last = ""
		"""Le nom de la dernière vue choisie ou enregistrée, proposé à l'enregistrement suivant."""

	def offer(self, menu: QMenu, filters: tuple[Filter, ...]) -> None:
		"""Rien hors de la fenêtre principale."""
		kept = inherited(self.field, SavedViews)
		if kept is None:
			return
		views = kept.views(self.table)
		menu.addSection(_("Saved views"))
		for view in views:
			menu.addAction(view.name.replace("&", "&&")).triggered.connect(partial(self.show, view))
		save = menu.addAction(SAVE)
		save.setEnabled((filters != ()) or (self.field.text() != ""))
		save.triggered.connect(lambda: self._save(kept, views, self.current(filters)))
		manage = menu.addAction(MANAGE)
		manage.setEnabled(len(views) > 0)
		manage.triggered.connect(lambda: ViewsWindow(kept, self.table, self.field).open())

	def current(self, filters: tuple[Filter, ...]) -> SavedView:
		"""Ce que montre le tableau, pas encore nommé."""
		header = self.columns.header
		sorted_by = ""
		if (self._sorts()) and (header.sortIndicatorSection() >= 0):
			sorted_by = self.columns.titles()[header.sortIndicatorSection()]
		descending = header.sortIndicatorOrder() == Qt.SortOrder.DescendingOrder
		return SavedView(self.table, "", filters, self.field.text(), sorted_by, (sorted_by != "") and (descending))

	def _sorts(self) -> bool:
		"""Ce tableau se trie d'un clic sur un titre."""
		return (isinstance(self.columns.view, QTableView)) and (self.columns.view.isSortingEnabled())

	def show(self, view: SavedView) -> None:
		"""Son texte et ses filtres remplacent ceux du tableau ; sans tri, il garde le sien."""
		self.last = view.name
		titles = self.columns.titles()
		if view.sorted_by in titles:
			order = {True: Qt.SortOrder.DescendingOrder, False: Qt.SortOrder.AscendingOrder}[view.descending]
			self.columns.header.setSortIndicator(titles.index(view.sorted_by), order)
		self.field.setText(view.text)
		self.put(view.filters)

	def _save(self, kept: SavedViews, views: Sequence[SavedView], view: SavedView) -> None:
		name = _asked(self.field, _("Save this view"), NAMED, _("Cancel the saving"), self.last, _("Save the view"))
		same = [old for old in views if old.name == name]
		if (name == "") or ((same != []) and (not _replaces(self.field, name))):
			return
		self.last = name
		kept.save(replace(view, name=name, key=next((old.key for old in same), "")))


def _asked(parent: QWidget, title: str, question: str, cancel: str, proposed: str, accept: str) -> str:
	"""Le nom tapé, sans espaces autour ; vide, rien n'est à faire."""
	return ((dialogs.ask_text(parent, title, question, cancel, proposed, accept=accept)) or ("")).strip()


def _replaces(parent: QWidget, name: str) -> bool:
	return dialogs.confirm_action(
		parent,
		_("Replace the view"),
		_("The view “{name}” already exists. Replace it, for the whole station?").format(name=name),
		cancel=_("Keep the saved view"),
	)


class ViewsWindow(QDialog):
	"""Les vues d'un tableau, à renommer ou à supprimer."""

	def __init__(self, kept: SavedViews, table: str, parent: QWidget) -> None:
		super().__init__(parent)
		self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
		self.setWindowTitle(_("Saved views"))
		self.kept = kept
		self.table = table
		self.views: Sequence[SavedView] = []
		self.names = QListWidget(self)
		self.names.setAccessibleName(_("Saved views"))
		self.names.setAlternatingRowColors(True)
		self.renaming = QPushButton(_("Rename…"), self)
		self.renaming.clicked.connect(self._rename)
		self.deletion = QPushButton(_("Delete…"), self)
		self.deletion.clicked.connect(self._delete)
		close = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
		close.rejected.connect(self.reject)
		actions = QHBoxLayout()
		actions.addWidget(self.renaming)
		actions.addWidget(self.deletion)
		actions.addStretch()
		actions.addWidget(close)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(QLabel(_("The views of this table, for the whole station."), self))
		arrangement.addWidget(self.names, 1)
		arrangement.addLayout(actions)
		self.names.itemDoubleClicked.connect(self._rename)
		self.names.currentRowChanged.connect(self._allow)
		self.reread()

	def reread(self) -> None:
		row = self.names.currentRow()
		self.views = self.kept.views(self.table)
		self.names.clear()
		self.names.addItems([view.name for view in self.views])
		self.names.setCurrentRow(min(max(row, 0), len(self.views) - 1))
		self._allow()

	def _allow(self) -> None:
		for button in (self.renaming, self.deletion):
			button.setEnabled(self.names.currentRow() >= 0)

	def _rename(self) -> None:
		view = self.views[self.names.currentRow()]
		title = _("Rename the view")
		name = _asked(self, title, NAMED, _("Cancel the renaming"), view.name, _("Rename"))
		if name in ("", view.name):
			return
		if name in [other.name for other in self.views]:
			dialogs.inform(self, title, _("Another view is already called “{name}”.").format(name=name))
			return
		self.kept.save(replace(view, name=name))
		self.reread()

	def _delete(self) -> None:
		view = self.views[self.names.currentRow()]
		question = _("Delete the view “{name}”, for the whole station?").format(name=view.name)
		if dialogs.confirm_deletion(self, _("Delete the view"), question):
			self.kept.delete(view)
			self.reread()

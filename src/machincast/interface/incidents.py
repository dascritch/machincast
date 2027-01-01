"""Écran des incidents (https://github.com/dascritch/machincast/issues/35, spec § 8.6).

Les entrées du log que Machin player a notées, du plus récent au plus ancien : par défaut les alertes et les
incidents, les informations sur demande ; seules les LIMITE plus récentes sont lues. Chaque entrée donne son horaire,
son niveau, sa nature, son message, et ce qu'elle concerne : sonore, banque, événement, quand c'est renseigné. Un
double-clic sur l'un d'eux demande sa fiche (ouverte) ; un élément supprimé depuis laisse sa cellule vide, l'entrée
garde son message. Comme une liste (machincast.interface.lists), l'écran se relit à l'ouverture de son onglet, et se
filtre sans tenir compte des majuscules ni des accents. Les filtres d'une colonne
(https://github.com/dascritch/machincast/issues/827) passent, eux, dans la requête : les dernières entrées qui y
répondent, et non celles qui y répondent parmi les dernières. Affiché, il ajoute seul les nouvelles entrées
(https://github.com/dascritch/machincast/issues/1142), sans déplacer ce qu'on y lit.

L'indexeur n'écrit pas dans le log : ses anomalies n'y figurent pas.
"""

import logging

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QPoint, QSortFilterProxyModel, Qt, QTimer, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QTableView, QWidget

from machincast.i18n import _, counted, logged, ngettext
from machincast.interface import display, kinds
from machincast.interface.columns import Columns
from machincast.interface.filters import Filter
from machincast.interface.folding import without_accents
from machincast.interface.incidents_repository import IncidentsRepository, LogEntry
from machincast.interface.row_hover import banked
from machincast.interface.table_filters import TableFilters
from machincast.interface.ui.incidents import Ui_IncidentScreen
from machincast.plugins.repository import Unreachable
from machincast.shared.log_levels import LEVELS

log = logging.getLogger(__name__)

LIMIT = 500
"""Nombre d'entrées lues au plus, les plus récentes."""
FOLLOW = 2000
"""Millisecondes entre deux lectures des dernières entrées, l'onglet affiché
(https://github.com/dascritch/machincast/issues/1142)."""
COLUMNS = (_("Time"), _("Level"), _("Kind"), _("Message"), _("Sound"), _("Bank"), _("Event"))
KEYS = ("time", "level", "kind", "message", "sound", "bank", "event")
"""Les clés des colonnes de COLUMNS, pour celles d'un genre que la base ne justifie pas (kinds)."""
LINKS = {4: "sound", 5: "bank", 6: "event"}
"""Colonnes qui désignent un élément, et son genre."""
ITEM = Qt.ItemDataRole.UserRole
"""Rôle qui porte l'identifiant de l'élément d'une cellule de lien."""
FILTER = ITEM + 1
"""Rôle qui porte ce que filtre une cellule (https://github.com/dascritch/machincast/issues/827)."""


class FilterWithoutAccents(QSortFilterProxyModel):
	"""Garde les lignes dont une colonne contient le texte, sans tenir compte des majuscules ni des accents."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self._text = ""

	def apply_filter(self, text: str) -> None:
		self.beginFilterChange()
		self._text = without_accents(text)
		self.endFilterChange(QSortFilterProxyModel.Direction.Rows)

	def filterAcceptsRow(self, row: int, parent: QModelIndex | QPersistentModelIndex) -> bool:
		if self._text == "":
			return True
		model = self.sourceModel()
		for column in range(model.columnCount()):
			value = model.index(row, column, parent).data()
			if self._text in without_accents(str((value) or (""))):
				return True
		return False


class IncidentScreen(QWidget):
	opened = Signal(str, int, str)
	"""Élément ouvert depuis une entrée : genre, identifiant et nom."""

	def __init__(self, repository: IncidentsRepository, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.repository = repository
		self.ui = Ui_IncidentScreen()
		self.ui.setupUi(self)
		self.model = QStandardItemModel(0, len(COLUMNS), self)
		self.model.setHorizontalHeaderLabels(list(COLUMNS))
		self.proxy = FilterWithoutAccents(self)
		self.proxy.setSourceModel(self.model)
		self.table.setModel(self.proxy)
		self.columns = Columns(self.table, "incidents")
		self.filters = TableFilters(self.ui.filter_, self.columns, _cell_filters, self, "incidents")
		self.ui.arrangement.insertWidget(self.ui.arrangement.indexOf(self.table), self.filters.bar)
		self.filters.changed.connect(self.refresh)
		self._reached_limit = False
		self._known: set[int] = set()
		"""Les identifiants des entrées lues."""
		timer = QTimer(self)
		timer.setInterval(FOLLOW)
		timer.timeout.connect(self.follow)
		timer.start()
		self.ui.filter_.textChanged.connect(self._apply_filter)
		self.ui.information.toggled.connect(self.refresh)
		self.table.activated.connect(self._open)
		self._count()

	@property
	def table(self) -> QTableView:
		return self.ui.table

	def _read(self) -> list[LogEntry]:
		"""Les dernières entrées qui répondent aux filtres, avec les informations si elles sont montrées."""
		if self.ui.information.isChecked():
			return self.repository.latest_entries(LIMIT, self.filters.filters)
		return self.repository.latest_incidents(LIMIT, self.filters.filters)

	def follow(self) -> None:
		"""Ajoute les nouvelles entrées à l'onglet affiché. Une base injoignable se tait : le journal se remplirait."""
		if not self.isVisible():
			return
		try:
			entries = self._read()
		except Unreachable:
			return
		new = [entry for entry in entries if entry.identifier not in self._known]
		if new != []:
			self._add(new)

	def _add(self, entries: list[LogEntry]) -> None:
		"""Les nouvelles entrées, en tête ; plus bas dans la liste, les mêmes lignes restent à l'écran."""
		lower = self.table.verticalScrollBar().value() > 0
		first = QPersistentModelIndex(self.table.indexAt(QPoint(0, 0)))
		for entry in reversed(entries):
			self.model.insertRow(0, self._cells(entry))
		if lower:
			self.table.scrollTo(first, QTableView.ScrollHint.PositionAtTop)
		self._count()

	def refresh(self) -> None:
		"""Relit le log ; une base injoignable laisse l'écran tel qu'il était."""
		self.columns.absent(kinds.read(self.repository).missing(KEYS))
		try:
			entries = self._read()
		except Unreachable as error:
			log.error(_("unreadable incidents screen: {error}").format(error=error))
			return
		self.model.setRowCount(0)
		self._known.clear()
		for entry in entries:
			self.model.appendRow(self._cells(entry))
		self._reached_limit = len(entries) == LIMIT
		self._count()

	def _cells(self, entry: LogEntry) -> list[QStandardItem]:
		self._known.add(entry.identifier)
		sound, *names = entry.sound
		return [
			QStandardItem(f"{entry.logged_at.astimezone():%Y-%m-%d %H:%M:%S}"),
			_filtering(QStandardItem(LEVELS.get(entry.level, entry.level)), "level", entry.level),
			_filtering(QStandardItem(logged(entry.kind)), "kind", entry.kind),
			_filtering(QStandardItem(logged(entry.message)), "message", entry.message),
			_link(sound, display.sound_name(*names)),
			banked(_filtering(_link(*entry.bank), "bank", entry.bank.name), entry.bank.name),
			_filtering(_link(*entry.event), "event", entry.event.name),
		]

	def _apply_filter(self, text: str) -> None:
		self.proxy.apply_filter(text)
		self._count()

	def _count(self) -> None:
		total = self.model.rowCount()
		visible_list = self.proxy.rowCount()
		text = counted("{count} entry", "{count} entries", total)
		if total == 0:
			text = _("no entry")
		else:
			if self.ui.filter_.text() != "":
				text = ngettext("{count} entry out of {total}", "{count} entries out of {total}", visible_list).format(
					count=visible_list, total=total
				)
			else:
				if self._reached_limit:
					text = _("{text}, the most recent").format(text=text)
		self.ui.count.setText(text)

	def _open(self, index: QModelIndex) -> None:
		"""Un double-clic sur un lien demande la fiche de son élément ; ailleurs, il ne fait rien."""
		# Seule une cellule de lien porte un élément.
		identifier = index.data(ITEM)
		if identifier is not None:
			self.opened.emit(LINKS[index.column()], int(identifier), str(index.data()))


def _link(identifier: int | None, name: str | None) -> QStandardItem:
	"""La cellule d'un élément ; vide quand l'entrée n'en désigne pas, ou plus."""
	if identifier is None:
		return QStandardItem("")
	cell = QStandardItem(str(name))
	cell.setData(identifier, ITEM)
	return cell


def _filtering(cell: QStandardItem, column: str, value: str | None) -> QStandardItem:
	"""La cellule, et ce qu'elle filtre : la valeur du log, qui se lit par le texte de la cellule."""
	cell.setData([Filter(column, (value) or (""), label=cell.text())], FILTER)
	return cell


def _cell_filters(index: QModelIndex) -> list[Filter]:
	return (index.data(FILTER)) or ([])

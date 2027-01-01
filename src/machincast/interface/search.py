"""Recherche globale (https://github.com/dascritch/machincast/issues/27,
https://github.com/dascritch/machincast/issues/105, spec § 8.2).

L'onglet « Recherche » (SearchScreen), qui se ferme, s'ouvre par « Affichage → Rechercher… » ou Ctrl+F
(machincast.interface.window). Plusieurs recherches s'ouvrent à la fois, chacune titrée de son texte ; fermée, une
recherche se rouvre avec son texte, comme au lancement suivant (https://github.com/dascritch/machincast/issues/502). Dès
MINIMUM caractères, le texte tapé est cherché, sans tenir compte des majuscules ni des accents, dans le nom interne et le
nom public des événements, des séquences et des banques, et dans l'artiste et le titre des sonores. Les résultats vont dans
l'ordre : événements, séquences, banques, sonores, chacun par nom, jusqu'à un clic sur un titre de colonne, qui les trie.
La table les donne au fil de la frappe, par pages, avec le compte ; le champ ne propose pas de suggestions. Elle est celle
de la liste des sonores (machincast.interface.found_table) : la base cherche hors du fil de l'interface, une recherche à la
fois par onglet, et une frappe arrête celle en cours (https://github.com/dascritch/machincast/issues/1005).
Ouvrir une ligne de la table (double-clic, Entrée) demande la fiche de l'élément (signal ouverte), sans toucher au texte
cherché. Plusieurs lignes se choisissent à la fois (Ctrl, Maj) ; Ctrl+C, ou « Copier » au clic droit, les copie dans
le presse-papiers des listes d'éléments (machincast.interface.clipboard,
https://github.com/dascritch/machincast/issues/129) : une banque, un événement ou une séquence y colle ce qu'elle peut
contenir. La recherche se relance à l'ouverture de l'onglet et au rafraîchissement des onglets : jamais en boucle.

Le clic droit sur une séquence, une banque ou un sonore propose aussi « Insérer après le sonore en cours »
(https://github.com/dascritch/machincast/issues/675) : comme le sous-menu « Insérer après ce sonore » du menu
« Diffusion », la demande part à Machin player (signal insertion), et la barre d'état l'annonce ; l'entrée est inactive
sans sonore à l'antenne (on_air), son infobulle le dit.

Un plugin y ajoute un champ (SearchField, point « interface.search_fields »,
https://github.com/dascritch/machincast/issues/1099), à côté du texte, qui restreint la recherche ; réglé, il suffit à
chercher, même sans texte, et le titre de l'onglet le dit.
"""

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import QModelIndex, QPoint, Qt, Signal
from PySide6.QtWidgets import (
	QAbstractItemView,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QMenu,
	QTableView,
	QVBoxLayout,
	QWidget,
)

from machincast.i18n import _, counted
from machincast.interface import clipboard, icons
from machincast.interface.columns import Columns
from machincast.interface.filter_words import said
from machincast.interface.found_filters import cell_filters
from machincast.interface.found_table import FoundTable, Layout, Row, show_in
from machincast.interface.interruption import ON_AIR_NOTHING
from machincast.interface.lists import STATES
from machincast.interface.search_repository import Column, Criteria, Found, SearchRepository
from machincast.interface.table_filters import TableFilters

SEARCH_FIELDS_POINT = "interface.search_fields"
"""Le point des champs des plugins (machincast.plugins.points.CORE)."""
MINIMUM = 2
"""Caractères à taper avant de chercher."""
TYPES = {"event": _("Event"), "sequence": _("Sequence"), "bank": _("Bank"), "sound": _("Sound")}
TOO_SHORT = _("Type at least {minimum} characters.").format(minimum=MINIMUM)
TITLE = _("Search")
INSERT_AFTER = _("Insert after the current sound")
INSERTABLE = ("sequence", "bank", "sound")
"""Ce qui s'insère après le sonore en cours (https://github.com/dascritch/machincast/issues/675)."""
TITLED = _("Search: {text}")
"""Le titre d'un onglet de recherche, suivi du texte cherché : plusieurs se distinguent
(https://github.com/dascritch/machincast/issues/502)."""


def _row(found: Found) -> Row:
	"""L'élément trouvé, avec l'icône de son genre (https://github.com/dascritch/machincast/issues/215)."""
	cells = [TYPES[found.category], found.name, found.public_name, STATES.get(found.state, found.state)]
	return Row(found, cells, {Qt.ItemDataRole.DecorationRole: icons.icon_of(found.category)})


LAYOUT = Layout(
	titles=(_("Type"), _("Internal name"), _("Public name"), _("Status")),
	sorts=(Column.CATEGORY, Column.NAME, Column.PUBLIC_NAME, Column.STATE),
	row=_row,
).with_optional()


class SearchField(QWidget):
	"""Un champ qu'un plugin ajoute à l'onglet Recherche (https://github.com/dascritch/machincast/issues/1099)."""

	changed = Signal()
	"""Le champ a changé : la recherche se refait."""

	def complete(self, criteria: Criteria) -> Criteria:
		"""La recherche, restreinte par ce champ ; telle quelle s'il n'est pas réglé."""
		return criteria

	def said(self) -> str:
		"""Ce que le titre de l'onglet dit de ce champ ; vide s'il n'est pas réglé."""
		return ""

	def reread(self) -> None:
		"""L'onglet se relit : ce que le champ propose a pu changer."""


class SearchScreen(QWidget):
	opened = Signal(str, int, str)
	"""Ligne ouverte : genre, identifiant et nom de l'élément."""
	insertion = Signal(str, int, str)
	"""« Insérer après le sonore en cours » : genre, identifiant et nom de l'élément."""
	opened_menu = Signal(QMenu, str, list, int)
	"""Le menu du clic droit sur un résultat s'ouvre : le menu, le genre des éléments qu'il
	vise, ces éléments (list[int]) et celui de la ligne cliquée. La fenêtre y laisse les plugins ajouter leurs entrées
	(https://github.com/dascritch/machincast/issues/1097)."""

	retitled = Signal()
	"""Ce qui est cherché a changé, et le titre de l'onglet avec."""

	def __init__(self, repository: SearchRepository, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.on_air: Callable[[], bool] = _nothing_on_air
		"""Un sonore est-il à l'antenne ? La fenêtre le tient de l'état de Machin player."""
		arrangement = QVBoxLayout(self)
		self.field = QLineEdit(self)
		self.field.setPlaceholderText(_("Search an event, a sequence, a bank or a sound…"))
		self.field.setClearButtonEnabled(True)
		self.field.setToolTip(
			_("Internal name and public name of the events, sequences and banks; artist and title of the sounds")
		)
		self.fields: list[SearchField] = []
		"""Ceux des plugins, à droite du texte."""
		self.sought = QHBoxLayout()
		self.sought.addWidget(self.field, 1)
		self.count = QLabel(TOO_SHORT, self)
		self.sought.addWidget(self.count)
		arrangement.addLayout(self.sought)
		self.model = FoundTable(repository, LAYOUT, self)
		self.model.complete = self._completed
		self.table = QTableView(self)
		self.table.setModel(self.model)
		self.table.setAlternatingRowColors(True)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.verticalHeader().hide()
		self.table.horizontalHeader().setStretchLastSection(True)
		self.columns = Columns(self.table, "recherche", LAYOUT.hidden())
		self.columns.line_menu = self.line_menu
		show_in(self.columns, self.model)
		clipboard.shortcuts(self.table, self.copy)
		self.filters = TableFilters(self.field, self.columns, partial(cell_filters, self.model), self)
		self.filters.changed.connect(self._filtered)
		arrangement.addWidget(self.filters.bar)
		arrangement.addWidget(self.table)
		# Un clic sur un titre de colonne trie les résultats ; avant, ils gardent leur ordre.
		self.table.setSortingEnabled(True)
		self.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
		self.field.textChanged.connect(self._sought)
		self.model.changed.connect(self._say)
		self.table.activated.connect(self._opened_line)

	def add_field(self, field: SearchField) -> None:
		self.fields.append(field)
		self.sought.addWidget(field)
		field.changed.connect(self._sought)

	def title(self) -> str:
		"""« Recherche » sans rien chercher, « Recherche : jingle » avec un texte, puis ce qu'en disent les champs des
		plugins et les filtres."""
		told = [*(field.said() for field in self.fields), *map(said, self.filters.filters)]
		text = ", ".join(filter(None, [self.field.text().strip(), *told]))
		if text == "":
			return TITLE
		return TITLED.format(text=text)

	def key(self) -> str:
		"""Ce qui la désigne d'un lancement à l'autre, et parmi les onglets fermés : « search: » et son texte, pour la
		rouvrir telle quelle (https://github.com/dascritch/machincast/issues/502)."""
		return f"search:{self.field.text()}"

	def focus(self) -> None:
		"""Le curseur dans le champ, son texte sélectionné : une nouvelle frappe le remplace."""
		self.field.setFocus()
		self.field.selectAll()

	def refresh(self) -> None:
		"""Relance la recherche du texte tapé ; ce que proposent les champs des plugins a pu changer, et le titre avec."""
		for field in self.fields:
			field.reread()
		self._find()
		self.retitled.emit()

	def shut_down(self) -> None:
		"""L'onglet se ferme : la base n'a plus à chercher pour lui."""
		self.model.halt()

	def _sought(self) -> None:
		self.table.scrollToTop()
		self._find()
		self.retitled.emit()

	def _filtered(self) -> None:
		self.model.filters = self.filters.filters
		self._sought()

	def _completed(self, criteria: Criteria) -> Criteria:
		for field in self.fields:
			criteria = field.complete(criteria)
		return criteria

	def _find(self) -> None:
		"""Un texte trop court ne se cherche pas, sauf si un filtre ou le champ d'un plugin restreint déjà la recherche."""
		sought = self.field.text().strip()
		if (len(sought) < MINIMUM) and (self._completed(Criteria(filters=self.model.filters)) == Criteria()):
			self.model.clear()
			return
		self.model.search(sought)

	def _say(self) -> None:
		"""Le compte : les résultats lus sur tous, tant que la suite n'est pas lue ; ou ce qui l'empêche."""
		read, total = len(self.model.rows), self.model.page.total
		text = counted("{count} result", "{count} results", total)
		if total == 0:
			text = _("no result")
		if total > read:
			text = _("first {count} results out of {total}").format(count=read, total=total)
		if self.model.criteria is None:
			text = TOO_SHORT
		self.count.setText((self.model.hindrance) or (text))

	def _opened_line(self, index: QModelIndex) -> None:
		self._open(index.row())

	def _open(self, row: int) -> None:
		if 0 <= row < len(self.model.rows):
			result = self.model.rows[row].found
			self.opened.emit(result.category, result.identifier, result.name)

	def chosen(self) -> list[int]:
		"""Les rangs des lignes choisies, dans l'ordre de la table."""
		rows = []
		for index in self.table.selectionModel().selectedRows():
			rows.append(index.row())
		return sorted(rows)

	def copy(self) -> None:
		"""Les résultats choisis vont au presse-papiers, dans l'ordre de la table, avec leur texte."""
		entries = []
		text_list = []
		for row in self.chosen():
			result = self.model.rows[row].found
			entries.append(clipboard.entry(result.category, result.identifier, None, None, result.name))
			text_list.append("\t".join(self.model.rows[row].cells))
		if entries != []:
			clipboard.put(entries, text_list)

	def line_menu(self, position: QPoint) -> QMenu:
		"""« Copier » les résultats choisis, sur une ligne ou hors des lignes ; puis, sur une ligne, ses entrées."""
		menu = QMenu(self.table)
		menu.setToolTipsVisible(True)
		clipboard.offer(menu, chosen=self.chosen() != [], copy=self.copy)
		row = self.table.indexAt(position).row()
		if 0 <= row < len(self.model.rows):
			self._line_entries(menu, row)
		return menu

	def _line_entries(self, menu: QMenu, row: int) -> None:
		"""Sur une séquence, une banque ou un sonore, « Insérer après le sonore en cours » ; puis les entrées des plugins,
		pour les résultats choisis du genre de la ligne cliquée, ou pour elle seule si elle n'en fait pas partie."""
		result = self.model.rows[row].found
		menu.addSeparator()
		if result.category in INSERTABLE:
			entry = menu.addAction(icons.icon("insert"), INSERT_AFTER)
			on_air = self.on_air()
			entry.setEnabled(on_air)
			if not on_air:
				entry.setToolTip(ON_AIR_NOTHING)
			entry.triggered.connect(
				lambda _ticked=False: self.insertion.emit(result.category, result.identifier, result.name)
			)
		chosen = [self.model.rows[rank].found for rank in self.chosen()]
		if result not in chosen:
			chosen = [result]
		same = [found.identifier for found in chosen if found.category == result.category]
		self.opened_menu.emit(menu, result.category, same, result.identifier)


def _nothing_on_air() -> bool:
	return False

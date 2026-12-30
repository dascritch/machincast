"""Recherche globale (https://github.com/dascritch/machincast/issues/27,
https://github.com/dascritch/machincast/issues/105, spec § 8.2).

L'onglet « Recherche » (SearchScreen), qui se ferme, s'ouvre par « Affichage → Rechercher… » ou Ctrl+F
(machincast.interface.window). Plusieurs recherches s'ouvrent à la fois, chacune titrée de son texte ; fermée, une
recherche se rouvre avec son texte, comme au lancement suivant (https://github.com/dascritch/machincast/issues/502). Dès MINIMUM caractères, le texte tapé est cherché, sans tenir compte des majuscules ni
des accents, dans le nom interne et le nom public des événements, des séquences et des banques, et dans l'artiste et
le titre des sonores (chercher). Les résultats vont dans l'ordre : événements, séquences, banques, sonores, chacun par
nom. La table les donne au fil de la frappe, PAGE à la fois, la suite en descendant, avec le compte ; le champ ne propose pas de suggestions.
Ouvrir une ligne de la table (double-clic, Entrée) demande la fiche de l'élément (signal ouverte), sans toucher au texte
cherché. Plusieurs lignes se choisissent à la fois (Ctrl, Maj) ; Ctrl+C, ou « Copier » au clic droit, les copie dans
le presse-papiers des listes d'éléments (machincast.interface.clipboard,
https://github.com/dascritch/machincast/issues/129) : une banque, un événement ou une séquence y colle ce qu'elle peut
contenir. La recherche se relance à l'ouverture de l'onglet et au
rafraîchissement des onglets : jamais en boucle.

Le clic droit sur une séquence, une banque ou un sonore propose aussi « Insérer après le sonore en cours »
(https://github.com/dascritch/machincast/issues/675) : comme le sous-menu « Insérer après ce sonore » du menu
« Diffusion », la demande part à Machin player (signal insertion), et la barre d'état l'annonce ; l'entrée est inactive
sans sonore à l'antenne (on_air), son infobulle le dit.

Les accents sont retirés des deux côtés : en base par translate(), pour les lettres de ACCENTUEES ; dans le texte tapé
par lists.without_accents. Les caractères % et _ de LIKE sont cherchés tels quels.
"""

import logging
from collections.abc import Callable
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow
from PySide6.QtCore import QModelIndex, QPoint, Signal
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (
	QAbstractItemView,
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
from machincast.interface.interruption import ON_AIR_NOTHING
from machincast.interface.lists import SEARCH_ROWS, STATES, without_accents
from machincast.interface.queries import search as queries

log = logging.getLogger(__name__)

Connection = psycopg.Connection[TupleRow]
MINIMUM = 2
"""Caractères à taper avant de chercher."""
PAGE = SEARCH_ROWS
"""Lignes que la table des résultats lit d'un coup : les suivantes se lisent en descendant
(https://github.com/dascritch/machincast/issues/857)."""
COLUMNS = (_("Type"), _("Internal name"), _("Public name"), _("Status"))
TYPES = {"event": _("Event"), "sequence": _("Sequence"), "bank": _("Bank"), "sound": _("Sound")}
TOO_SHORT = _("Type at least {minimum} characters.").format(minimum=MINIMUM)
TITLE = _("Search")
INSERT_AFTER = _("Insert after the current sound")
INSERTABLE = ("sequence", "bank", "sound")
"""Ce qui s'insère après le sonore en cours (https://github.com/dascritch/machincast/issues/675)."""
TITLED = _("Search: {text}")
"""Le titre d'un onglet de recherche, suivi du texte cherché : plusieurs se distinguent
(https://github.com/dascritch/machincast/issues/502)."""


@dataclass(frozen=True)
class Result:
	category: str
	"""« événement », « séquence », « banque » ou « sonore », comme les fiches."""
	identifier: int
	name: str
	"""Le nom interne ; pour un sonore, son artiste et son titre."""
	public_name: str
	status: str
	"""L'état d'un sonore ; rien pour les autres."""


def _pattern(text: str) -> str:
	"""Le texte, sans accents ni majuscules, entre deux % de LIKE ; ses \\, % et _ sont cherchés tels quels."""
	escapes = without_accents(text).replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
	return f"%{escapes}%"


def _status(state: object) -> str:
	"""L'état d'un sonore, en clair ; rien pour un autre élément."""
	if state is None:
		return ""
	return STATES.get(str(state), str(state))


def find(connection: Connection, text: str, limit: int, offset: int = 0) -> tuple[list[Result], int]:
	"""Les résultats après les offset premiers, jusqu'à la limite, et leur nombre total ; rien en dessous de MINIMUM
	caractères."""
	if len(text.strip()) < MINIMUM:
		return [], 0
	pattern = _pattern(text.strip())
	with connection.transaction():
		lines = queries.found(connection, pattern, limit, offset)
		total = queries.count(connection, pattern)
	results = []
	for category, identifier, name, public_name, state in lines:
		results.append(
			Result(
				str(category),
				int(str(identifier)),
				str(name),
				str((public_name) or ("")),
				_status(state),
			)
		)
	return results, total


class SearchScreen(QWidget):
	opened = Signal(str, int, str)
	"""Ligne ouverte : genre, identifiant et nom de l'élément."""
	insertion = Signal(str, int, str)
	"""« Insérer après le sonore en cours » : genre, identifiant et nom de l'élément."""

	def __init__(self, connection: Connection, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.connection = connection
		self.results: list[Result] = []
		self.total = 0
		"""Tous les résultats de la recherche, lus ou non."""
		self.on_air: Callable[[], bool] = _nothing_on_air
		"""Un sonore est-il à l'antenne ? La fenêtre le tient de l'état de Machin player."""
		arrangement = QVBoxLayout(self)
		self.field = QLineEdit(self)
		self.field.setPlaceholderText(_("Search an event, a sequence, a bank or a sound…"))
		self.field.setClearButtonEnabled(True)
		self.field.setToolTip(
			_("Internal name and public name of the events, sequences and banks; artist and title of the sounds")
		)
		arrangement.addWidget(self.field)
		self.count = QLabel(TOO_SHORT, self)
		arrangement.addWidget(self.count)
		self.model = QStandardItemModel(0, len(COLUMNS), self)
		self.model.setHorizontalHeaderLabels(list(COLUMNS))
		self.table = QTableView(self)
		self.table.setModel(self.model)
		self.table.setAlternatingRowColors(True)
		self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
		self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
		self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
		self.table.verticalHeader().hide()
		self.table.horizontalHeader().setStretchLastSection(True)
		self.columns = Columns(self.table, "recherche")
		self.columns.line_menu = self.line_menu
		clipboard.shortcuts(self.table, self.copy)
		arrangement.addWidget(self.table)
		self.field.textChanged.connect(self._find)
		self.table.activated.connect(self._opened_line)
		self.table.verticalScrollBar().valueChanged.connect(self._scrolled)

	def title(self) -> str:
		"""« Recherche » sans texte, « Recherche : jingle » avec."""
		text = self.field.text().strip()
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
		"""Relance la recherche du texte tapé."""
		self._find(self.field.text())

	def _find(self, text: str) -> None:
		try:
			self.results, self.total = find(self.connection, text, PAGE)
		except psycopg.Error as error:
			self._failed(error)
			return
		self.model.setRowCount(0)
		self._add(self.results)
		self._say(looks_for=len(text.strip()) >= MINIMUM)

	def _scrolled(self, value: int) -> None:
		"""Arrivé au bas de la table, lit la page suivante, sans toucher aux lignes déjà lues."""
		if (value < self.table.verticalScrollBar().maximum()) or (len(self.results) >= self.total):
			return
		try:
			page, self.total = find(self.connection, self.field.text(), PAGE, len(self.results))
		except psycopg.Error as error:
			self._failed(error)
			return
		self.results += page
		self._add(page)
		self._say(looks_for=True)

	def _failed(self, error: psycopg.Error) -> None:
		log.error(_("search impossible: {error}").format(error=error))
		self.count.setText(_("Search impossible: {error}").format(error=error))

	def _add(self, results: list[Result]) -> None:
		for result in results:
			cells = []
			for cell_text in (TYPES[result.category], result.name, result.public_name):
				cells.append(QStandardItem(cell_text))
			# L'icône du genre (https://github.com/dascritch/machincast/issues/215).
			cells[0].setIcon(icons.icon_of(result.category))
			cells.append(QStandardItem(result.status))
			self.model.appendRow(cells)

	def _say(self, *, looks_for: bool) -> None:
		"""Le compte : les résultats lus sur tous, tant que la suite n'est pas lue."""
		text = TOO_SHORT
		if (looks_for) and (self.total == 0):
			text = _("no result")
		else:
			if self.total > len(self.results):
				text = _("first {count} results out of {total}").format(count=len(self.results), total=self.total)
			else:
				if looks_for:
					text = counted("{count} result", "{count} results", self.total)
		self.count.setText(text)

	def _opened_line(self, index: QModelIndex) -> None:
		self._open(index.row())

	def _open(self, row: int) -> None:
		if 0 <= row < len(self.results):
			result = self.results[row]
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
			result = self.results[row]
			entries.append(clipboard.entry(result.category, result.identifier, None, None, result.name))
			cells = []
			for column in range(self.model.columnCount()):
				cells.append(self.model.item(row, column).text())
			text_list.append("\t".join(cells))
		if entries != []:
			clipboard.put(entries, text_list)

	def line_menu(self, position: QPoint) -> QMenu:
		"""« Copier » les résultats choisis, sur une ligne ou hors des lignes ; sur une séquence, une banque ou un
		sonore, « Insérer après le sonore en cours »."""
		menu = QMenu(self.table)
		menu.setToolTipsVisible(True)
		clipboard.offer(menu, chosen=self.chosen() != [], copy=self.copy)
		row = self.table.indexAt(position).row()
		if (0 <= row < len(self.results)) and (self.results[row].category in INSERTABLE):
			result = self.results[row]
			menu.addSeparator()
			entry = menu.addAction(icons.icon("insert"), INSERT_AFTER)
			on_air = self.on_air()
			entry.setEnabled(on_air)
			if not on_air:
				entry.setToolTip(ON_AIR_NOTHING)
			entry.triggered.connect(
				lambda _ticked=False: self.insertion.emit(result.category, result.identifier, result.name)
			)
		return menu


def _nothing_on_air() -> bool:
	return False

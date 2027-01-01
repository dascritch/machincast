"""Listes filtrables des sonores, des banques, des séquences, des événements et des feeds
(https://github.com/dascritch/machincast/issues/26, spec § 8.2).

Chaque liste est un onglet de la fenêtre (machincast.interface.window), et une recherche parmi les éléments d'un genre :
le tableau de l'onglet Recherche (machincast.interface.found_table), que la base filtre, trie et rend par pages, hors du
fil de l'interface (https://github.com/dascritch/machincast/issues/1009). Elle se lit chaque fois que son onglet s'ouvre :
jamais en boucle. Le filtre garde les lignes dont une colonne contient le texte tapé, sans tenir compte des majuscules ni
des accents. Une liste se décrit par sa Source, et reçoit le port de la recherche ; lists_postgres.create la fait sur la
base. Ouvrir une ligne (double-clic ou Entrée) demande l'écran de détail de l'élément (signal opened). Une liste peut
avoir un bouton qui crée un élément (signal requested_creation) : « Nouvelle banque »
(https://github.com/dascritch/machincast/issues/31).
Une ligne en anomalie a une infobulle qui l'explique, et le compte les dénombre
(https://github.com/dascritch/machincast/issues/138, https://github.com/dascritch/machincast/issues/140) : une séquence
ou un événement vide, une banque sans sonore actif, une banque qui contient un sonore erroné ou non supporté, et ce
sonore. Les listes des événements, des séquences, des banques et des sonores la marquent de ⚠️ dans leur première colonne,
ANOMALY_COLUMN (https://github.com/dascritch/machincast/issues/327).
Le clic droit sur une ligne d'événement, de séquence ou de banque propose « Dupliquer » (signal requested_duplication,
https://github.com/dascritch/machincast/issues/130). Les listes des sonores et des banques sélectionnent plusieurs
lignes (Ctrl, Maj) ; leur clic droit propose les actions sur la sélection, ou sur la seule ligne cliquée hors de la
sélection (signal requested_action, machincast.interface.groups, https://github.com/dascritch/machincast/issues/114).
"""

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import Any

from PySide6.QtCore import QModelIndex, Qt, Signal
from PySide6.QtWidgets import QAbstractItemView, QLabel, QLineEdit, QMenu, QTableView, QWidget

from machincast import plugins
from machincast.i18n import _, counted, pgettext
from machincast.interface import display, groups
from machincast.interface.columns import Columns
from machincast.interface.drop import FileDrop
from machincast.interface.empty_screen import INVITATIONS, EmptyScreen
from machincast.interface.folding import without_accents
from machincast.interface.found_filters import cell_filters
from machincast.interface.found_table import FoundTable, Layout, Row, show_in
from machincast.interface.intents import ADD, label
from machincast.interface.plugin_questions import AskPlugins
from machincast.interface.search_repository import (
	Column,
	Found,
	FoundBank,
	FoundEvent,
	FoundFeed,
	FoundPage,
	FoundSound,
	SearchRepository,
	Words,
)
from machincast.interface.table_filters import TableFilters
from machincast.interface.ui.list_view import Ui_List

log = logging.getLogger(__name__)

CONTEXT_MENU_POINT = "interface.context_menu"
"""Le point des entrées des plugins au clic droit d'une ligne (machincast.plugins.points.CORE)."""

IDENTIFIER = Qt.ItemDataRole.UserRole
"""Rôle qui porte, sur la première cellule d'une ligne, l'identifiant de l'élément en base ; le suivant, son nom, pour
l'annoncer."""
STATES = {
	"preview": _("preview"),
	"scheduled": _("scheduled"),
	"active": _("active"),
	"disabled": _("disabled"),
	"expired": _("expired"),
	"corrupt": _("corrupt"),
	"unsupported": _("unsupported"),
	# Le fichier a disparu ; le sonore, lui, reste (https://github.com/dascritch/machincast/issues/563).
	"missing": _("missing"),
}
TYPES = {"file": _("file"), "stream": _("stream")}
"""Le type d'un sonore à l'écran, par sa valeur en base (https://github.com/dascritch/machincast/issues/358), dans la
langue de l'interface (https://github.com/dascritch/machincast/issues/768)."""
PRIORITIES = {
	"breaking": _("breaking"),
	"special": _("special"),
	"show": _("show"),
	"background_programming": _("background programming"),
	"fallback": _("fallback"),
}
MODES = {
	# https://github.com/dascritch/machincast/issues/535
	"sequential": _("descending order of the sounds table"),
	"sequential_ascending": _("ascending order of the sounds table"),
	"random": _("random"),
	"filename_ascending": _("A→Z of the file name"),
	"filename_descending": _("Z→A of the file name"),
}
EMPTY_SEQUENCE = _("Empty sequence: it plays nothing, and an event that calls it moves on to its next element.")
_RELAY = _("Empty event: it plays nothing, and the event of lower priority takes over during its slot.")
EMPTY_EVENT = {
	"breaking": _RELAY,
	"special": _RELAY,
	"show": _RELAY,
	"background_programming": (
		_("Empty event: it plays nothing, and the broadcast goes silent, with an alert, when it is on air.")
	),
	"fallback": _("Empty event: it plays nothing, and the event of lower priority replaces the dropped stream."),
}
"""Ce que fait la diffusion d'un événement vide, selon sa priorité (spec § 4.2,
https://github.com/dascritch/machincast/issues/140)."""
FALLBACK_NOT_LOCAL = _(
	"A fallback that calls an external stream is not recommended: a network loss would silence it, like the stream it"
	" stands in for."
)
"""Un secours qui fait appel à un stream, directement, par une banque ou par une séquence
(https://github.com/dascritch/machincast/issues/403) : il sert quand un flux tombe, souvent à une perte du réseau."""


BANK_WITHOUT_ACTIVE_SOUND = _(
	"Bank without an active sound: it provides nothing, and the element that calls it moves on to its next element."
)


def bank_to_sounds_in_anomaly(count: int) -> str:
	"""Une banque qui a des sonores actifs, mais aussi des sonores erronés ou non supportés : ceux-là ne passent pas."""
	return counted(
		"Bank with {count} corrupt or unsupported sound: the broadcast does not play it.",
		"Bank with {count} corrupt or unsupported sounds: the broadcast does not play them.",
		count,
	)


SOUND_IN_ANOMALY = {
	"corrupt": _("Corrupt sound: its file is unreadable or damaged, and the broadcast does not play it."),
	"unsupported": _("Unsupported sound: its file is not a readable sound, and the broadcast does not play it."),
}
"""Les états d'un sonore que la diffusion ne joue pas sans que personne l'ait voulu (spec § 3.1, § 4.5)."""
DEFECTIVE = ("corrupt", "unsupported", "missing")
"""Les états d'un sonore que l'indexeur a écarté, et que lui seul rend jouable (https://github.com/dascritch/machincast/issues/1018)."""
ANOMALY_COLUMN = "⚠️"
"""Titre de la première colonne des listes en anomalie, et ce qu'elle montre sur une ligne en anomalie
(https://github.com/dascritch/machincast/issues/327)."""
ANOMALY_TOOLTIP = _("Anomaly: the line has a problem, which its tooltip tells")
NOT_READ = "—"
"""Le compte d'une liste qui n'est pas encore lue."""


@dataclass(frozen=True)
class Source:
	"""La liste d'un genre : ce qu'elle montre, et les mots pour le compter."""

	layout: Layout
	counting: Callable[[int], str]
	"""« 1 sonore », « 2 sonores » : le nombre d'éléments, accordé et traduit."""
	plural: str
	"""Le nom des éléments au pluriel, traduit : « sonores »."""
	no: str
	new: str = ""
	"""Texte du bouton qui crée un élément de ce type ; aucun bouton sans texte."""
	files: str = ""
	"""Texte du bouton qui ajoute des fichiers, qui se déposent aussi sur la liste ; ni bouton ni dépôt sans texte."""
	duplicable: bool = False
	"""Le clic droit sur une ligne propose « Dupliquer »."""
	views: str = ""
	"""La clé des réglages de ses vues, qui ne dépend pas de la langue : le pluriel français d'avant
	https://github.com/dascritch/machincast/issues/360, pour garder les dispositions de colonnes déjà retenues."""

	@property
	def category(self) -> str:
		assert self.layout.category is not None
		return self.layout.category


def _state_text(state: str, *, requested_audit: bool) -> str:
	state_text = STATES.get(state, state)
	if requested_audit:
		# https://github.com/dascritch/machincast/issues/114
		state_text = _("{state_text}, audit requested").format(state_text=state_text)
	return state_text


PROBLEMS = {
	"empty_sequence": _("empty sequence"),
	"empty_event": _("empty event"),
	"fallback_not_local": _("fallback not local"),
}
"""Ce que dit la colonne « Anomalie » des séquences et des événements, par le code de l'anomalie (Found.problem)."""


def _words() -> Words:
	"""Les textes que les listes montrent des valeurs de la base, par code. Une ligne en anomalie montre aussi
	ANOMALY_COLUMN."""
	words: dict[str, tuple[str, ...]] = {f"mode {mode}": (text,) for mode, text in MODES.items()}
	words |= {f"priority {priority}": (text,) for priority, text in PRIORITIES.items()}
	words |= {f"problem {problem}": (text, ANOMALY_COLUMN) for problem, text in PROBLEMS.items()}
	words |= {f"problem {problem}": (ANOMALY_COLUMN,) for problem in ("without_active_sound", "refused_sounds")}
	words |= {"no_repeat true": (display.yes_no(value=True),), "no_repeat false": (display.yes_no(value=False),)}
	words |= {"type file": (TYPES["file"],), "type stream": (TYPES["stream"], display.duration(None))}
	for state in STATES:
		sign: tuple[str, ...] = ()
		if state in SOUND_IN_ANOMALY:
			sign = (ANOMALY_COLUMN,)
		words[f"state {state} false"] = (_state_text(state, requested_audit=False), *sign)
		words[f"state {state} true"] = (_state_text(state, requested_audit=True), *sign)
	return words


WORDS = _words()


def _row(found: Found, name: str, cells: list[str], anomaly: str) -> Row:
	"""La ligne d'un élément, qui s'annonce sous ce nom. En anomalie, sa première colonne montre ANOMALY_COLUMN, et son
	infobulle dit ce qui ne va pas."""
	mark = ""
	if anomaly != "":
		mark = ANOMALY_COLUMN
	first = {
		IDENTIFIER: found.identifier,
		IDENTIFIER + 1: name,
		Qt.ItemDataRole.TextAlignmentRole: Qt.AlignmentFlag.AlignCenter,
	}
	return Row(found, [mark, *cells], first, anomaly)


def sound_row(found: FoundSound) -> Row:
	"""Un fichier pas encore mesuré n'a pas de durée, celle d'un stream est inconnue. Les durées d'une banque ne se signalent
	que dans sa fiche, et parmi les relations du sonore, jamais ici (https://github.com/dascritch/machincast/issues/210)."""
	duration = ""
	if (found.sound_type == "stream") or (found.duration is not None):
		duration = display.duration(found.duration)
	state = _state_text(found.state, requested_audit=found.audit_requested)
	cells = [found.artist, found.title, TYPES[found.sound_type], state, duration, found.address]
	return _row(found, (found.title) or (found.address), cells, SOUND_IN_ANOMALY.get(found.problem, ""))


def bank_row(found: FoundBank) -> Row:
	anomalies = {
		"without_active_sound": BANK_WITHOUT_ACTIVE_SOUND,
		"refused_sounds": bank_to_sounds_in_anomaly(found.refused),
	}
	cells = [found.name, found.public_name, MODES[found.mode], display.yes_no(value=found.no_repeat), found.directory]
	return _row(found, found.name, cells, anomalies.get(found.problem, ""))


def sequence_row(found: Found) -> Row:
	anomalies = {"empty_sequence": EMPTY_SEQUENCE}
	cells = [found.name, found.public_name, PROBLEMS.get(found.problem, "")]
	return _row(found, found.name, cells, anomalies.get(found.problem, ""))


def event_row(found: FoundEvent) -> Row:
	anomalies = {"empty_event": EMPTY_EVENT[found.priority], "fallback_not_local": FALLBACK_NOT_LOCAL}
	cells = [found.name, found.public_name, PRIORITIES[found.priority], found.start, found.end, found.recurrence]
	cells += [found.next_broadcast, PROBLEMS.get(found.problem, "")]
	return _row(found, found.name, cells, anomalies.get(found.problem, ""))


def feed_row(found: FoundFeed) -> Row:
	"""Sans la colonne des anomalies : un feed n'en a pas."""
	first = {IDENTIFIER: found.identifier, IDENTIFIER + 1: found.name}
	return Row(found, [found.name, found.address, str(found.streams)], first)


def _with_anomalies(category: str, row: Callable[[Any], Row], *columns: tuple[str, Column]) -> Layout:
	"""Une liste dont la première colonne marque les lignes en anomalie, avant celles-ci : un titre, et ce qui le trie."""
	titles, sorts = zip(*columns, strict=True)
	return Layout((ANOMALY_COLUMN, *titles), (Column.ANOMALY, *sorts), row, category, ANOMALY_TOOLTIP)


ON_AIR = pgettext("next broadcast", "on air")
"""La prochaine diffusion d'un événement déjà à l'antenne (https://github.com/dascritch/machincast/issues/670)."""
EVENTS_LIST_POINT = "interface.events_list"
"""Le point d'extension des lignes de l'onglet Événements (machincast.plugins.points.CORE)."""


@dataclass(frozen=True)
class ListColumn:
	"""Une colonne qu'un plugin ajoute à une liste, au point LIST_COLUMNS_POINT
	(https://github.com/dascritch/machincast/issues/711) : son titre, et ses valeurs par identifiant d'élément, lues à
	chaque lecture de la liste, dans une transaction et hors du fil de l'interface ; vide pour un élément absent. Elles se
	lisent dans le dépôt du plugin, construit sur la connexion de cette lecture
	(https://github.com/dascritch/machincast/issues/925)."""

	title: str
	values: Callable[[Any], Mapping[int, str]]


LIST_COLUMNS_POINT = "interface.list_columns"
"""Le point des colonnes des plugins, demandé à la construction d'une liste (machincast.plugins.points.CORE)."""


def plugin_columns(category: str) -> list[tuple[str, ListColumn]]:
	"""Les colonnes que les plugins ajoutent à la liste de ce genre, chacune avec son plugin ; une réponse d'un autre type est consignée, et
	laissée."""
	found: list[tuple[str, ListColumn]] = []
	for plugin, answer in plugins.active().points.collect(LIST_COLUMNS_POINT, {"category": category}):
		answer_list = answer
		if isinstance(answer, ListColumn):
			answer_list = [answer]
		if not isinstance(answer_list, list):
			log.warning(_("plugin “{plugin}”: columns of a list are expected").format(plugin=plugin))
			answer_list = []
		for column in answer_list:
			if isinstance(column, ListColumn):
				found.append((plugin, column))
	return found


@dataclass(frozen=True)
class EventNote:
	"""Ce qu'un plugin dit d'un événement de l'onglet Événements (https://github.com/dascritch/machincast/issues/661)."""

	recurrence: str | None = None
	"""Sa récurrence, à la place des jours de la semaine ; None, ses jours."""
	replaces_items: bool = False
	"""Le plugin joue son créneau à la place de sa liste : vide, elle n'est pas une anomalie."""
	rhythm: str | None = None
	"""Son rythme seul, sans ses jours, pour la semaine type du calendrier, « semaine paire »
	(https://github.com/dascritch/machincast/issues/757) ; None, chaque semaine."""
	share: float | None = None
	"""La part de la largeur de son créneau que prend son bloc dans la semaine type, quand il y est seul : 0.5 pour la
	moitié ; None, toute la largeur. Le plugin décide quand il en laisse (https://github.com/dascritch/machincast/issues/856)."""
	slots: Mapping[int, str] = field(default_factory=dict)
	"""Pour une émission qui joue dans des créneaux d'autres événements, sa règle dans chacun, par identifiant du
	créneau, « 1er et 3e mardi du mois » (https://github.com/dascritch/machincast/issues/757)."""
	slots_share: Mapping[int, float] = field(default_factory=dict)
	"""Pour une émission qui joue dans des créneaux, sa part de la largeur dans chacun, par identifiant du créneau, comme
	share (https://github.com/dascritch/machincast/issues/856)."""


SOUNDS = Source(
	_with_anomalies(
		"sound",
		sound_row,
		(_("Artist"), Column.ARTIST),
		(_("Title"), Column.TITLE),
		(_("Type"), Column.TYPE),
		(_("State"), Column.STATE),
		(_("Duration"), Column.DURATION),
		(_("Location"), Column.ADDRESS),
	).with_optional(),
	lambda n: counted("{count} sound", "{count} sounds", n),
	_("sounds"),
	_("no sound"),
	_("New stream"),
	label(ADD, _("Add files…")),
	views="sonores",
)
BANKS = Source(
	_with_anomalies(
		"bank",
		bank_row,
		(_("Name"), Column.NAME),
		(_("Public name"), Column.PUBLIC_NAME),
		(_("Mode"), Column.MODE),
		(_("Do not repeat"), Column.NO_REPEAT),
		(_("Directory"), Column.DIRECTORY),
	),
	lambda n: counted("{count} bank", "{count} banks", n),
	_("banks"),
	_("no bank"),
	_("New bank"),
	duplicable=True,
	views="banques",
)
SEQUENCES = Source(
	_with_anomalies(
		"sequence",
		sequence_row,
		(_("Name"), Column.NAME),
		(_("Public name"), Column.PUBLIC_NAME),
		(_("Anomaly"), Column.PROBLEM),
	),
	lambda n: counted("{count} sequence", "{count} sequences", n),
	_("sequences"),
	_("no sequence"),
	_("New sequence"),
	duplicable=True,
	views="séquences",
)
EVENTS = Source(
	_with_anomalies(
		"event",
		event_row,
		(_("Name"), Column.NAME),
		(_("Public name"), Column.PUBLIC_NAME),
		(_("Priority"), Column.PRIORITY),
		(_("Start"), Column.START),
		(_("End"), Column.END),
		(_("Recurrence"), Column.RECURRENCE),
		(_("Next broadcast"), Column.NEXT_BROADCAST),
		(_("Anomaly"), Column.PROBLEM),
	),
	lambda n: counted("{count} event", "{count} events", n),
	_("events"),
	_("no event"),
	_("New event"),
	duplicable=True,
	views="événements",
)
FEEDS = Source(
	Layout((_("Name"), _("Address"), _("Streams")), (Column.NAME, Column.ADDRESS, Column.STREAMS), feed_row, "feed"),
	lambda n: counted("{count} feed", "{count} feeds", n),
	_("feeds"),
	_("no feed"),
	_("New feed"),
	views="feeds",
)


def event_notes(ask_plugins: AskPlugins) -> dict[int, EventNote]:
	"""Ce que les plugins disent des événements ; une réponse d'un autre type est consignée, et laissée."""
	found: dict[int, EventNote] = {}
	for plugin, answer in ask_plugins(EVENTS_LIST_POINT, {}):
		if not isinstance(answer, Mapping):
			log.warning(_("plugin “{plugin}”: notes on the events are expected").format(plugin=plugin))
			answer = {}
		for identifier, note in answer.items():
			if (isinstance(identifier, int)) and (isinstance(note, EventNote)):
				found[identifier] = note
	return found


def view_name(text: str) -> str:
	"""« feeds », « evenements » : sans accents, ni majuscules, ni espaces."""
	return without_accents(text).replace(" ", "-")


class List(QWidget):
	opened = Signal(str, int, str)
	"""Ligne ouverte : genre, identifiant et nom de l'élément."""
	requested_creation = Signal(str)
	"""Bouton de création cliqué : genre de l'élément à créer."""
	requested_first = Signal(str, str)
	"""Bouton de l'invitation d'une liste vide cliqué : genre de l'élément à créer, et son préréglage
	(https://github.com/dascritch/machincast/issues/882)."""
	requested_addition = Signal()
	"""Bouton d'ajout de fichiers cliqué."""
	dropped_files = Signal(list)
	"""Fichiers déposés sur la liste (list[Path]) : https://github.com/dascritch/machincast/issues/30."""
	requested_duplication = Signal(str, int)
	"""« Dupliquer » choisi au clic droit sur une ligne : genre et identifiant de l'élément."""
	requested_action = Signal(str, list)
	"""Une action choisie au clic droit (machincast.interface.groups) : sa clé, et les éléments (list[int])."""
	opened_menu = Signal(QMenu, str, list, int)
	"""Le menu du clic droit sur une ligne s'ouvre : le menu, le genre des éléments qu'il
	vise, ces éléments (list[int]) et celui de la ligne cliquée. La fenêtre y laisse les plugins ajouter leurs entrées
	(https://github.com/dascritch/machincast/issues/1097)."""
	requested_preview = Signal(int)
	"""« Pré-écoute… » choisi au clic droit sur une ligne de la liste des sonores : le sonore de cette ligne
	(https://github.com/dascritch/machincast/issues/226)."""

	def __init__(
		self,
		source: Source,
		searches: SearchRepository,
		parent: QWidget | None = None,
		*,
		actions: bool = True,
		view: str | None = None,
		added: Sequence[str] = (),
		among: Sequence[int] | None = None,
	) -> None:
		"""actions : les boutons de création et d'ajout, et le dépôt de fichiers ; pas dans un choix d'éléments. view : le
		nom sous lequel ses colonnes sont gardées ; par défaut, « liste- » suivi du pluriel du genre. added : les titres des
		colonnes des plugins, après celles de la liste. among : les seuls éléments de la liste ; None, tous."""
		super().__init__(parent)
		self.source = source
		self.ui = Ui_List()
		self.ui.setupUi(self)
		self.model = FoundTable(searches, source.layout.with_added(added), self, among)
		self.table.setModel(self.model)
		header = self.table.horizontalHeader()
		if view is None:
			view = f"liste-{view_name(source.views)}"
		self.columns = Columns(self.table, view, self.model.layout.hidden())
		show_in(self.columns, self.model)
		# Un clic sur un titre de colonne trie la liste ; avant, elle garde l'ordre de son genre (queries.search.NATURAL).
		self.table.setSortingEnabled(True)
		header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
		self.filters = TableFilters(
			self.filter_, self.columns, partial(cell_filters, self.model), self, sounds=source.category == "sound"
		)
		self.ui.arrangement.insertWidget(self.ui.arrangement.indexOf(self.table), self.filters.bar)
		self.filter_.textChanged.connect(self._apply_filter)
		self.filters.changed.connect(self._apply_filter)
		self.table.activated.connect(self._open)
		self.ui.new.setText(source.new)
		self.ui.new.setVisible((actions) and (source.new != ""))
		self.ui.new.clicked.connect(lambda: self.requested_creation.emit(source.category))
		self.ui.add_files.setText(source.files)
		self.ui.add_files.setVisible((actions) and (source.files != ""))
		self.ui.add_files.clicked.connect(self.requested_addition)
		if (actions) and (source.files != ""):
			self.drop = FileDrop(self.table)
			self.drop.dropped.connect(self.dropped_files)
		self.duplicable = (actions) and (source.duplicable)
		self.grouped_actions: tuple[groups.Action, ...] = ()
		"""Les actions sur la sélection ; aucune hors des listes des sonores et des banques, ou dans un choix."""
		if actions:
			self.grouped_actions = groups.ACTIONS.get(source.category, ())
		if self.grouped_actions != ():
			self.table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
		self.previewable = (actions) and (source.category == "sound")
		"""La liste des sonores, hors d'un choix : le clic droit sur une ligne en propose la pré-écoute."""
		self.item_menu: Callable[[QMenu, int, str], None] | None = None
		"""Des entrées que la fenêtre ajoute au clic droit sur une ligne : le menu, l'élément et son nom. Celles
		d'un feed, sa pré-écoute et la coupure de l'antenne par lui (https://github.com/dascritch/machincast/issues/323)."""
		self.item_menu_column: Column | None = None
		"""La seule colonne de la liste où item_menu complète le menu ; None : toutes."""
		self.columns.line_menu = lambda position: self.line_menu(self.table.indexAt(position))
		self.empty: EmptyScreen | None = None
		"""L'invitation d'une liste vide, qui remplace son tableau ; aucune dans un choix d'éléments ni pour les sonores."""
		if (actions) and (source.category in INVITATIONS):
			self.empty = EmptyScreen(INVITATIONS[source.category], self)
			self.empty.requested.connect(self.requested_first)
			self.ui.arrangement.addWidget(self.empty)
			self.empty.hide()
		self.count.setText(NOT_READ)
		self.model.changed.connect(self._count)

	@property
	def filter_(self) -> QLineEdit:
		return self.ui.filter_

	@property
	def count(self) -> QLabel:
		return self.ui.count

	@property
	def table(self) -> QTableView:
		return self.ui.table

	def refresh(self) -> None:
		"""Relit la liste ; une base injoignable la laisse telle qu'elle était, et le compte le dit."""
		self.model.refresh(self.filter_.text())

	def shut_down(self) -> None:
		"""La liste se ferme : la base n'a plus à chercher pour elle."""
		self.model.halt()

	def _apply_filter(self) -> None:
		self.table.scrollToTop()
		self.model.filters = self.filters.filters
		self.model.search(self.filter_.text())

	def _count(self) -> None:
		"""Le compte de ce qui est trouvé, ou ce qui l'empêche ; une fois lue, une liste sans élément montre son
		invitation."""
		page = self.model.page
		self.count.setText((self.model.hindrance) or (self._counted(page)))
		if self.model.hindrance == "":
			self._show_invitation(empty=(page.overall == 0) and (not self._restricted()))

	def _show_invitation(self, *, empty: bool) -> None:
		"""Une liste sans aucun élément montre son invitation, et rien de son tableau
		(https://github.com/dascritch/machincast/issues/882)."""
		if self.empty is None:
			return
		self.empty.setVisible(empty)
		for widget in (self.filter_, self.count, self.table, self.ui.new):
			widget.setVisible(not empty)

	def _restricted(self) -> bool:
		"""Un texte ou un filtre choisit parmi les éléments de la liste."""
		return (self.filter_.text() != "") or (self.filters.filters != ())

	def _counted(self, page: FoundPage) -> str:
		if self._restricted():
			text = _("{elements} out of {total}").format(elements=self.source.counting(page.total), total=page.overall)
		else:
			if page.overall == 0:
				text = self.source.no
			else:
				text = self.source.counting(page.overall)
		if page.anomalies > 0:
			text = _("{text}, of which {anomalies} in anomaly").format(text=text, anomalies=page.anomalies)
		return text

	def selection(self) -> list[int]:
		"""Les éléments des lignes sélectionnées, dans l'ordre de la liste affichée."""
		rows = sorted(index.row() for index in self.table.selectionModel().selectedRows())
		return [self._item(row) for row in rows]

	def _item(self, row: int) -> int:
		return self.model.rows[row].found.identifier

	def _name(self, row: int) -> str:
		"""Le nom sous lequel s'annonce l'élément de cette ligne."""
		return str(self.model.index(row, 0).data(IDENTIFIER + 1))

	def line_menu(self, index: QModelIndex) -> QMenu | None:
		"""Le menu du clic droit sur cette ligne de la table : sur la sélection si elle en fait partie, sur elle seule
		sinon ; aucun hors d'une ligne, ou sans rien à y proposer. « Dupliquer » ne vaut que pour un élément.
		« Pré-écoute… », en tête, vaut pour la ligne cliquée seule, même dans une sélection."""
		if not index.isValid():
			return None
		clicked = self._item(index.row())
		items = self.selection()
		if clicked not in items:
			items = [clicked]
		menu = QMenu(self)
		if (self.duplicable) and (len(items) == 1):
			duplicate = menu.addAction(_("Duplicate"))
			duplicate.triggered.connect(lambda: self.requested_duplication.emit(self.source.category, clicked))
		for action in self.grouped_actions:
			entry = menu.addAction(action.text)
			entry.triggered.connect(lambda _ticked=False, key=action.key: self.requested_action.emit(key, items))
		if self.previewable:
			display.offer_preview(menu, clicked, self.requested_preview.emit)
		if (self.item_menu is not None) and (self._in_item_menu_column(index)):
			self.item_menu(menu, clicked, self._name(index.row()))
		self.opened_menu.emit(menu, self.source.category, items, clicked)
		if menu.actions() == []:
			menu.deleteLater()
			return None
		return menu

	def _in_item_menu_column(self, index: QModelIndex) -> bool:
		return self.item_menu_column in (None, self.model.layout.sorts[index.column()])

	def _open(self, index: QModelIndex) -> None:
		self.opened.emit(self.source.category, self._item(index.row()), self._name(index.row()))

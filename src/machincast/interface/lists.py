"""Listes filtrables des sonores, des banques, des séquences et des événements
(https://github.com/dascritch/machincast/issues/26, spec § 8.2).

Chaque liste est un onglet de la fenêtre (machincast.interface.window). Elle se lit en base avec le rôle de
l'interface, chaque fois que son onglet s'ouvre : jamais en boucle. Le filtre garde les lignes dont une colonne contient
le texte tapé, sans tenir compte des majuscules ni des accents. Ouvrir une ligne (double-clic ou Entrée) demande
l'écran de détail de l'élément (signal ouverte). Une liste peut avoir un bouton qui crée un élément
(signal requested_creation) : « Nouvelle banque » (https://github.com/dascritch/machincast/issues/31). Une ligne en
anomalie a une infobulle qui l'explique, et le compte les dénombre (https://github.com/dascritch/machincast/issues/138,
https://github.com/dascritch/machincast/issues/140) : une séquence ou un événement vide, une banque sans sonore actif,
une banque qui contient un sonore erroné ou non supporté, et ce sonore. Les listes des événements, des séquences, des
banques et des sonores la marquent de ⚠️ dans leur première colonne, ANOMALY_COLUMN
(https://github.com/dascritch/machincast/issues/327).
Le clic droit sur une ligne d'événement, de séquence ou de banque propose « Dupliquer » (signal requested_duplication,
https://github.com/dascritch/machincast/issues/130). Les listes des sonores et des banques sélectionnent plusieurs
lignes (Ctrl, Maj) ; leur clic droit propose les actions sur la sélection, ou sur la seule ligne cliquée hors de la
sélection (signal requested_action, machincast.interface.groups, https://github.com/dascritch/machincast/issues/114).
La liste des sonores (SoundList) est une recherche, comme l'onglet Recherche : la base la filtre et la trie
(machincast.interface.found_table, https://github.com/dascritch/machincast/issues/1005) ; les autres sont entières en
mémoire. create donne la liste d'un genre d'éléments.
"""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import datetime

import psycopg
from psycopg.rows import TupleRow
from PySide6.QtCore import (
	QAbstractItemModel,
	QAbstractProxyModel,
	QIdentityProxyModel,
	QModelIndex,
	QPersistentModelIndex,
	QSortFilterProxyModel,
	Qt,
	Signal,
)
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QAbstractItemView, QLabel, QLineEdit, QMenu, QTableView, QWidget

from machincast import plugins
from machincast.clock import Clock, SystemClock
from machincast.i18n import _, counted, pgettext
from machincast.interface import display, groups, search_postgres
from machincast.interface.columns import Columns
from machincast.interface.drop import FileDrop
from machincast.interface.empty_screen import INVITATIONS, EmptyScreen
from machincast.interface.found_table import FoundTable, Layout, Row, show_in
from machincast.interface.intents import ADD, label
from machincast.interface.next_broadcast import Broadcast, next_broadcasts
from machincast.interface.queries import lists as queries
from machincast.interface.queries.folding import without_accents
from machincast.interface.search_repository import Column, Found, SearchRepository, Words
from machincast.interface.ui.list_view import Ui_List
from machincast.shared import week
from machincast.shared.grid import DAY_NAMES, DAYS, ranks

log = logging.getLogger(__name__)

CONTEXT_MENU_POINT = "interface.context_menu"
"""Le point des entrées des plugins au clic droit d'une ligne (machincast.plugins.points.CORE)."""

Connection = psycopg.Connection[TupleRow]
IDENTIFIER = Qt.ItemDataRole.UserRole
"""Rôle qui porte, sur la première cellule d'une ligne, l'identifiant de l'élément en base."""
SORT = IDENTIFIER + 2
"""Rôle de chaque cellule par lequel la liste se trie : son texte, sauf quand la ligne en donne un autre
(Ligne.tris)."""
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
IMPORTANCE = ranks(PRIORITIES)
AFTER_ALL = float("inf")
"""Clé de tri d'une date inconnue : après les autres (https://github.com/dascritch/machincast/issues/302)."""
WITHOUT_DAY = "~"
"""Clé de tri d'un événement sans récurrence : après les jours, que leurs chiffres classent."""
"""Le tri de la colonne « Priorité » : du plus important au moins important, jamais par ordre alphabétique
(https://github.com/dascritch/machincast/issues/272)."""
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


def calls_stream(connection: Connection, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
	"""Un stream parmi ces sonores, dans ces banques, ou dans ces séquences et leurs banques."""
	with connection.transaction():
		return queries.streams_called(connection, sounds, banks, sequences)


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
ANOMALY_COLUMN = "⚠️"
"""Titre de la première colonne des listes en anomalie, et ce qu'elle montre sur une ligne en anomalie
(https://github.com/dascritch/machincast/issues/327)."""
ANOMALY_TOOLTIP = _("Anomaly: the line has a problem, which its tooltip tells")
NOT_READ = "—"
"""Le compte d'une liste qui n'est pas encore lue."""


@dataclass(frozen=True)
class Line:
	identifier: int
	name: str
	"""Nom de l'élément, pour l'annoncer."""
	cells: list[str]
	anomaly: str = ""
	"""Ce qui ne va pas, en une phrase, pour l'infobulle de la ligne ; rien pour une ligne saine."""
	sorts: dict[int, int | float | str] = field(default_factory=dict)
	"""Par colonne, la clé de tri d'une cellule qui ne se trie pas par son texte (TRI)."""


@dataclass(frozen=True)
class Source:
	"""Un type d'élément : ses colonnes, sa lecture en base, et les mots pour le compter."""

	category: str
	columns: tuple[str, ...]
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
	anomalies: bool = False
	"""Une première colonne, COLONNE_D_ANOMALIE, marque les lignes en anomalie."""
	views: str = ""
	"""La clé des réglages de ses vues, qui ne dépend pas de la langue : le pluriel français d'avant
	https://github.com/dascritch/machincast/issues/360, pour garder les dispositions de colonnes déjà retenues."""
	read: Callable[[Connection], list[Line]] = lambda _connection: []
	"""La lecture en base de toute la liste ; celle des sonores se lit par pages (SoundList)."""


def _text(value: object) -> str:
	if value is None:
		return ""
	return str(value)


def _date(value: object) -> str:
	if not isinstance(value, datetime):
		return ""
	return f"{value.astimezone():%Y-%m-%d %H:%M}"


SOUND_COLUMNS = (_("Artist"), _("Title"), _("Type"), _("State"), _("Duration"), _("Location"))


def _state_text(state: str, *, requested_audit: bool) -> str:
	state_text = STATES.get(state, state)
	if requested_audit:
		# https://github.com/dascritch/machincast/issues/114
		state_text = _("{state_text}, audit requested").format(state_text=state_text)
	return state_text


def _state_words() -> dict[tuple[str, bool], tuple[str, ...]]:
	"""Ce que le tableau des sonores montre de chaque état, un audit demandé ou non : son texte, et le signe d'une
	anomalie."""
	words: dict[tuple[str, bool], tuple[str, ...]] = {}
	for state in STATES:
		sign: tuple[str, ...] = ()
		if state in SOUND_IN_ANOMALY:
			sign = (ANOMALY_COLUMN,)
		for requested in (False, True):
			words[(state, requested)] = (_state_text(state, requested_audit=requested), *sign)
	return words


SOUND_WORDS = Words(
	types={"file": (TYPES["file"],), "stream": (TYPES["stream"], display.duration(None))}, states=_state_words()
)
"""Les textes montrés du tableau des sonores : la base cherche et trie sur ce qui s'y lit."""


def sound_row(found: Found) -> Row:
	"""La ligne d'un sonore ; en anomalie, son infobulle l'explique. Un fichier pas encore mesuré n'a pas de durée, celle
	d'un stream est inconnue. Les durées d'une banque ne se signalent que dans sa fiche, et parmi les relations du sonore,
	jamais ici (https://github.com/dascritch/machincast/issues/210)."""
	anomaly = SOUND_IN_ANOMALY.get(found.state, "")
	mark = ""
	if anomaly != "":
		mark = ANOMALY_COLUMN
	duration = ""
	if (found.sound_type == "stream") or (found.duration is not None):
		duration = display.duration(found.duration)
	state = _state_text(found.state, requested_audit=found.audit_requested)
	cells = [mark, found.artist, found.title, TYPES[found.sound_type], state, duration, found.address]
	first = {
		IDENTIFIER: found.identifier,
		IDENTIFIER + 1: (found.title) or (found.address),
		Qt.ItemDataRole.TextAlignmentRole: Qt.AlignmentFlag.AlignCenter,
	}
	return Row(found, cells, first, anomaly)


SOUND_LAYOUT = Layout(
	titles=(ANOMALY_COLUMN, *SOUND_COLUMNS),
	sorts=(
		Column.ANOMALY,
		Column.ARTIST,
		Column.TITLE,
		Column.TYPE,
		Column.STATE,
		Column.DURATION,
		Column.ADDRESS,
	),
	row=sound_row,
	category="sound",
	hint=ANOMALY_TOOLTIP,
)


def read_banks(connection: Connection) -> list[Line]:
	with connection.transaction():
		rows = queries.banks(connection)
	lines = []
	for identifier, name, public_name, mode, marked, directory, without_active_sound, in_anomaly in rows:
		cells = [str(name), _text(public_name), MODES.get(str(mode), str(mode))]
		cells += [display.yes_no(value=bool(marked)), _text(directory)]
		anomaly = ""
		if without_active_sound:
			anomaly = BANK_WITHOUT_ACTIVE_SOUND
		else:
			if int(str(in_anomaly)) > 0:
				anomaly = bank_to_sounds_in_anomaly(int(str(in_anomaly)))
		lines.append(Line(int(str(identifier)), str(name), cells, anomaly))
	return lines


def read_sequences(connection: Connection) -> list[Line]:
	with connection.transaction():
		rows = queries.sequences(connection)
	lines = []
	for identifier, name, public_name, empty in rows:
		cells = [str(name), _text(public_name), ""]
		anomaly = ""
		if empty:
			cells[2] = _("empty sequence")
			anomaly = EMPTY_SEQUENCE
		lines.append(Line(int(str(identifier)), str(name), cells, anomaly))
	return lines


def read_feeds(connection: Connection) -> list[Line]:
	"""Par nom, avec le nombre de streams qui suivent chacun (https://github.com/dascritch/machincast/issues/34)."""
	with connection.transaction():
		rows = queries.feeds(connection)
	feeds = []
	for identifier, name, url, streams in rows:
		feeds.append(Line(int(str(identifier)), str(name), [str(name), str(url), str(streams)]))
	return feeds


EVENT_COLUMNS = (
	_("Name"),
	_("Public name"),
	_("Priority"),
	_("Start"),
	_("End"),
	_("Recurrence"),
	_("Next broadcast"),
	_("Anomaly"),
)
PRIORITY_POSITION = EVENT_COLUMNS.index(_("Priority"))
START_POSITION = EVENT_COLUMNS.index(_("Start"))
END_POSITION = EVENT_COLUMNS.index(_("End"))
RECURRENCE_POSITION = EVENT_COLUMNS.index(_("Recurrence"))
NEXT_BROADCAST_POSITION = EVENT_COLUMNS.index(_("Next broadcast"))
ON_AIR = pgettext("next broadcast", "on air")
"""La prochaine diffusion d'un événement déjà à l'antenne (https://github.com/dascritch/machincast/issues/670)."""
CLOCK: Clock = SystemClock()
"""L'horloge de la prochaine diffusion des événements : celle de la fenêtre (define_clock)."""


def define_clock(clock: Clock) -> None:
	# L'horloge de la session, comme les préférences (machincast.interface.preferences).
	global CLOCK
	CLOCK = clock


EVENTS_LIST_POINT = "interface.events_list"
"""Le point d'extension des lignes de l'onglet Événements (machincast.plugins.points.CORE)."""


@dataclass(frozen=True)
class ListColumn:
	"""Une colonne qu'un plugin ajoute à une liste, au point LIST_COLUMNS_POINT
	(https://github.com/dascritch/machincast/issues/711) : son titre, et ses valeurs par identifiant d'élément, lues à
	chaque lecture de la liste, dans sa transaction ; vide pour un élément absent."""

	title: str
	values: Callable[[Connection], Mapping[int, str]]


LIST_COLUMNS_POINT = "interface.list_columns"
"""Le point des colonnes des plugins, demandé à la construction d'une liste (machincast.plugins.points.CORE)."""


def plugin_columns(category: str) -> list[ListColumn]:
	"""Les colonnes que les plugins ajoutent à la liste de ce genre ; une réponse d'un autre type est consignée, et
	laissée."""
	found: list[ListColumn] = []
	for plugin, answer in plugins.active().points.collect(LIST_COLUMNS_POINT, {"category": category}):
		answer_list = answer
		if isinstance(answer, ListColumn):
			answer_list = [answer]
		if not isinstance(answer_list, list):
			log.warning(_("plugin “{plugin}”: columns of a list are expected").format(plugin=plugin))
			answer_list = []
		for column in answer_list:
			if isinstance(column, ListColumn):
				found.append(column)
	return found


def _plugin_values(connection: Connection, column: ListColumn) -> Mapping[int, str]:
	"""Les valeurs d'une colonne d'un plugin ; son erreur est consignée, et la colonne reste vide."""
	try:
		with connection.transaction():
			return column.values(connection)
	except Exception:  # la colonne d'un plugin n'empêche pas la liste de se lire
		log.exception(_("plugin column “{title}”: unreadable values").format(title=column.title))
		return {}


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


def event_notes(connection: Connection) -> dict[int, EventNote]:
	"""Ce que les plugins disent des événements ; une réponse d'un autre type est consignée, et laissée."""
	found: dict[int, EventNote] = {}
	for plugin, answer in plugins.active().points.collect(EVENTS_LIST_POINT, {"connection": connection}):
		if not isinstance(answer, Mapping):
			log.warning(_("plugin “{plugin}”: notes on the events are expected").format(plugin=plugin))
			answer = {}
		for identifier, note in answer.items():
			if (isinstance(identifier, int)) and (isinstance(note, EventNote)):
				found[identifier] = note
	return found


def _next_broadcast(broadcast: Broadcast | None, now: datetime) -> tuple[str, float]:
	"""Le texte et la clé de tri de la prochaine diffusion : « à l'antenne », la date et l'heure, ou rien."""
	if broadcast is None:
		return "", AFTER_ALL
	if broadcast.on_air(now):
		return ON_AIR, 0.0
	return f"{broadcast.start:%Y-%m-%d %H:%M}", broadcast.start.timestamp()


def _instant(value: object) -> float:
	"""Clé de tri d'une date : son instant ; sans date, après les autres."""
	if not isinstance(value, datetime):
		return AFTER_ALL
	return value.timestamp()


def _moment(value: object, *, recurring: bool) -> str:
	"""Le début ou la fin d'un événement : l'heure seule pour un événement récurrent, dont la date ne dit rien
	(https://github.com/dascritch/machincast/issues/668) ; la date et l'heure sinon."""
	if (recurring) and (isinstance(value, datetime)):
		return f"{value.astimezone():%H:%M}"
	return _date(value)


def _moment_key(value: object, *, recurring: bool) -> float:
	"""Clé de tri d'un début ou d'une fin : un événement récurrent par l'heure, sa date ne départageant que les heures
	égales, avant les événements ponctuels, par leur instant ; sans date, après les autres."""
	if not isinstance(value, datetime):
		return AFTER_ALL
	if recurring:
		local = value.astimezone()
		seconds = (local.hour * 3600) + (local.minute * 60) + local.second
		return seconds + (value.timestamp() / DAY_KEY)
	return DAY_KEY + value.timestamp()


DAY_KEY = 86400 * 1e6
"""Au-delà des heures des événements récurrents : la clé d'un événement ponctuel, et le diviseur de la date qui
départage deux heures égales."""


def _days(value: object) -> str:
	"""Clé de tri d'une récurrence : le rang de ses jours dans la semaine, du premier jour réglé au dernier
	(https://github.com/dascritch/machincast/issues/762), « 01 » pour lundi et mardi dans une semaine du lundi ; sans
	jour, après les autres."""
	if (not isinstance(value, list)) or (value == []):
		return WITHOUT_DAY
	order = week.ordered_days()
	day_list = []
	for day in value:
		day_list.append(str(order.index(DAYS.index(str(day)))))
	return "".join(sorted(day_list))


def _recurrence_key(days: object, note: EventNote) -> str:
	"""Clé de tri de la récurrence : ses jours ; celle que dit un plugin, sans jour, après les jours, dans l'ordre de son
	texte."""
	if (note.recurrence is not None) and (_days(days) == WITHOUT_DAY):
		return f"{WITHOUT_DAY}{note.recurrence}"
	return _days(days)


def read_events(connection: Connection) -> list[Line]:
	"""Du plus prioritaire au moins prioritaire, puis par nom ; avec la prochaine diffusion de chacun
	(https://github.com/dascritch/machincast/issues/670)."""
	now = CLOCK.now()
	with connection.transaction():
		rows = queries.events(connection)
		broadcasts = next_broadcasts(connection, now)
		notes = event_notes(connection)
	lines = []
	for identifier, name, public_name, priority, start, end, days, empty, not_local in rows:
		recurrence = ""
		if isinstance(days, list):
			given = set()
			for day in days:
				given.add(DAYS.index(str(day)))
			# Dans l'ordre de la semaine, du premier jour réglé (https://github.com/dascritch/machincast/issues/762).
			day_list = []
			for index in week.ordered_days():
				if index in given:
					day_list.append(DAY_NAMES[index])
			recurrence = ", ".join(day_list)
		recurring = (isinstance(days, list)) and (days != [])
		cells = [
			str(name),
			_text(public_name),
			PRIORITIES.get(str(priority), str(priority)),
			_moment(start, recurring=recurring),
			_moment(end, recurring=recurring),
		]
		note = notes.get(int(str(identifier)), EventNote())
		if note.recurrence is not None:
			recurrence = note.recurrence
		next_text, next_key = _next_broadcast(broadcasts.get(int(str(identifier))), now)
		cells += [recurrence, next_text, ""]
		anomaly = ""
		if (empty) and (not note.replaces_items):
			cells[-1] = _("empty event")
			anomaly = EMPTY_EVENT[str(priority)]
		if not_local:
			cells[-1] = _("fallback not local")
			anomaly = FALLBACK_NOT_LOCAL
		sorts: dict[int, int | float | str] = {
			PRIORITY_POSITION: IMPORTANCE.get(str(priority), len(IMPORTANCE)),
			START_POSITION: _moment_key(start, recurring=recurring),
			END_POSITION: _moment_key(end, recurring=recurring),
			RECURRENCE_POSITION: _recurrence_key(days, note),
			NEXT_BROADCAST_POSITION: next_key,
		}
		lines.append(Line(int(str(identifier)), str(name), cells, anomaly, sorts))
	return lines


SOUNDS = Source(
	"sound",
	SOUND_COLUMNS,
	lambda n: counted("{count} sound", "{count} sounds", n),
	_("sounds"),
	_("no sound"),
	_("New stream"),
	label(ADD, _("Add files…")),
	anomalies=True,
	views="sonores",
)
BANKS = Source(
	"bank",
	(_("Name"), _("Public name"), _("Mode"), _("Do not repeat"), _("Directory")),
	lambda n: counted("{count} bank", "{count} banks", n),
	_("banks"),
	_("no bank"),
	_("New bank"),
	duplicable=True,
	anomalies=True,
	views="banques",
	read=read_banks,
)
SEQUENCES = Source(
	"sequence",
	(_("Name"), _("Public name"), _("Anomaly")),
	lambda n: counted("{count} sequence", "{count} sequences", n),
	_("sequences"),
	_("no sequence"),
	_("New sequence"),
	duplicable=True,
	anomalies=True,
	views="séquences",
	read=read_sequences,
)
EVENTS = Source(
	"event",
	EVENT_COLUMNS,
	lambda n: counted("{count} event", "{count} events", n),
	_("events"),
	_("no event"),
	_("New event"),
	duplicable=True,
	anomalies=True,
	views="événements",
	read=read_events,
)
FEEDS = Source(
	"feed",
	(_("Name"), _("Address"), _("Streams")),
	lambda n: counted("{count} feed", "{count} feeds", n),
	_("feeds"),
	_("no feed"),
	_("New feed"),
	views="feeds",
	read=read_feeds,
)


def view_name(text: str) -> str:
	"""« feeds », « evenements » : sans accents, ni majuscules, ni espaces."""
	return without_accents(text).replace(" ", "-")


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
	requested_preview = Signal(int)
	"""« Pré-écoute… » choisi au clic droit sur une ligne de la liste des sonores : le sonore de cette ligne
	(https://github.com/dascritch/machincast/issues/226)."""

	def __init__(
		self,
		source: Source,
		connection: Connection,
		parent: QWidget | None = None,
		*,
		actions: bool = True,
		view: str | None = None,
	) -> None:
		"""vue : le nom sous lequel ses colonnes sont gardées ; par défaut, « liste- » suivi du pluriel du genre
		({I})."""
		"""actions : les boutons de création et d'ajout, et le dépôt de fichiers ; pas dans un choix d'éléments."""
		super().__init__(parent)
		self.source = source
		self.with_actions = actions
		self.connection = connection
		self.ui = Ui_List()
		self.ui.setupUi(self)
		self.plugin_columns: list[ListColumn] = []
		"""Les colonnes des plugins, après celles de la liste ; aucune dans celle des sonores."""
		self.model: QAbstractItemModel
		self.proxy: QAbstractProxyModel
		self._create_model()
		self.table.setModel(self.proxy)
		header = self.table.horizontalHeader()
		if view is None:
			view = f"liste-{view_name(source.views)}"
		self.columns = Columns(self.table, view)
		# Un clic sur un titre de colonne trie la liste ; avant, elle garde l'ordre de la base.
		self.table.setSortingEnabled(True)
		header.setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
		self.filter_.textChanged.connect(self._apply_filter)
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
		self.item_menu_column: int | None = None
		"""La seule colonne de la liste, sans celle des anomalies, où item_menu complète le menu ; None : toutes."""
		"""Des entrées que la fenêtre ajoute au clic droit sur une ligne : le menu, l'élément et son nom. Celles
		d'un feed, sa pré-écoute et la coupure de l'antenne par lui (https://github.com/dascritch/machincast/issues/323)."""
		self.columns.line_menu = lambda position: self.line_menu(self.table.indexAt(position))
		self.empty: EmptyScreen | None = None
		"""L'invitation d'une liste vide, qui remplace son tableau ; aucune dans un choix d'éléments ni pour les sonores."""
		if (actions) and (source.category in INVITATIONS):
			self.empty = EmptyScreen(INVITATIONS[source.category], self)
			self.empty.requested.connect(self.requested_first)
			self.ui.arrangement.addWidget(self.empty)
		self._count()

	def _create_model(self) -> None:
		"""Toute la liste, en mémoire, que Qt filtre et trie."""
		self.plugin_columns = plugin_columns(self.source.category)
		titles = [*self.source.columns, *(column.title for column in self.plugin_columns)]
		if self.source.anomalies:
			titles.insert(0, ANOMALY_COLUMN)
		self.model = QStandardItemModel(0, len(titles), self)
		self.model.setHorizontalHeaderLabels(titles)
		if self.source.anomalies:
			self.model.setHeaderData(0, Qt.Orientation.Horizontal, ANOMALY_TOOLTIP, Qt.ItemDataRole.ToolTipRole)
		self.proxy = FilterWithoutAccents(self)
		self.proxy.setSourceModel(self.model)
		self.proxy.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
		self.proxy.setSortRole(SORT)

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
		"""Relit la liste en base ; une base injoignable laisse la liste telle qu'elle était."""
		try:
			lines = self.source.read(self.connection)
		except psycopg.Error as error:
			log.error(_("unreadable list of {plural}: {error}").format(plural=self.source.plural, error=error))
			return
		value_list = []
		for plugin_column in self.plugin_columns:
			value_list.append(_plugin_values(self.connection, plugin_column))
		assert isinstance(self.model, QStandardItemModel)
		self.model.setRowCount(0)
		for line in lines:
			cells = []
			for text in line.cells:
				cells.append(QStandardItem(text))
			for values in value_list:
				cells.append(QStandardItem(str(values.get(line.identifier, ""))))
			for column, cell in enumerate(cells):
				cell.setData(line.sorts.get(column, cell.text()), SORT)
			if self.source.anomalies:
				marks = ""
				if line.anomaly:
					marks = ANOMALY_COLUMN
				cells.insert(0, QStandardItem(marks))
				cells[0].setData(marks, SORT)
				cells[0].setTextAlignment(Qt.AlignmentFlag.AlignCenter)
			cells[0].setData(line.identifier, IDENTIFIER)
			cells[0].setData(line.name, IDENTIFIER + 1)
			if line.anomaly:
				for cell in cells:
					cell.setToolTip(line.anomaly)
			self.model.appendRow(cells)
		self._count()

	def shut_down(self) -> None:
		"""L'onglet se ferme ; sa liste, gardée, n'a rien à arrêter."""

	def _apply_filter(self, text: str) -> None:
		assert isinstance(self.proxy, FilterWithoutAccents)
		self.proxy.apply_filter(text)
		self._count()

	def _count(self) -> None:
		total = self.model.rowCount()
		self._show_invitation(empty=(total == 0) and (self.filter_.text() == ""))
		visible_list = self.proxy.rowCount()
		# Les lignes en anomalie parmi celles que montre le filtre.
		anomalies = 0
		for row in range(visible_list):
			if self.proxy.index(row, 0).data(Qt.ItemDataRole.ToolTipRole):
				anomalies += 1
		self.count.setText(self._counted(total, visible_list, anomalies))

	def _show_invitation(self, *, empty: bool) -> None:
		"""Une liste sans aucun élément montre son invitation, et rien de son tableau
		(https://github.com/dascritch/machincast/issues/882)."""
		if self.empty is None:
			return
		self.empty.setVisible(empty)
		for widget in (self.filter_, self.count, self.table, self.ui.new):
			widget.setVisible(not empty)

	def _counted(self, total: int, visible_list: int, anomalies: int) -> str:
		if self.filter_.text() != "":
			text = _("{elements} out of {total}").format(elements=self.source.counting(visible_list), total=total)
		else:
			if total == 0:
				text = self.source.no
			else:
				text = self.source.counting(total)
		if anomalies > 0:
			text = _("{text}, of which {anomalies} in anomaly").format(text=text, anomalies=anomalies)
		return text

	def selection(self) -> list[int]:
		"""Les éléments des lignes sélectionnées, dans l'ordre de la liste affichée."""
		index_list = []
		for index in self.table.selectionModel().selectedRows():
			index_list.append(index.row())
		rows = sorted(index_list)
		selection = []
		for row in rows:
			selection.append(self._item(self.proxy.index(row, 0)))
		return selection

	def _item(self, index: QModelIndex) -> int:
		first = self.model.index(self.proxy.mapToSource(index).row(), 0)
		return int(first.data(IDENTIFIER))

	def line_menu(self, index: QModelIndex) -> QMenu | None:
		"""Le menu du clic droit sur cette ligne de la table : sur la sélection si elle en fait partie, sur elle seule
		sinon ; aucun hors d'une ligne, ou pour une liste sans actions. « Dupliquer » ne vaut que pour un élément.
		« Pré-écoute… », en tête, vaut pour la ligne cliquée seule, même dans une sélection."""
		without_actions = (
			(not self.duplicable)
			and (self.grouped_actions == ())
			and (not self.previewable)
			and (self.item_menu is None)
			and (not self._plugin_entries())
		)
		if (not index.isValid()) or (without_actions):
			return None
		clicked = self._item(index)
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
			first = self.model.index(self.proxy.mapToSource(index).row(), 0)
			self.item_menu(menu, clicked, str(first.data(IDENTIFIER + 1)))
		if self._plugin_entries():
			data = {
				"menu": menu,
				"category": self.source.category,
				"identifiers": list(items),
				"clicked": clicked,
				"parent": self,
			}
			plugins.active().points.collect(CONTEXT_MENU_POINT, data)
		return menu

	def _in_item_menu_column(self, index: QModelIndex) -> bool:
		if self.item_menu_column is None:
			return True
		column = self.proxy.mapToSource(index).column()
		if self.source.anomalies:
			column -= 1
		return column == self.item_menu_column

	def _plugin_entries(self) -> bool:
		"""Des plugins ajoutent leurs entrées au clic droit d'une ligne, hors d'un choix d'éléments
		(https://github.com/dascritch/machincast/issues/591)."""
		return (self.with_actions) and (plugins.active().points.subscribers(CONTEXT_MENU_POINT) != [])

	def _open(self, index: QModelIndex) -> None:
		first = self.model.index(self.proxy.mapToSource(index).row(), 0)
		self.opened.emit(self.source.category, int(first.data(IDENTIFIER)), str(first.data(IDENTIFIER + 1)))


class SoundList(List):
	"""La liste des sonores : une recherche parmi les seuls sonores, que la base filtre, trie et rend par pages, hors du
	fil de l'interface (https://github.com/dascritch/machincast/issues/383,
	https://github.com/dascritch/machincast/issues/1005)."""

	def __init__(
		self,
		searches: SearchRepository,
		connection: Connection,
		parent: QWidget | None = None,
		*,
		actions: bool = True,
		view: str | None = None,
	) -> None:
		self.searches = searches
		super().__init__(SOUNDS, connection, parent, actions=actions, view=view)
		show_in(self.columns, self.found)
		self.found.changed.connect(self._count)
		self.count.setText(NOT_READ)

	def _create_model(self) -> None:
		self.found = FoundTable(self.searches, SOUND_LAYOUT, self)
		self.model = self.found
		self.proxy = QIdentityProxyModel(self)
		self.proxy.setSourceModel(self.model)

	def refresh(self) -> None:
		self.found.search(self.filter_.text())

	def shut_down(self) -> None:
		"""L'onglet se ferme : la base n'a plus à chercher pour lui."""
		self.found.halt()

	def _apply_filter(self, text: str) -> None:
		self.table.scrollToTop()
		self.found.search(text)

	def _count(self) -> None:
		page = self.found.page
		self.count.setText((self.found.hindrance) or (self._counted(page.overall, page.total, page.anomalies)))


def create(
	source: Source,
	connection: Connection,
	parent: QWidget | None = None,
	*,
	actions: bool = True,
	view: str | None = None,
	searches: SearchRepository | None = None,
) -> List:
	"""La liste de ces éléments ; celle des sonores les cherche, à défaut de searches, dans la base de la connexion."""
	if source.category != "sound":
		return List(source, connection, parent, actions=actions, view=view)
	repository = (searches) or (search_postgres.in_database_of(connection, SOUND_WORDS))
	return SoundList(repository, connection, parent, actions=actions, view=view)

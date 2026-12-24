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
"""

import logging
import unicodedata
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import cached_property
from itertools import filterfalse
from typing import Protocol

import psycopg
from psycopg.rows import TupleRow
from PySide6.QtCore import (
	QAbstractTableModel,
	QIdentityProxyModel,
	QModelIndex,
	QObject,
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
from machincast.interface import display, groups, preferences
from machincast.interface.columns import Columns
from machincast.interface.drop import FileDrop
from machincast.interface.empty_screen import INVITATIONS, EmptyScreen
from machincast.interface.intents import ADD, label
from machincast.interface.next_broadcast import Broadcast, next_broadcasts
from machincast.interface.queries import lists as queries
from machincast.interface.queries.folding import folded
from machincast.interface.queries.lists import SOUND_ORDER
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
"""Clé de tri d'une durée ou d'une date inconnue : après les autres (https://github.com/dascritch/machincast/issues/302)."""
WITHOUT_DURATION = 1e12
"""Clé de tri d'un fichier dont la durée n'est pas encore mesurée : après les durées connues, avant les streams."""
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


Roles = dict[int, dict[int, object]]
"""Pour chaque rôle, la donnée des colonnes qui en ont une."""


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

	@cached_property
	def roles(self) -> Roles:
		"""Ce que montre une table en mémoire, dont la première colonne marque les anomalies."""
		roles: Roles = {
			Qt.ItemDataRole.DisplayRole: dict(enumerate(["", *self.cells])),
			Qt.ItemDataRole.TextAlignmentRole: {0: Qt.AlignmentFlag.AlignCenter},
			IDENTIFIER: {0: self.identifier},
			IDENTIFIER + 1: {0: self.name},
		}
		if self.anomaly != "":
			roles[Qt.ItemDataRole.DisplayRole][0] = ANOMALY_COLUMN
			roles[Qt.ItemDataRole.ToolTipRole] = dict.fromkeys(range(len(self.cells) + 1), self.anomaly)
		return roles


@dataclass(frozen=True)
class Source:
	"""Un type d'élément : ses colonnes, sa lecture en base, et les mots pour le compter."""

	category: str
	columns: tuple[str, ...]
	read: Callable[[Connection], list[Line]]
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
	paged: bool = False
	"""La liste se lit par pages, triée et filtrée par la base, la suite en descendant (PagedSounds, https://github.com/dascritch/machincast/issues/383)."""


def _text(value: object) -> str:
	if value is None:
		return ""
	return str(value)


def _date(value: object) -> str:
	if not isinstance(value, datetime):
		return ""
	return f"{value.astimezone():%Y-%m-%d %H:%M}"


SOUND_COLUMNS = (_("Artist"), _("Title"), _("Type"), _("State"), _("Duration"), _("Location"))
DURATION_POSITION = SOUND_COLUMNS.index(_("Duration"))


def read_sounds(connection: Connection) -> list[Line]:
	with connection.transaction():
		rows = queries.sounds(connection)
	sounds = []
	for row in rows:
		sounds.append(sound_line(row))
	return sounds


def _state_text(state: str, *, requested_audit: bool) -> str:
	state_text = STATES.get(state, state)
	if requested_audit:
		# https://github.com/dascritch/machincast/issues/114
		state_text = _("{state_text}, audit requested").format(state_text=state_text)
	return state_text


def sound_line(row: tuple[object, ...]) -> Line:
	"""La ligne d'un sonore, lu par SOUND_FIELDS."""
	identifier, artist, title, sound_type, state, requested_audit, duration, location = row
	duration_text = ""
	if sound_type == "stream":
		duration_text = display.duration(None)
	else:
		if isinstance(duration, timedelta):
			duration_text = display.duration(duration)
	# Les durées d'une banque ne se signalent que dans sa fiche, et parmi les relations du sonore, jamais ici
	# (https://github.com/dascritch/machincast/issues/210).
	cells = [
		_text(artist),
		_text(title),
		TYPES.get(str(sound_type), str(sound_type)),
		_state_text(str(state), requested_audit=requested_audit is True),
		duration_text,
	]
	cells.append(_text(location))
	# https://github.com/dascritch/machincast/issues/302 : par les secondes ; sans durée mesurée, après les durées
	# connues ; un stream, sans fin, en dernier.
	duration_sort: float = WITHOUT_DURATION
	if sound_type == "stream":
		duration_sort = AFTER_ALL
	else:
		if isinstance(duration, timedelta):
			duration_sort = duration.total_seconds()
	sound_name = (_text(title)) or (_text(location))
	anomaly = SOUND_IN_ANOMALY.get(str(state), "")
	sorts: dict[int, int | float | str] = {DURATION_POSITION: duration_sort}
	return Line(int(str(identifier)), sound_name, cells, anomaly, sorts)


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
	read_sounds,
	lambda n: counted("{count} sound", "{count} sounds", n),
	_("sounds"),
	_("no sound"),
	_("New stream"),
	label(ADD, _("Add files…")),
	anomalies=True,
	views="sonores",
	paged=True,
)
BANKS = Source(
	"bank",
	(_("Name"), _("Public name"), _("Mode"), _("Do not repeat"), _("Directory")),
	read_banks,
	lambda n: counted("{count} bank", "{count} banks", n),
	_("banks"),
	_("no bank"),
	_("New bank"),
	duplicable=True,
	anomalies=True,
	views="banques",
)
SEQUENCES = Source(
	"sequence",
	(_("Name"), _("Public name"), _("Anomaly")),
	read_sequences,
	lambda n: counted("{count} sequence", "{count} sequences", n),
	_("sequences"),
	_("no sequence"),
	_("New sequence"),
	duplicable=True,
	anomalies=True,
	views="séquences",
)
EVENTS = Source(
	"event",
	EVENT_COLUMNS,
	read_events,
	lambda n: counted("{count} event", "{count} events", n),
	_("events"),
	_("no event"),
	_("New event"),
	duplicable=True,
	anomalies=True,
	views="événements",
)
FEEDS = Source(
	"feed",
	(_("Name"), _("Address"), _("Streams")),
	read_feeds,
	lambda n: counted("{count} feed", "{count} feeds", n),
	_("feeds"),
	_("no feed"),
	_("New feed"),
	views="feeds",
)


def view_name(text: str) -> str:
	"""« feeds », « evenements » : sans accents, ni majuscules, ni espaces."""
	return without_accents(text).replace(" ", "-")


def without_accents(text: str) -> str:
	"""Le texte en minuscules, sans accents ni cédilles : « Été » donne « ete ». Un texte en ASCII n'en a aucun, et un
	filtre en parcourt des dizaines de milliers (https://github.com/dascritch/machincast/issues/780)."""
	lowered = text.casefold()
	if lowered.isascii():
		return lowered
	return "".join(filterfalse(unicodedata.combining, unicodedata.normalize("NFKD", lowered)))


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
		return any(
			self._text in without_accents(str((model.index(row, column, parent).data()) or ("")))
			for column in range(model.columnCount())
		)


def _folding() -> tuple[str, str]:
	"""Les lettres accentuées latines, et leur lettre sans accent en minuscule, comme les donne without_accents :
	pour que la base filtre comme FilterWithoutAccents (https://github.com/dascritch/machincast/issues/383)."""
	accented, plain = "", ""
	for code in range(0xC0, 0x250):
		letter = chr(code)
		base = without_accents(letter)
		if (len(base) == 1) and (base.isascii()) and (base.isalpha()) and (base != letter):
			accented += letter
			plain += base
	return accented, plain


ACCENTED, PLAIN = _folding()


DURATION_SECONDS = "floor(extract(epoch FROM s.duration))::bigint"
DURATION_TEXT = (
	"CASE WHEN s.duration IS NULL THEN ''"
	f" WHEN {DURATION_SECONDS} >= 3600 THEN ({DURATION_SECONDS} / 3600)::text || ':'"
	f" || lpad((mod({DURATION_SECONDS}, 3600) / 60)::text, 2, '0') || ':' || lpad(mod({DURATION_SECONDS}, 60)::text, 2, '0')"
	f" ELSE ({DURATION_SECONDS} / 60)::text || ':' || lpad(mod({DURATION_SECONDS}, 60)::text, 2, '0') END"
)
"""La durée comme display.duration : « 3:34 », « 1:02:05 », rien sans durée mesurée ; un stream n'en a pas."""
DURATION_CHARACTERS = frozenset("0123456789:")
"""Ce dont est faite une durée : un filtre qui a un autre caractère n'en trouve aucune."""
SHOWN_TYPES = {sound_type: without_accents(text) for sound_type, text in TYPES.items()}
SHOWN_TYPES["stream"] += f"\0{without_accents(display.duration(None))}"
SHOWN_STATES = {state: without_accents(_state_text(state, requested_audit=False)) for state in STATES}
SHOWN_AUDITED = {state: without_accents(_state_text(state, requested_audit=True)) for state in STATES}
SHOWN_ANOMALIES = dict.fromkeys(SOUND_IN_ANOMALY, without_accents(ANOMALY_COLUMN))
"""Ce que la table montre d'un sonore, pour le filtre : son type, et la durée inconnue d'un stream ; son état, sans et
avec un audit demandé ; le signe d'une anomalie."""
SOUND_FILTER = " OR ".join(
	(
		f"({folded("COALESCE(s.artist, '')", ACCENTED, PLAIN)} LIKE %s ESCAPE '\\')",
		f"({folded("COALESCE(s.title, '')", ACCENTED, PLAIN)} LIKE %s ESCAPE '\\')",
		f"({folded("COALESCE(s.address, '')", ACCENTED, PLAIN)} LIKE %s ESCAPE '\\')",
		f"(%s AND {DURATION_TEXT} LIKE %s)",
		"(s.type::text = ANY(%s))",
		"(s.state::text = ANY(%s))",
		"(s.audit_requested AND s.state::text = ANY(%s))",
	)
)
"""La condition du filtre des sonores, sur chaque colonne montrée (PagedSounds._filter donne ses paramètres)."""


def _showing(text: str, shown: Mapping[str, str]) -> list[str]:
	"""Les valeurs dont ce que montre la table contient ce texte."""
	return [value for value, label_ in shown.items() if text in label_]


def _state_expression() -> tuple[str, list[object]]:
	"""Le texte de l'état d'un sonore, comme _state_text, en SQL, et ses paramètres."""
	parts: list[str] = []
	values: list[object] = []
	for state, text in STATES.items():
		parts.append("WHEN s.state::text = %s AND s.audit_requested THEN %s WHEN s.state::text = %s THEN %s")
		values += [state, _state_text(state, requested_audit=True), state, text]
	return f"CASE {' '.join(parts)} ELSE s.state::text END", values


def _type_expression() -> tuple[str, list[object]]:
	parts: list[str] = []
	values: list[object] = []
	for sound_type, text in TYPES.items():
		parts.append("WHEN s.type::text = %s THEN %s")
		values += [sound_type, text]
	return f"CASE {' '.join(parts)} ELSE s.type::text END", values


SEARCH_ROWS = 500
"""Les lignes qu'une recherche lit d'un coup, dans l'onglet Sonores avec un filtre comme dans l'onglet Recherche : les
suivantes se lisent en descendant (https://github.com/dascritch/machincast/issues/857)."""


class ShownLine(Protocol):
	@property
	def roles(self) -> Roles: ...


class LinesTable(QAbstractTableModel):
	"""Une table dont la sous-classe tient les lignes en mémoire ; chacune donne ses cellules à la vue qui la montre."""

	def __init__(self, titles: list[str], parent: QObject | None = None) -> None:
		super().__init__(parent)
		self.titles = titles
		self._lines: Sequence[ShownLine] = []

	def rowCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: B008
		if parent.isValid():
			return 0
		return len(self._lines)

	def columnCount(self, parent: QModelIndex | QPersistentModelIndex = QModelIndex()) -> int:  # noqa: B008
		if parent.isValid():
			return 0
		return len(self.titles)

	def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		if (orientation == Qt.Orientation.Horizontal) and (role == Qt.ItemDataRole.DisplayRole):
			return self.titles[section]
		return None

	def data(self, index: QModelIndex | QPersistentModelIndex, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		if not index.isValid():
			return None
		return self._lines[index.row()].roles.get(role, {}).get(index.column())


class PagedSounds(LinesTable):
	"""Les sonores de la liste, lus par pages de preferences.table_rows, triés et filtrés par la base : la vue lit la
	page suivante en arrivant au bas de la table (canFetchMore, fetchMore). Trier ou filtrer relit la première page.
	Les tris et le filtre suivent ceux de FilterWithoutAccents et du tri par SORT, sur les textes montrés
	(https://github.com/dascritch/machincast/issues/383)."""

	def __init__(self, connection: Connection, titles: list[str], parent: QWidget | None = None) -> None:
		super().__init__(titles, parent)
		self.connection = connection
		self._lines: list[Line] = []
		self.total = 0
		"""Les sonores qui passent le filtre."""
		self.overall = 0
		"""Tous les sonores."""
		self.anomalies = 0
		"""Les sonores en anomalie qui passent le filtre."""
		self._text = ""
		self._column = -1
		self._order = Qt.SortOrder.AscendingOrder
		self._read = False

	def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> object:
		if (orientation, section, role) == (Qt.Orientation.Horizontal, 0, Qt.ItemDataRole.ToolTipRole):
			return ANOMALY_TOOLTIP
		return super().headerData(section, orientation, role)

	def canFetchMore(self, parent: QModelIndex | QPersistentModelIndex) -> bool:
		return (not parent.isValid()) and (len(self._lines) < self.total)

	def fetchMore(self, parent: QModelIndex | QPersistentModelIndex) -> None:
		if not self.canFetchMore(parent):
			return
		# Dans une transaction, comme toute requête de l'interface : hors d'un bloc, psycopg en ouvrirait une, qui
		# resterait ouverte, et ce que l'interface écrit ensuite ne serait validé qu'à sa fermeture
		# (https://github.com/dascritch/machincast/issues/560).
		with self.connection.transaction():
			lines = self._following()
		if lines == []:
			self.total = len(self._lines)
			return
		self.beginInsertRows(QModelIndex(), len(self._lines), len(self._lines) + len(lines) - 1)
		self._lines += lines
		self.endInsertRows()

	def sort(self, column: int, order: Qt.SortOrder = Qt.SortOrder.AscendingOrder) -> None:
		self._column, self._order = column, order
		if self._read:
			self.reload()

	def set_filter(self, text: str) -> None:
		self._text = without_accents(text)
		self.reload()

	def reload(self) -> None:
		"""Les comptes, et la première page ; psycopg.Error laisse la liste telle qu'elle était."""
		where, values = self._filter()
		with self.connection.transaction():
			counts = queries.sound_counts(self.connection, where, values, list(SOUND_IN_ANOMALY))
			count_list = []
			for count in counts:
				count_list.append(int(str(count)))
			self.total, self.anomalies, self.overall = count_list
			lines = self._page(0)
		self.beginResetModel()
		self._lines = lines
		self._read = True
		self.endResetModel()

	def _rows(self) -> int:
		"""Les lignes d'une page : celles des fiches, ou, avec un filtre, SEARCH_ROWS."""
		if self._text != "":
			return SEARCH_ROWS
		return preferences.table_rows()

	def _page(self, offset: int) -> list[Line]:
		where, values = self._filter()
		order, order_values = self._ordering()
		rows = queries.sound_page(self.connection, where, [*values, *order_values], order, self._rows(), offset)
		page = []
		for row in rows:
			page.append(sound_line(row))
		return page

	def _following(self) -> list[Line]:
		"""La page qui suit le dernier sonore montré, sans ceux déjà montrés : un sonore renommé entre-temps peut s'être
		placé plus loin (https://github.com/dascritch/machincast/issues/567)."""
		where, values = self._filter()
		order, order_values = self._ordering()
		rows = queries.sound_page_after(
			self.connection,
			where,
			# L'ordre est avant le filtre dans la requête, et ses paramètres aussi.
			[*order_values, *values],
			order,
			self._rows(),
			self._lines[-1].identifier,
			len(self._lines),
		)
		shown = set()
		for line in self._lines:
			shown.add(line.identifier)
		page = []
		for row in rows:
			line = sound_line(row[:-1])
			if line.identifier not in shown:
				page.append(line)
		return page

	def _filter(self) -> tuple[str, list[object]]:
		"""La condition du filtre, sur chaque colonne montrée, et ses paramètres ; vraie sans filtre."""
		text = self._text
		if text == "":
			return "true", []
		escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
		pattern = f"%{escaped}%"
		return SOUND_FILTER, [
			pattern,
			pattern,
			pattern,
			DURATION_CHARACTERS.issuperset(text),
			pattern,
			_showing(text, SHOWN_TYPES),
			_showing(text, SHOWN_STATES) + _showing(text, SHOWN_ANOMALIES),
			_showing(text, SHOWN_AUDITED),
		]

	def _ordering(self) -> tuple[str, list[object]]:
		"""L'ordre de la colonne choisie, comme le tri de la table par SORT, puis l'ordre de la base ; celui de la
		base seul sans colonne choisie."""
		direction = "ASC"
		if self._order == Qt.SortOrder.DescendingOrder:
			direction = "DESC"
		column = self._column
		keys: list[str] = []
		values: list[object] = []
		match column:
			case 0:
				keys = [f"(s.state::text = ANY(%s)) {direction}"]
				values = [list(SOUND_IN_ANOMALY)]
			case _ if column in (1, 2, len(self.titles) - 1):
				expression = {1: "s.artist", 2: "s.title"}.get(column, "s.address")
				keys = [f"lower(COALESCE({expression}, '')) COLLATE \"C\" {direction}"]
			case 3:
				expression, values = _type_expression()
				keys = [f'lower({expression}) COLLATE "C" {direction}']
			case 4:
				expression, values = _state_expression()
				keys = [f'lower({expression}) COLLATE "C" {direction}']
			case 5:
				rank = "CASE WHEN s.type = 'stream' THEN 2 WHEN s.duration IS NULL THEN 1 ELSE 0 END"
				keys = [f"{rank} {direction}", f"s.duration {direction}"]
		return ", ".join([*keys, SOUND_ORDER]), values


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
		titles = list(source.columns)
		self.plugin_columns: list[ListColumn] = []
		"""Les colonnes des plugins, après celles de la liste ; pas dans une liste lue par pages."""
		if not source.paged:
			self.plugin_columns = plugin_columns(source.category)
		for column in self.plugin_columns:
			titles.append(column.title)
		if source.anomalies:
			titles.insert(0, ANOMALY_COLUMN)
		self.model: QStandardItemModel | PagedSounds
		self.proxy: FilterWithoutAccents | QIdentityProxyModel
		self.paged: PagedSounds | None = None
		if source.paged:
			# Triée et filtrée par la base, par pages (https://github.com/dascritch/machincast/issues/383) : la vue
			# passe le tri à PagedSounds à travers le proxy, et lui demande la page suivante en descendant.
			self.paged = PagedSounds(connection, titles, self)
			self.model = self.paged
			self.proxy = QIdentityProxyModel(self)
			self.proxy.setSourceModel(self.model)
		else:
			standard = QStandardItemModel(0, len(titles), self)
			standard.setHorizontalHeaderLabels(titles)
			if source.anomalies:
				standard.setHeaderData(0, Qt.Orientation.Horizontal, ANOMALY_TOOLTIP, Qt.ItemDataRole.ToolTipRole)
			self.model = standard
			filtering = FilterWithoutAccents(self)
			filtering.setSourceModel(standard)
			filtering.setSortCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
			filtering.setSortRole(SORT)
			self.proxy = filtering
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
			if self.paged is not None:
				self.paged.reload()
				self._count()
				return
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

	def _apply_filter(self, text: str) -> None:
		if isinstance(self.proxy, FilterWithoutAccents):
			self.proxy.apply_filter(text)
		else:
			if self.paged is not None:
				try:
					self.paged.set_filter(text)
				except psycopg.Error as error:
					log.error(_("unreadable list of {plural}: {error}").format(plural=self.source.plural, error=error))
		self._count()

	def _count(self) -> None:
		if self.paged is not None:
			self._show_count(self.paged.overall, self.paged.total, self.paged.anomalies)
			return
		total = self.model.rowCount()
		self._show_invitation(empty=(total == 0) and (self.filter_.text() == ""))
		visible_list = self.proxy.rowCount()
		# Les lignes en anomalie parmi celles que montre le filtre.
		anomalies = 0
		for row in range(visible_list):
			if self.proxy.index(row, 0).data(Qt.ItemDataRole.ToolTipRole):
				anomalies += 1
		self._show_count(total, visible_list, anomalies)

	def _show_invitation(self, *, empty: bool) -> None:
		"""Une liste sans aucun élément montre son invitation, et rien de son tableau
		(https://github.com/dascritch/machincast/issues/882)."""
		if self.empty is None:
			return
		self.empty.setVisible(empty)
		for widget in (self.filter_, self.count, self.table, self.ui.new):
			widget.setVisible(not empty)

	def _show_count(self, total: int, visible_list: int, anomalies: int) -> None:
		if self.filter_.text() != "":
			text = _("{elements} out of {total}").format(elements=self.source.counting(visible_list), total=total)
		else:
			if total == 0:
				text = self.source.no
			else:
				text = self.source.counting(total)
		if anomalies > 0:
			text = _("{text}, of which {anomalies} in anomaly").format(text=text, anomalies=anomalies)
		self.count.setText(text)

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

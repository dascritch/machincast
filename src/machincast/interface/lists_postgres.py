"""Les listes sur PostgreSQL (https://github.com/dascritch/machincast/issues/1009) : create fait la liste d'un genre, qui
cherche dans la base (machincast.interface.search_postgres).

Ce que la recherche ne trouve pas en base se lit ici, en notes (search_repository.Note) : la prochaine diffusion et la
récurrence des événements, ce que les plugins en disent, et leurs colonnes. read_notes tourne hors du fil de l'interface,
sur la connexion de la recherche, une fois par lecture de la liste : ce qu'il appelle ne touche pas à l'écran.
"""

import logging
from collections.abc import Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from functools import partial

import psycopg
from psycopg.rows import TupleRow
from PySide6.QtCore import QTimeZone
from PySide6.QtWidgets import QWidget

from machincast import plugins
from machincast.clock import Clock, SystemClock
from machincast.i18n import _
from machincast.interface.lists import (
	EVENTS_LIST_POINT,
	ON_AIR,
	WORDS,
	EventNote,
	List,
	ListColumn,
	Source,
	plugin_columns,
)
from machincast.interface.next_broadcast import Broadcast, next_broadcasts
from machincast.interface.queries import lists as queries
from machincast.interface.search_postgres import in_database_of
from machincast.interface.search_repository import Note
from machincast.shared import week
from machincast.shared.grid import DAY_NAMES, DAYS
from machincast.shared.grid_postgres import PostgresGrid

log = logging.getLogger(__name__)

Connection = psycopg.Connection[TupleRow]
SYSTEM_CLOCK = SystemClock()
AFTER_DAYS = "~"
"""Devant la clé de tri d'une récurrence sans jour, que dit un plugin : après les jours, que des chiffres classent."""


def create(
	source: Source,
	connection: Connection,
	parent: QWidget | None = None,
	*,
	clock: Clock = SYSTEM_CLOCK,
	actions: bool = True,
	view: str | None = None,
	among: Sequence[int] | None = None,
) -> List:
	"""La liste de ce genre, cherchée dans la base de cette connexion, avec les colonnes des plugins. clock donne l'instant
	où se calculent les prochaines diffusions ; le reste est comme pour List."""
	columns = plugin_columns(source.category)
	zone = bytes(QTimeZone.systemTimeZoneId().data()).decode()
	searches = in_database_of(connection, WORDS, zone, partial(read_notes, source.category, columns, clock))
	titles = [column.title for _plugin, column in columns]
	return List(source, searches, parent, actions=actions, view=view, added=titles, among=among)


def read_notes(
	category: str, columns: Sequence[tuple[str, ListColumn]], clock: Clock, connection: Connection
) -> dict[int, Note]:
	"""Les notes des éléments de ce genre qui en ont ; columns, les colonnes des plugins, chacune avec le sien."""
	notes: dict[int, Note] = {}
	if category == "event":
		notes = _notes_of_events(connection, clock.now())
	values = [_plugin_values(connection, plugin, column) for plugin, column in columns]
	for identifier in set[int]().union(*values):
		texts = tuple(str(texts_of.get(identifier, "")) for texts_of in values)
		notes[identifier] = replace(notes.get(identifier, Note()), columns=texts)
	return notes


def _notes_of_events(connection: Connection, moment: datetime) -> dict[int, Note]:
	"""La récurrence et la prochaine diffusion des événements (https://github.com/dascritch/machincast/issues/670)."""
	with connection.transaction():
		days = {int(identifier): list(day_list) for identifier, day_list in queries.recurrences(connection)}
		broadcasts = next_broadcasts(PostgresGrid(connection, plugins.active().points), moment)
		said = event_notes(connection)
	notes = {}
	for identifier in {*days, *broadcasts, *said}:
		of_plugins = said.get(identifier, EventNote())
		recurrence, recurrence_key = _recurrence(days.get(identifier, []), of_plugins)
		broadcast, next_key = _next_broadcast(broadcasts.get(identifier), moment)
		notes[identifier] = Note(recurrence, recurrence_key, broadcast, next_key, of_plugins.replaces_items)
	return notes


def _recurrence(days: list[str], note: EventNote) -> tuple[str, str]:
	"""La récurrence à montrer, et ce qui la trie : les jours, dans l'ordre de la semaine, du premier jour réglé
	(https://github.com/dascritch/machincast/issues/762), ou ce qu'un plugin en dit, qui sans jour vient après eux."""
	order = week.ordered_days()
	ranks = sorted(order.index(DAYS.index(day)) for day in days)
	text = ", ".join(DAY_NAMES[order[rank]] for rank in ranks)
	key = "".join(str(rank) for rank in ranks)
	if note.recurrence is not None:
		text = note.recurrence
	if (key == "") and (text != ""):
		key = f"{AFTER_DAYS}{text}"
	return text, key


def _next_broadcast(broadcast: Broadcast | None, moment: datetime) -> tuple[str, str]:
	"""La prochaine diffusion à montrer, et ce qui la trie : « à l'antenne », avant toute date ; la date et l'heure ; ou
	rien."""
	if broadcast is None:
		return "", ""
	if broadcast.on_air(moment):
		return ON_AIR, "0"
	text = f"{broadcast.start:%Y-%m-%d %H:%M}"
	return text, text


def _plugin_values(connection: Connection, plugin: str, column: ListColumn) -> Mapping[int, str]:
	"""Les valeurs d'une colonne d'un plugin ; son erreur est consignée, et la colonne reste vide."""
	try:
		with connection.transaction():
			return column.values(plugins.active().points.access(plugin, connection))
	except Exception:  # la colonne d'un plugin n'empêche pas la liste de se lire
		log.exception(_("plugin column “{title}”: unreadable values").format(title=column.title))
		return {}


def event_notes(connection: Connection) -> dict[int, EventNote]:
	"""Ce que les plugins disent des événements ; une réponse d'un autre type est consignée, et laissée."""
	found: dict[int, EventNote] = {}
	for plugin, answer in plugins.active().points.collect(EVENTS_LIST_POINT, {}, connection):
		if not isinstance(answer, Mapping):
			log.warning(_("plugin “{plugin}”: notes on the events are expected").format(plugin=plugin))
			answer = {}
		for identifier, note in answer.items():
			if (isinstance(identifier, int)) and (isinstance(note, EventNote)):
				found[identifier] = note
	return found


def calls_stream(connection: Connection, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
	"""Un stream parmi ces sonores, dans ces banques, ou dans ces séquences et leurs banques."""
	with connection.transaction():
		return queries.streams_called(connection, sounds, banks, sequences)

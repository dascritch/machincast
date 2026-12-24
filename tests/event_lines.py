"""Les lignes de l'onglet Événements, lues comme il les lit, sans l'ouvrir : pour les plugins qui les annotent
(https://github.com/dascritch/machincast/issues/661, https://github.com/dascritch/machincast/issues/1009).
"""

import threading
from functools import partial
from typing import Any

import psycopg

from machincast.clock import Clock
from machincast.interface.lists import EVENTS, WORDS
from machincast.interface.lists_postgres import read_notes
from machincast.interface.search_postgres import in_database_of
from machincast.interface.search_repository import Criteria
from machincast.shared.result import Err, Ok


def event_lines(connection: psycopg.Connection[Any], clock: Clock) -> dict[str, dict[str, str]]:
	"""Par nom d'événement, ce que montre chaque colonne, par son titre."""
	searches = in_database_of(connection, WORDS, notes=partial(read_notes, "event", [], clock))
	match searches.page(Criteria(category="event"), None, None, threading.Event()):
		case Ok(value=page):
			rows = [EVENTS.layout.row(found) for found in page.results]
			return {row.found.name: dict(zip(EVENTS.layout.titles, row.cells, strict=True)) for row in rows}
		case Err(error=reason):
			raise AssertionError(reason)

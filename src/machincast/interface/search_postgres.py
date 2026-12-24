"""L'adaptateur PostgreSQL de la recherche (https://github.com/dascritch/machincast/issues/1005).

Chaque page ouvre sa connexion et la ferme : une recherche court hors du fil de l'interface, dont la connexion ne sert que
dans le sien. Tant que la base cherche, un autre fil guette stop, et demande à la base d'abandonner dès qu'il est posé.
"""

import threading
from collections.abc import Callable, Generator, Mapping
from contextlib import contextmanager, suppress
from functools import partial
from pathlib import Path

import psycopg
from psycopg.rows import TupleRow

from machincast.database import Role, open_connection
from machincast.interface.queries import search as queries
from machincast.interface.queries.folding import searched, without_accents
from machincast.interface.search_repository import After, Criteria, Found, FoundPage, Words
from machincast.shared.result import Err, Ok, Result

Connection = psycopg.Connection[TupleRow]
WATCHING = 0.01
"""Secondes entre deux regards sur stop."""
CANCELLING = 1.0
"""Secondes laissées à la base pour recevoir une demande d'abandon."""


@contextmanager
def _stoppable(connection: Connection, stop: threading.Event) -> Generator[None]:
	"""Les requêtes du bloc s'arrêtent, en erreur, dès que stop est posé. La demande se répète jusqu'à la fin du bloc :
	faite entre deux requêtes, elle n'arrête rien."""
	over = threading.Event()

	def watch() -> None:
		while not over.wait(WATCHING):
			if stop.is_set():
				with suppress(psycopg.Error):
					connection.cancel_safe(timeout=CANCELLING)

	watcher = threading.Thread(target=watch, name="search watcher", daemon=True)
	watcher.start()
	try:
		yield
	finally:
		over.set()
		watcher.join()


def _shows(words: tuple[str, ...], text: str) -> bool:
	"""Un de ces mots contient le texte, donné sans accents ni majuscules."""
	return any(text in without_accents(word) for word in words)


def _ranked(words: Mapping[str, tuple[str, ...]]) -> list[str]:
	"""Les valeurs de la base, dans l'ordre alphabétique de leur texte montré."""
	return sorted(words, key=lambda value: words[value][0].lower())


class PostgresSearch:
	"""Adaptateur PostgreSQL pour SearchRepository."""

	def __init__(self, connect: Callable[[], Connection], words: Words) -> None:
		"""connect ouvre une connexion à la base, sous le rôle de l'interface."""
		self.connect = connect
		self.types = words.types
		self.states = {f"{state} {audited}".lower(): shown for (state, audited), shown in words.states.items()}
		self.ranked = [_ranked(self.types), _ranked(self.states)]

	def _values(self, criteria: Criteria) -> list[object]:
		"""Les valeurs de queries.QUERY."""
		text = without_accents(criteria.text)
		types = [value for value, words in self.types.items() if _shows(words, text)]
		states = [value for value, words in self.states.items() if _shows(words, text)]
		return [text, searched(text), types, states, *self.ranked]

	def page(
		self, criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		"""Une page et ses comptes, lus dans une même transaction ; une recherche arrêtée rend une erreur, comme une base
		injoignable."""
		values = self._values(criteria)
		overall = 0
		try:
			with self.connect() as connection, _stoppable(connection, stop), connection.transaction():
				if criteria.category is not None:
					overall = queries.count_sounds(connection)
				if after is None:
					rows = queries.first_page(connection, criteria, values, limit)
				else:
					rows = queries.page_after(connection, criteria, values, limit, after)
		except psycopg.Error as error:
			return Err(str(error))
		total, anomalies = next((row[-2:] for row in rows), (0, 0))
		return Ok(FoundPage([Found(*row[:-2]) for row in rows], total, anomalies, overall))


def in_database_of(connection: Connection, words: Words) -> PostgresSearch:
	"""La recherche dans la base de cette connexion, dont elle reprend le socket et le nom."""
	socket, database = Path(str(connection.info.host)), connection.info.dbname
	return PostgresSearch(partial(open_connection, socket, database, Role.INTERFACE), words)

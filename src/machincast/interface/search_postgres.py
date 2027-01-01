"""L'adaptateur PostgreSQL de la recherche (https://github.com/dascritch/machincast/issues/1005).

Chaque page ouvre sa connexion et la ferme : une recherche court hors du fil de l'interface, dont la connexion ne sert que
dans le sien. Tant que la base cherche, un autre fil guette stop, et demande à la base d'abandonner dès qu'il est posé.

Ce qu'une liste montre et que la base ne sait pas, la prochaine diffusion d'un événement ou la colonne d'un plugin, est
donné par notes et passe dans la requête : le filtre et le tri en tiennent compte. Long à lire, il se lit une fois par
lecture de la liste (Criteria.reading), pas à chaque lettre du filtre (https://github.com/dascritch/machincast/issues/1009).
"""

import json
import threading
from collections.abc import Callable, Generator, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import asdict
from functools import partial
from pathlib import Path
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.database import Role, open_connection
from machincast.interface.folding import without_accents
from machincast.interface.queries import search as queries
from machincast.interface.queries.filtering import values as filter_values
from machincast.interface.queries.folding import searched
from machincast.interface.search_repository import (
	After,
	Criteria,
	Found,
	FoundBank,
	FoundEvent,
	FoundFeed,
	FoundPage,
	FoundSound,
	Note,
	Words,
)
from machincast.shared.result import Err, Ok, Result

Connection = psycopg.Connection[TupleRow]
Notes = Callable[[Connection], Mapping[int, Note]]
"""Ce que la base ne sait pas des éléments d'une liste, par identifiant."""
SHAPES: Mapping[str | None, type[Found]] = {
	None: Found,
	"sound": FoundSound,
	"bank": FoundBank,
	"sequence": Found,
	"event": FoundEvent,
	"feed": FoundFeed,
}
"""Ce que rend une recherche, selon le genre cherché."""
COUNTS = ("total", "anomalies")
"""Les comptes, que porte chaque ligne d'une page."""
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


def _found(category: str | None, row: dict[str, Any]) -> Found:
	"""Un élément, sans les comptes que porte sa ligne ; ce que la base n'a pas garde sa valeur par défaut."""
	fields = {name: value for name, value in row.items() if (name not in COUNTS) and (value is not None)}
	fields["columns"] = tuple(fields.get("columns", ()))
	return SHAPES[category](**fields)


def _nothing(_connection: Connection) -> Mapping[int, Note]:
	return {}


class PostgresSearch:
	"""Adaptateur PostgreSQL pour SearchRepository."""

	def __init__(
		self, connect: Callable[[], Connection], words: Words, zone: str = "UTC", notes: Notes = _nothing
	) -> None:
		"""connect ouvre une connexion à la base, sous le rôle de l'interface ; zone, le fuseau horaire du poste, par son
		nom, « Europe/Paris »."""
		self.connect = connect
		self.zone = zone
		self.notes = notes
		self.shown = {code: without_accents("\n".join(texts)) for code, texts in words.items()}
		"""Les textes de chaque code, tels que le filtre les cherche."""
		self.ranked = sorted(words, key=lambda code: without_accents(words[code][0]))
		"""Les codes, dans l'ordre alphabétique de leur texte montré."""
		self._reading: int | None = None
		self._noted = "[]"
		"""Les notes de cette lecture, telles que la requête les reçoit."""

	def _notes_of(self, connection: Connection, reading: int) -> str:
		if reading != self._reading:
			notes = self.notes(connection)
			self._noted = json.dumps([{"id": identifier, **asdict(note)} for identifier, note in notes.items()])
			self._reading = reading
		return self._noted

	def _values(self, criteria: Criteria, notes: str) -> list[object]:
		"""Les valeurs de queries.QUERY, de queries.NOTES, puis des filtres."""
		tag = None
		if criteria.tagging is not None:
			tag = criteria.tagging.tag
		text = without_accents(criteria.text)
		matched = [code for code, shown in self.shown.items() if text in shown]
		asked = [text, searched(text), matched, self.ranked, _listed(criteria.among), self.zone, tag, notes]
		return [*asked, *filter_values(criteria.filters)]

	def page(
		self, criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		"""Une page et ses comptes, lus dans une même transaction ; une recherche arrêtée rend une erreur, comme une base
		injoignable. Les notes se lisent avant, jusqu'au bout : la recherche suivante s'en sert."""
		overall = 0
		try:
			with self.connect() as connection:
				values = self._values(criteria, self._notes_of(connection, criteria.reading))
				with _stoppable(connection, stop), connection.transaction():
					queries.run_uncompiled(connection)
					if criteria.category is not None:
						overall = queries.count_elements(connection, criteria.category, _listed(criteria.among))
					if after is None:
						rows = queries.first_page(connection, criteria, values, limit)
					else:
						rows = queries.page_after(connection, criteria, values, limit, after)
		except psycopg.Error as error:
			return Err(str(error))
		total, anomalies = next(((row["total"], row["anomalies"]) for row in rows), (0, 0))
		return Ok(FoundPage([_found(criteria.category, row) for row in rows], total, anomalies, overall))


def _listed(among: Sequence[int] | None) -> list[int] | None:
	if among is None:
		return None
	return list(among)


def in_database_of(connection: Connection, words: Words, zone: str = "UTC", notes: Notes = _nothing) -> PostgresSearch:
	"""La recherche dans la base de cette connexion, dont elle reprend le socket et le nom."""
	socket, database = Path(str(connection.info.host)), connection.info.dbname
	return PostgresSearch(partial(open_connection, socket, database, Role.INTERFACE), words, zone, notes)

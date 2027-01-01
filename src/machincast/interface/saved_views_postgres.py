"""L'adaptateur PostgreSQL des vues enregistrées (https://github.com/dascritch/machincast/issues/827) : une ligne de la
table parameters par vue, sous une clé à elle, pour que deux postes qui en enregistrent chacun une ne s'écrasent pas."""

import uuid
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.filters import Filter, Operator
from machincast.interface.folding import without_accents
from machincast.interface.saved_views_repository import SavedView
from machincast.interface.transaction_postgres import transaction
from machincast.shared import parameters

SCOPE = "views"
"""La portée des vues dans la table parameters."""


def _filter(stored: Mapping[str, Any]) -> Filter:
	return Filter(**{**stored, "operator": Operator(stored["operator"])})


def _view(stored: parameters.Parameter) -> SavedView:
	filters = tuple(map(_filter, stored.public["filters"]))
	return SavedView(**{**stored.public, "filters": filters, "key": stored.name})


@dataclass(frozen=True)
class PostgresSavedViews:
	connection: psycopg.Connection[TupleRow]

	def views(self, table: str) -> list[SavedView]:
		with transaction(self.connection):
			stored = parameters.read_scope(self.connection, SCOPE, None)
		found = [view for view in map(_view, stored) if view.table == table]
		return sorted(found, key=lambda view: (without_accents(view.name), view.key))

	def save(self, view: SavedView) -> None:
		kept = asdict(view)
		key = (kept.pop("key")) or (uuid.uuid4().hex)
		with transaction(self.connection):
			parameters.write(self.connection, (SCOPE, key), kept, {}, None)

	def delete(self, view: SavedView) -> None:
		with transaction(self.connection):
			parameters.delete(self.connection, SCOPE, view.key)

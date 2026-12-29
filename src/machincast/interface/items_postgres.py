"""L'adaptateur PostgreSQL de la liste d'éléments d'une séquence ou d'un événement
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.elements_postgres import PostgresElements
from machincast.interface.items_repository import ItemPage, ListItem
from machincast.interface.list_ports import ListPorts
from machincast.interface.queries import items as queries
from machincast.interface.transaction_postgres import transaction


@dataclass(frozen=True)
class PostgresItems:
	connection: psycopg.Connection[TupleRow]
	category: str
	"""« sequence » ou « event » : celle, ou celui, dont c'est la liste."""

	def page(self, parent: int, after: int, limit: int | None) -> ItemPage:
		with transaction(self.connection):
			return queries.page(self.connection, self.category, parent, after, limit)

	def replace(self, parent: int, items: list[ListItem]) -> None:
		with transaction(self.connection):
			queries.replace(self.connection, self.category, parent, items)


def list_ports(connection: psycopg.Connection[TupleRow], category: str) -> ListPorts:
	return ListPorts(PostgresItems(connection, category), PostgresElements(connection))

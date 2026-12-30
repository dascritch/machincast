"""Les ports du serveur web construits sur une connexion PostgreSQL de test
(https://github.com/dascritch/machincast/issues/1177)."""

from collections.abc import Callable, Iterator
from contextlib import contextmanager

import psycopg
from psycopg.rows import TupleRow

from machincast.plugins.points import Points
from machincast.shared.grid_postgres import PostgresGrid
from machincast.shared.grid_repository import GridRepository
from machincast.webserver.antenna_postgres import PostgresAntenna
from machincast.webserver.antenna_repository import AntennaRepository
from machincast.webserver.catalogue_postgres import PostgresCatalogue
from machincast.webserver.catalogue_repository import CatalogueRepository
from machincast.webserver.portal import GridOf
from machincast.webserver.sessions_postgres import PostgresSessions
from machincast.webserver.sessions_repository import SessionRepository

Connect = Callable[[], psycopg.Connection[TupleRow]]


def sessions(connect: Connect) -> SessionRepository:
	return PostgresSessions(connect)


def catalogue(connect: Connect) -> CatalogueRepository:
	return PostgresCatalogue(connect)


def antenna(connect: Connect) -> AntennaRepository:
	return PostgresAntenna(connect)


def grid_reader(connect: Connect, points: Points | None = None) -> GridOf:
	@contextmanager
	def open_grid() -> Iterator[GridRepository]:
		with connect() as connection:
			yield PostgresGrid(connection, points)

	return open_grid

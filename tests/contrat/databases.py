"""La base des suites de contrat de l'interface (https://github.com/dascritch/machincast/issues/1159).

contract_database rend une connexion à une base vide : celle du poste (fixture empty_database), ou, en CI, sans
tests/conftest.py, un PostgreSQL jetable de Testcontainers, un seul pour toutes ces suites. Sans l'un ni l'autre, la
moitié PostgreSQL d'une suite est ignorée, avec un message.
"""

import functools
from collections.abc import Callable
from functools import partial
from typing import Any

import psycopg
import pytest

from machincast.database import Role, apply_migrations

Connection = psycopg.Connection[Any]
Connect = Callable[[], Connection]
POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat_interface"
EMPTIED = (
	"events, sequences, banks, sounds, feeds, log, airplay, api_users, api_sessions, api_browsers,"
	" bank_directories, bank_sounds, event_items, sequence_items, event_skips, parameters"
)


@functools.cache
def _container() -> Connect:
	"""Un PostgreSQL jetable, aux migrations passées. Testcontainers l'arrête à la fin du processus."""
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		server = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		server.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	host, port = server.get_container_host_ip(), int(server.get_exposed_port(5432))
	apply_migrations(f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}")
	return partial(psycopg.connect, host=host, port=port, user="test", password="test", dbname=DATABASE)


def contract_database(request: pytest.FixtureRequest) -> Connect:
	"""De quoi ouvrir une connexion à une base vide."""
	try:
		request.getfixturevalue("empty_database")
	except pytest.FixtureLookupError:
		connect = _container()
		with connect() as connection:
			connection.execute(f"TRUNCATE {EMPTIED} CASCADE")
		return connect
	from tests.database_fixtures import sample_database_parameters

	socket, database = sample_database_parameters()
	return partial(psycopg.connect, host=str(socket), dbname=database)


def as_interface(connect: Connect) -> Connection:
	"""La connexion d'un adaptateur, sous le rôle de l'interface, comme en production."""
	connection = connect()
	connection.execute(f"SET ROLE {Role.INTERFACE}")
	connection.commit()
	return connection

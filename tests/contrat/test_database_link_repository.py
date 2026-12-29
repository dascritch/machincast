"""Suite de contrat du port de la connexion à la base (https://github.com/dascritch/machincast/issues/1229).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import psycopg
import pytest

from machincast.interface.database_link_postgres import PostgresDatabaseLink
from machincast.interface.database_link_repository import DatabaseLink
from machincast.interface.transaction_postgres import transaction
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import Connection, as_interface, contract_database
from tests.doubles.database_link import InMemoryDatabaseLink


@dataclass(frozen=True)
class Case:
	link: DatabaseLink
	cut: Callable[[], None]
	"""La base coupe la connexion en place, ce qu'une lecture vient de découvrir."""
	refuse: Callable[[str], None]
	"""Ce que répond la base à une nouvelle connexion ; vide, elle l'accepte."""


class Server:
	"""La base de test, qui peut refuser une connexion."""

	def __init__(self, connect: Callable[[], Connection]) -> None:
		self.connect = connect
		self.refusal = ""
		self.opened: list[Connection] = []

	def open(self) -> Connection:
		if self.refusal != "":
			raise psycopg.OperationalError(self.refusal)
		self.opened.append(as_interface(self.connect))
		return self.opened[-1]

	def refuse(self, refusal: str) -> None:
		self.refusal = refusal


@pytest.fixture
def server(request: pytest.FixtureRequest) -> Iterator[Server]:
	found = Server(contract_database(request))
	yield found
	for connection in found.opened:
		connection.close()


def _cut(server: Server, link: PostgresDatabaseLink) -> None:
	with server.connect() as owner:
		owner.execute("SELECT pg_terminate_backend(%s)", (link.connection.info.backend_pid,))
	with pytest.raises(Unreachable), transaction(link.connection):
		link.connection.execute("SELECT 1")


@pytest.fixture
def postgresql(server: Server) -> Case:
	link = PostgresDatabaseLink(server.open)
	return Case(link, lambda: _cut(server, link), server.refuse)


@pytest.fixture
def memory() -> Case:
	link = InMemoryDatabaseLink()

	def cut() -> None:
		link.cut = True

	def refuse(refusal: str) -> None:
		link.error = refusal

	return Case(link, cut, refuse)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_cut_connection_is_lost_until_another_replaces_it(case: Case) -> None:
	assert not case.link.lost()
	case.cut()
	assert case.link.lost()
	case.link.open()
	assert case.link.lost()
	case.link.replace()
	assert not case.link.lost()


def test_a_stopped_database_is_unreachable_and_leaves_the_connection_lost(case: Case) -> None:
	case.cut()
	case.refuse("la base est arrêtée")
	with pytest.raises(Unreachable, match="la base est arrêtée"):
		case.link.open()
	case.link.replace()
	assert case.link.lost()
	case.refuse("")
	case.link.open()
	case.link.replace()
	assert not case.link.lost()


def test_what_was_built_on_the_lost_connection_uses_the_new_one(server: Server) -> None:
	link = PostgresDatabaseLink(server.open)
	kept = link.connection
	_cut(server, link)
	link.open()
	link.replace()
	with transaction(kept):
		assert kept.execute("SELECT current_role").fetchone() == ("machincast_interface",)


def test_what_a_cut_interrupted_is_never_written(server: Server) -> None:
	link = PostgresDatabaseLink(server.open)
	with pytest.raises(Unreachable), transaction(link.connection):
		link.connection.execute("INSERT INTO sequences (internal_name) VALUES ('Coupée')")
		_cut(server, link)
		link.connection.execute("INSERT INTO sequences (internal_name) VALUES ('Suite')")
	link.open()
	link.replace()
	with transaction(link.connection):
		assert link.connection.execute("SELECT count(*) FROM sequences").fetchone() == (0,)

"""Suite de contrat du port du fil musical garanti (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass

import pytest

from machincast.interface.background_postgres import PostgresBackground
from machincast.interface.background_repository import BackgroundRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.background import InMemoryBackground

NAMES = ("Fil musical", "Fil musical 3", "Fil musicalement", "Autre fil musical", "100% fil")


@dataclass(frozen=True)
class Case:
	"""L'adaptateur, aux émissions NAMES, et à un fil musical supprimé, « Fil musical 2 »."""

	background: BackgroundRepository
	created: Callable[[], dict[str, str]]
	"""Les fils musicaux qui ne sont pas supprimés, sans début, sans fin ni élément, et le nom canonique de chacun."""
	lose: Callable[[], None]


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		owner.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at)"
			" SELECT name, 'show', '2026-10-19 07:00', '2026-10-19 08:00' FROM unnest(%s::text[]) AS name",
			(list(NAMES),),
		)
		owner.execute(
			"INSERT INTO events (internal_name, priority, deleted_at)"
			" VALUES ('Fil musical 2', 'background_programming', now())"
		)

		def created() -> dict[str, str]:
			lines = owner.execute(
				"SELECT internal_name, properties ->> 'automatically_created_for' FROM events e"
				" WHERE priority = 'background_programming' AND deleted_at IS NULL AND starts_at IS NULL"
				" AND ends_at IS NULL AND NOT EXISTS (SELECT FROM event_items i WHERE i.event_id = e.id)"
			)
			return dict(lines.fetchall())

		yield Case(PostgresBackground(writer), created, writer.close)


@pytest.fixture
def memory() -> Case:
	repository = InMemoryBackground()
	repository.names = list(NAMES)

	def lose() -> None:
		repository.error = "connexion perdue"

	return Case(repository, lambda: repository.backgrounds, lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_a_deleted_background_does_not_count_and_a_created_one_does(case: Case) -> None:
	assert not case.background.exists()
	case.background.insert("Fil musical 2", "Background programming")
	assert case.background.exists()
	assert case.created() == {"Fil musical 2": "Background programming"}


def test_names_are_the_name_itself_or_followed_by_a_space(case: Case) -> None:
	assert case.background.names_like("Fil musical") == {"Fil musical", "Fil musical 3"}
	assert case.background.names_like("Nuit") == set()


def test_an_error_undoes_what_was_written_together(case: Case) -> None:
	with pytest.raises(ZeroDivisionError), case.background.together():
		case.background.insert("Fil musical 2", "Background programming")
		raise ZeroDivisionError
	assert case.created() == {}


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (
		case.background.exists,
		lambda: case.background.names_like("Fil musical"),
		lambda: case.background.insert("Nuit", "Background programming"),
	):
		with pytest.raises(Unreachable):
			operation()
	with pytest.raises(Unreachable), case.background.together():
		pass

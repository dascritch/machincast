"""Suite de contrat du port des vues enregistrées (https://github.com/dascritch/machincast/issues/827).

Une seule suite, jouée sur les deux adaptateurs : la doublure et PostgresSavedViews, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import replace

import pytest

from machincast.interface.filters import Filter, Operator
from machincast.interface.saved_views_postgres import PostgresSavedViews
from machincast.interface.saved_views_repository import SavedView, SavedViewsRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.saved_views import InMemorySavedViews

MORNING = SavedView(
	"airplay",
	"Matinale sans identifiants",
	(
		Filter("event", "Matinale"),
		Filter("bank", "Identifiant station", keeps=False),
		Filter("tag", "7", operator=Operator.CARRIES, label="Ambiance : festif"),
	),
	"café",
	"Début",
	descending=True,
)
QUIET = SavedView("airplay", "écoute calme", text="calme")
LONG = SavedView("sound", "Longs", (Filter("plays", "50", operator=Operator.MORE),))

type Case = tuple[SavedViewsRepository, Callable[[], None]]
"""L'adaptateur, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with as_interface(connect) as writer:
		yield PostgresSavedViews(writer), writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySavedViews()

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def _saved(repository: SavedViewsRepository, table: str) -> list[SavedView]:
	"""Sans leur clé, que choisit l'adaptateur."""
	return [replace(view, key="") for view in repository.views(table)]


def test_without_any_saving_there_is_no_view(case: Case) -> None:
	repository, _lose = case

	assert list(repository.views("airplay")) == []


def test_each_table_has_its_views_by_name(case: Case) -> None:
	repository, _lose = case
	for view in (MORNING, LONG, QUIET):
		repository.save(view)

	assert _saved(repository, "airplay") == [QUIET, MORNING]
	assert _saved(repository, "sound") == [LONG]


def test_the_text_of_a_filter_is_kept_with_it(case: Case) -> None:
	"""Un filtre se compare sans son texte : la vue le garde, pour sa pilule."""
	repository, _lose = case
	repository.save(MORNING)

	(found,) = repository.views("airplay")
	assert [filter_.label for filter_ in found.filters] == ["", "", "Ambiance : festif"]


def test_a_view_read_then_saved_again_replaces_itself(case: Case) -> None:
	repository, _lose = case
	repository.save(MORNING)
	(found,) = repository.views("airplay")

	repository.save(replace(found, name="Matin", filters=()))

	(renamed,) = repository.views("airplay")
	assert (renamed.key, renamed.name, renamed.filters, renamed.text) == (found.key, "Matin", (), "café")


def test_two_views_may_have_the_same_name(case: Case) -> None:
	"""Enregistrées de deux postes au même moment : aucune ne se perd."""
	repository, _lose = case
	repository.save(QUIET)
	repository.save(QUIET)

	assert _saved(repository, "airplay") == [QUIET, QUIET]


def test_a_deleted_view_is_gone_even_deleted_twice(case: Case) -> None:
	repository, _lose = case
	repository.save(MORNING)
	repository.save(QUIET)
	quiet, _morning = repository.views("airplay")

	repository.delete(quiet)
	repository.delete(quiet)

	assert _saved(repository, "airplay") == [MORNING]


def test_a_lost_database_is_told(case: Case) -> None:
	repository, lose = case
	lose()

	with pytest.raises(Unreachable):
		repository.views("airplay")
	with pytest.raises(Unreachable):
		repository.save(MORNING)
	with pytest.raises(Unreachable):
		repository.delete(MORNING)

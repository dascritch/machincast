"""Suite de contrat du port des activations qui s'annulent (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

import pytest

from machincast.interface.enablings_postgres import PostgresEnablings
from machincast.interface.enablings_repository import Enabling, EnablingsRepository
from machincast.interface.sound_states_postgres import PostgresSoundStates
from machincast.interface.sound_states_repository import SoundStatesRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.enablings import InMemoryEnablings
from tests.doubles.sound_states import InMemorySoundStates

ACTIVE, DISABLED, EXPIRED, LATER, SCHEDULED = range(900_001, 900_006)
STATES = {ACTIVE: "active", DISABLED: "disabled", EXPIRED: "expired", LATER: "disabled", SCHEDULED: "scheduled"}
NOW = datetime(2026, 12, 29, 14).astimezone()
SOON, TOMORROW = NOW + timedelta(minutes=5), NOW + timedelta(days=1)
STARTS = {LATER: TOMORROW, SCHEDULED: TOMORROW}


@dataclass(frozen=True)
class Case:
	"""Les adaptateurs, aux sonores de STATES."""

	enablings: EnablingsRepository
	states: SoundStatesRepository
	stored: Callable[[], dict[int, tuple[str, datetime | None]]]
	"""L'état et la date de début de chaque sonore."""
	lose: Callable[[], None]


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		for identifier, state in STATES.items():
			owner.execute(
				"INSERT INTO sounds (id, type, location, state, broadcast_start) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, 'file', '/srv/' || %s || '.flac', %s, %s)",
				(identifier, identifier, state, STARTS.get(identifier)),
			)

		def stored() -> dict[int, tuple[str, datetime | None]]:
			lines = owner.execute("SELECT id, state::text, broadcast_start FROM sounds").fetchall()
			return {identifier: (state, start) for identifier, state, start in lines}

		yield Case(PostgresEnablings(writer), PostgresSoundStates(writer), stored, writer.close)


@pytest.fixture
def memory() -> Case:
	states = InMemorySoundStates()
	states.stored, states.starts = dict(STATES), dict(STARTS)

	def stored() -> dict[int, tuple[str, datetime | None]]:
		return {identifier: (state, states.starts.get(identifier)) for identifier, state in states.stored.items()}

	def lose() -> None:
		states.error = "connexion perdue"

	return Case(InMemoryEnablings(states), states, stored, lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_an_enabling_knows_the_sounds_it_changed(case: Case) -> None:
	case.states.enable([ACTIVE, DISABLED], NOW)
	case.states.wait([LATER], NOW)
	case.states.enable([EXPIRED], SOON)
	assert case.enablings.enabling(DISABLED) == Enabling(NOW, [DISABLED, LATER])
	assert case.enablings.enabling(LATER) == Enabling(NOW, [DISABLED, LATER])
	assert case.enablings.enabling(EXPIRED) == Enabling(SOON, [EXPIRED])
	# Déjà actif, ou jamais activé.
	assert (case.enablings.enabling(ACTIVE), case.enablings.enabling(SCHEDULED)) == (None, None)


def test_undone_sounds_get_back_what_they_were_once(case: Case) -> None:
	before = case.stored()
	case.states.enable(list(STATES), NOW)
	assert case.enablings.undo([DISABLED, SCHEDULED, ACTIVE]) == 2
	expected = {**before, EXPIRED: ("active", None), LATER: ("active", NOW)}
	assert case.stored() == expected
	assert case.enablings.enabling(DISABLED) is None
	assert case.enablings.undo([DISABLED]) == 0
	assert case.enablings.undo([EXPIRED, LATER]) == 2
	assert case.stored() == before


def test_a_sound_changed_since_keeps_its_new_state(case: Case) -> None:
	case.states.enable([DISABLED, EXPIRED], NOW)
	case.states.disable([EXPIRED])
	assert case.enablings.enabling(EXPIRED) is None
	assert case.enablings.enabling(DISABLED) == Enabling(NOW, [DISABLED])
	assert case.enablings.undo([EXPIRED]) == 0
	assert case.stored()[EXPIRED] == ("disabled", None)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (lambda: case.enablings.enabling(DISABLED), lambda: case.enablings.undo([DISABLED])):
		with pytest.raises(Unreachable):
			operation()

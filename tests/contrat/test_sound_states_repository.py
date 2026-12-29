"""Suite de contrat du port de l'état des sonores (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta

import pytest

from machincast.interface.sound_states_postgres import PostgresSoundStates
from machincast.interface.sound_states_repository import Enabled, SoundStatesRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.sound_states import InMemorySoundStates

ACTIVE, DISABLED, EXPIRED, CORRUPT, PREVIEW, STREAM, LATER, SCHEDULED = range(900_001, 900_009)
STATES = {
	ACTIVE: "active",
	DISABLED: "disabled",
	EXPIRED: "expired",
	CORRUPT: "corrupt",
	PREVIEW: "preview",
	STREAM: "disabled",
	LATER: "disabled",
	SCHEDULED: "scheduled",
}
NOW = datetime(2026, 12, 29, 14).astimezone()
TOMORROW, YESTERDAY = NOW + timedelta(days=1), NOW - timedelta(days=1)
STARTS = {DISABLED: YESTERDAY, LATER: TOMORROW, SCHEDULED: TOMORROW}


@dataclass(frozen=True)
class Case:
	"""L'adaptateur, aux sonores de STATES, tous des fichiers sauf STREAM."""

	states: SoundStatesRepository
	stored: Callable[[], dict[int, str]]
	starts: Callable[[], dict[int, datetime]]
	asked: Callable[[], set[int]]
	"""Les sonores à vérifier en entier."""
	lose: Callable[[], None]


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		for identifier, state in STATES.items():
			owner.execute(
				"INSERT INTO sounds (id, type, location, state, broadcast_start, audited_at, audit_threshold)"
				" OVERRIDING SYSTEM VALUE VALUES (%s, 'file', '/srv/' || %s || '.flac', %s, %s, now(), -60)",
				(identifier, identifier, state, STARTS.get(identifier)),
			)
		owner.execute(
			"UPDATE sounds SET type = 'stream', location = NULL, stream_url = 'https://flux.exemple' WHERE id = %s",
			(STREAM,),
		)

		def stored() -> dict[int, str]:
			return dict(owner.execute("SELECT id, state::text FROM sounds").fetchall())

		def starts() -> dict[int, datetime]:
			lines = owner.execute("SELECT id, broadcast_start FROM sounds WHERE broadcast_start IS NOT NULL")
			return dict(lines.fetchall())

		def asked() -> set[int]:
			"""Demandé, et l'audit d'avant oublié : même un fichier inchangé sera relu."""
			lines = owner.execute("SELECT id FROM sounds WHERE audit_requested AND audited_at IS NULL").fetchall()
			return {identifier for (identifier,) in lines}

		yield Case(PostgresSoundStates(writer), stored, starts, asked, writer.close)


@pytest.fixture
def memory() -> Case:
	repository = InMemorySoundStates()
	repository.stored, repository.starts, repository.streams = dict(STATES), dict(STARTS), {STREAM}

	def lose() -> None:
		repository.error = "connexion perdue"

	return Case(repository, lambda: repository.stored, lambda: repository.starts, lambda: repository.asked, lose)


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_only_disabled_or_expired_files_are_rechecked(case: Case) -> None:
	assert case.states.ask_recheck([EXPIRED, ACTIVE, DISABLED, CORRUPT, STREAM]) == [DISABLED, EXPIRED]
	assert case.asked() == {DISABLED, EXPIRED}
	assert case.states.ask_recheck([ACTIVE]) == []
	assert case.stored() == STATES


@pytest.mark.parametrize(
	("sounds", "later"),
	[
		([SCHEDULED, ACTIVE, LATER], [LATER, SCHEDULED]),
		([SCHEDULED, LATER], []),
		([LATER, CORRUPT, PREVIEW], []),
		([ACTIVE, DISABLED], []),
		([], []),
	],
	ids=["au milieu d'autres", "tous plus tard", "seul à pouvoir l'être", "aucun plus tard", "aucun"],
)
def test_the_later_ones_are_told_among_others(case: Case, sounds: list[int], later: list[int]) -> None:
	assert case.states.later_among(sounds, NOW) == later


def test_enabled_sounds_start_now_but_faulty_or_unchecked_ones(case: Case) -> None:
	# Un sonore déjà actif ne compte pas parmi ceux qui le deviennent.
	assert case.states.enable(list(STATES), NOW) == Enabled(5, [DISABLED, EXPIRED, LATER])
	assert case.asked() == {DISABLED, EXPIRED, LATER}
	assert case.stored() == {**dict.fromkeys(STATES, "active"), CORRUPT: "corrupt", PREVIEW: "preview"}
	assert case.starts() == {DISABLED: YESTERDAY, LATER: NOW, SCHEDULED: NOW}


def test_waiting_sounds_are_scheduled_until_their_start(case: Case) -> None:
	assert case.states.wait([LATER, DISABLED, CORRUPT, SCHEDULED], NOW) == [DISABLED, LATER]
	assert case.stored() == {**STATES, LATER: "scheduled", DISABLED: "active"}
	assert case.starts() == STARTS


def test_disabled_sounds_leave_the_unchecked_ones(case: Case) -> None:
	assert case.states.disable([ACTIVE, CORRUPT, PREVIEW, STREAM]) == 2
	assert case.stored() == {**STATES, ACTIVE: "disabled", CORRUPT: "disabled"}
	assert case.asked() == set()


def test_faulty_sounds_are_those_the_indexer_set_aside(case: Case) -> None:
	assert (case.states.faulty(list(STATES)), case.states.faulty([ACTIVE])) == (1, 0)


def test_a_lost_database_is_unreachable(case: Case) -> None:
	case.lose()
	for operation in (
		lambda: case.states.ask_recheck([DISABLED]),
		lambda: case.states.later_among([DISABLED], NOW),
		lambda: case.states.enable([DISABLED], NOW),
		lambda: case.states.wait([DISABLED], NOW),
		lambda: case.states.disable([DISABLED]),
		lambda: case.states.faulty([DISABLED]),
	):
		with pytest.raises(Unreachable):
			operation()

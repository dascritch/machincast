"""Suite de contrat du port de l'état des sonores (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure et l'adaptateur PostgreSQL, sous le rôle de l'interface.
"""

from collections.abc import Callable, Iterator

import pytest

from machincast.interface.sound_states_postgres import PostgresSoundStates
from machincast.interface.sound_states_repository import SoundStatesRepository
from machincast.plugins.repository import Unreachable
from tests.contrat.databases import as_interface, contract_database
from tests.doubles.sound_states import InMemorySoundStates

FILES = {900_001: "active", 900_002: "disabled", 900_003: "expired", 900_004: "corrupt", 900_005: "disabled"}
STREAM = 900_006
"""Un stream désactivé."""

type Case = tuple[SoundStatesRepository, Callable[[], set[int]], Callable[[], None]]
"""L'adaptateur, aux fichiers de FILES et au stream STREAM ; les sonores à vérifier en entier ; et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest) -> Iterator[Case]:
	connect = contract_database(request)
	with connect() as owner, as_interface(connect) as writer:
		owner.autocommit = True
		for identifier, state in FILES.items():
			owner.execute(
				"INSERT INTO sounds (id, type, location, state, audited_at, audit_threshold) OVERRIDING SYSTEM VALUE"
				" VALUES (%s, 'file', '/srv/' || %s || '.flac', %s, now(), -60)",
				(identifier, identifier, state),
			)
		owner.execute(
			"INSERT INTO sounds (id, type, stream_url, state) OVERRIDING SYSTEM VALUE"
			" VALUES (%s, 'stream', 'https://flux.exemple', 'disabled')",
			(STREAM,),
		)

		def asked() -> set[int]:
			"""Demandé, et l'audit d'avant oublié : même un fichier inchangé sera relu."""
			lines = owner.execute("SELECT id FROM sounds WHERE audit_requested AND audited_at IS NULL").fetchall()
			return {identifier for (identifier,) in lines}

		yield PostgresSoundStates(writer), asked, writer.close


@pytest.fixture
def memory() -> Case:
	repository = InMemorySoundStates()
	repository.files = dict(FILES)

	def lose() -> None:
		repository.error = "connexion perdue"

	return repository, lambda: repository.asked, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


def test_only_disabled_or_expired_files_are_rechecked(case: Case) -> None:
	states, asked, _lose = case
	assert states.ask_recheck([900_003, 900_001, 900_002, 900_004, STREAM]) == [900_002, 900_003]
	assert asked() == {900_002, 900_003}
	assert states.ask_recheck([900_001]) == []


def test_a_lost_database_is_unreachable(case: Case) -> None:
	states, _asked, lose = case
	lose()
	with pytest.raises(Unreachable):
		states.ask_recheck([900_002])

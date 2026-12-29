"""Suite de contrat du port des vérifications demandées depuis l'interface (https://github.com/dascritch/machincast/issues/1159).

Une seule suite, jouée sur les deux adaptateurs : la doublure, et PostgresSoundChecks, qui décode de vrais fichiers. Sans
GStreamer, comme dans le job « Contrat » de la CI, ou sans base du poste, la moitié PostgreSQL est ignorée : l'adaptateur
n'ouvre que le socket d'une base du poste, au rôle de l'indexeur.
"""

import shutil
import threading
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest

from machincast.clock import SystemClock
from machincast.interface.sound_checks_repository import CheckedSound, ImpossibleCheck, SoundChecks
from tests.contrat.databases import contract_database
from tests.doubles.sound_checks import InMemorySoundChecks

FILES = Path(__file__).parents[1] / "fichiers-sonores"
THRESHOLD = -40.0
OTHER_THRESHOLD = -50.0

type Case = tuple[SoundChecks, Callable[[int, str], None], Callable[[], None]]
"""L'adaptateur, de quoi ajouter un sonore en aperçu, d'un fichier de cette santé, et de quoi perdre la base."""


@pytest.fixture
def postgresql(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[Case]:
	pytest.importorskip("gi")
	from machincast.interface.sound_checks_postgres import PostgresSoundChecks

	connect = contract_database(request)
	with connect() as owner:
		owner.autocommit = True
		if not owner.info.host.startswith("/"):
			pytest.skip("sans base du poste, aucun socket où endosser le rôle de l'indexeur")
		checks = PostgresSoundChecks(Path(owner.info.host), owner.info.dbname, SystemClock())

		def add(identifier: int, health: str) -> None:
			path = tmp_path / f"{identifier}.flac"
			if health == "active":
				shutil.copy(FILES / "sain.flac", path)
			else:
				path.write_text("pas du son")
			owner.execute(
				"INSERT INTO sounds (id, type, location, state) OVERRIDING SYSTEM VALUE VALUES (%s, 'file', %s, 'preview')",
				(identifier, str(path)),
			)

		def lose() -> None:
			object.__setattr__(checks, "database", "base_absente")

		yield checks, add, lose


@pytest.fixture
def memory() -> Case:
	checks = InMemorySoundChecks()

	def add(identifier: int, health: str) -> None:
		checks.sounds[identifier] = CheckedSound(None, None, f"/srv/{identifier}.flac", "preview")
		checks.found[identifier] = health

	def lose() -> None:
		checks.error = "connexion perdue"

	return checks, add, lose


@pytest.fixture(params=["memory", "postgresql"])
def case(request: pytest.FixtureRequest) -> Case:
	found: Case = request.getfixturevalue(request.param)
	return found


@pytest.fixture
def stop() -> threading.Event:
	return threading.Event()


def _files_and_states(sounds: list[CheckedSound]) -> list[tuple[str, str]]:
	return [(Path(str(sound.location)).name, sound.state) for sound in sounds]


def test_checked_sounds_come_by_identifier_with_their_new_state(case: Case, stop: threading.Event) -> None:
	checks, add, _lose = case
	add(1, "active")
	add(2, "unsupported")
	add(3, "active")
	found = checks.check([2, 1], THRESHOLD, stop)
	assert _files_and_states(found) == [("1.flac", "active"), ("2.flac", "unsupported")]


def test_a_stopped_check_leaves_the_sounds_as_they_were(case: Case, stop: threading.Event) -> None:
	checks, add, _lose = case
	add(1, "active")
	stop.set()
	assert _files_and_states(checks.check([1], THRESHOLD, stop)) == [("1.flac", "preview")]


def test_a_stopped_audit_is_still_to_be_done(case: Case, stop: threading.Event) -> None:
	checks, add, _lose = case
	add(1, "active")
	stop.set()
	assert _files_and_states([checks.audit(1, THRESHOLD, stop).sound]) == [("1.flac", "preview")]
	stop.clear()
	assert not checks.audit(1, THRESHOLD, stop).already


def test_a_sound_is_audited_once_for_a_threshold(case: Case, stop: threading.Event) -> None:
	checks, add, _lose = case
	add(1, "active")
	first = checks.audit(1, THRESHOLD, stop)
	assert (_files_and_states([first.sound]), first.already) == ([("1.flac", "active")], False)
	assert checks.audit(1, THRESHOLD, stop).already
	assert not checks.audit(1, OTHER_THRESHOLD, stop).already


def test_an_audited_sound_is_read_again_on_demand(case: Case, stop: threading.Event) -> None:
	checks, add, _lose = case
	add(1, "active")
	checks.audit(1, THRESHOLD, stop)
	assert not checks.audit_again(1, THRESHOLD, stop).already


def test_a_sound_removed_meanwhile_has_no_audit(case: Case, stop: threading.Event) -> None:
	checks, _add, _lose = case
	with pytest.raises(ImpossibleCheck):
		checks.audit(1, THRESHOLD, stop)


@pytest.mark.parametrize("operation", ["audit", "audit_again"])
def test_no_audit_without_the_database(case: Case, stop: threading.Event, operation: str) -> None:
	checks, add, lose = case
	add(1, "active")
	lose()
	with pytest.raises(ImpossibleCheck):
		getattr(checks, operation)(1, THRESHOLD, stop)


def test_no_check_without_the_database(case: Case, stop: threading.Event) -> None:
	checks, add, lose = case
	add(1, "active")
	lose()
	with pytest.raises(ImpossibleCheck):
		checks.check([1], THRESHOLD, stop)

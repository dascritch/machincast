"""Les fixtures des scénarios de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test. Le plugin n'a pas de table : ses
imprévus sont des événements, que les scénarios purgent comme les autres tables. Sa migration, qui donne à
machincast_player le droit d'écrire la date de suppression des événements
(https://github.com/dascritch/machincast/issues/729), s'applique au premier scénario qui la demande, et s'annule à la
fin de la session : les scénarios du cœur ne voient jamais ce droit.
"""

import sys
from collections.abc import Iterator
from pathlib import Path

import psycopg
import pytest

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

from tests.database_fixtures import sample_database_parameters  # noqa: E402

from machincast.database import url_yoyo  # noqa: E402
from machincast.plugins import schema  # noqa: E402

pytest_plugins = ["tests.conftest"]

Connection = psycopg.Connection[tuple[object, ...]]

_applied = False


def _url() -> str:
	return url_yoyo(*sample_database_parameters())


@pytest.fixture
def player_rights(empty_database: Connection) -> Connection:
	"""La base de test vide, la migration du plugin appliquée."""
	global _applied
	if not _applied:
		schema.apply(_url(), PLUGIN)
		_applied = True
	return empty_database


@pytest.fixture(scope="session", autouse=True)
def breaking_feed_cancelled() -> Iterator[None]:
	"""La migration du plugin s'annule à la fin de la session."""
	yield
	if _applied:
		schema.cancel(_url(), PLUGIN)

"""Suite de contrat du port de la normalisation du niveau (https://github.com/dascritch/machincast/issues/914).

La même suite se joue sur la doublure en mémoire et sur PostgresLevels, contre un vrai PostgreSQL lancé par
Testcontainers, avec les migrations du cœur, au rôle de Machin interface. Un poste sans Docker ignore la moitié
PostgreSQL, avec un message.
"""

import json
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any, Protocol

import psycopg
import pytest

PLUGIN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

from level_doubles import InMemoryLevels  # noqa: E402
from machincast_loudness_normalization.levels_postgres import PostgresLevels  # noqa: E402
from machincast_loudness_normalization.levels_repository import LevelsRepository  # noqa: E402
from machincast_loudness_normalization.rule import Level, Measure, Own  # noqa: E402

from machincast.database import apply_migrations  # noqa: E402

POSTGRES_IMAGE = "postgres:18"
"""Version majeure de PostgreSQL d'Ubuntu 26.04, la cible de MachinCast."""
DATABASE = "contrat"
QUIET = Level(Measure(-30.0, -12.0))
ADJUSTED = Level(Measure(-20.0, -2.0), 4.5)


class Maker(Protocol):
	"""De quoi créer les sonores et les banques que lit le port."""

	def add_sound(self, level: Level) -> int: ...

	def add_stream(self) -> int: ...

	def add_bank(self, name: str, own: Own, sounds: list[int]) -> int: ...


@pytest.fixture(scope="module")
def server() -> Iterator[tuple[str, int]]:
	"""Un PostgreSQL jetable, aux migrations du cœur : le plugin n'a pas de table."""
	testcontainers = pytest.importorskip("testcontainers.postgres", reason="testcontainers non installé")
	try:
		container = testcontainers.PostgresContainer(POSTGRES_IMAGE, username="test", password="test", dbname=DATABASE)
		container.start()
	except Exception as error:
		pytest.skip(f"Docker indisponible, suite de contrat PostgreSQL ignorée : {error}")
	try:
		host, port = container.get_container_host_ip(), int(container.get_exposed_port(5432))
		url = f"postgresql+psycopg://test:test@{host}:{port}/{DATABASE}"
		apply_migrations(url)
		yield host, port
	finally:
		container.stop()


@pytest.fixture
def connection(server: tuple[str, int]) -> Iterator[psycopg.Connection]:
	"""Une connexion dont rien ne reste : chaque test repart d'une base vide."""
	host, port = server
	opened = psycopg.connect(host=host, port=port, user="test", password="test", dbname=DATABASE)
	yield opened
	opened.rollback()
	opened.close()


class Base:
	"""Les mêmes créations, en base."""

	def __init__(self, connection: psycopg.Connection) -> None:
		self.connection = connection

	def _inserted(self, query: str, *values: object) -> int:
		row = self.connection.execute(query + " RETURNING id", values).fetchone()
		assert row is not None
		return int(row[0])

	def add_file(self, properties: dict[str, Any]) -> int:
		return self._inserted(
			"INSERT INTO sounds (type, location, state, properties)"
			" VALUES ('file', gen_random_uuid()::text, 'active', %s::jsonb)",
			json.dumps(properties),
		)

	def add_sound(self, level: Level) -> int:
		properties: dict[str, Any] = {}
		if level.measured != Measure():
			properties["loudness"] = {"integrated": level.measured.integrated, "peak": level.measured.peak}
		if level.manual != 0:
			properties["loudness_normalization"] = {"gain": level.manual}
		return self.add_file(properties)

	def add_stream(self) -> int:
		return self._inserted(
			"INSERT INTO sounds (type, title, stream_url, state) VALUES ('stream', %s, 'https://flux.exemple/', 'active')",
			"Direct",
		)

	def add_bank(self, name: str, own: Own, sounds: list[int]) -> int:
		bank = self._inserted("INSERT INTO banks (internal_name, mode) VALUES (%s, 'random')", name)
		for position, sound in enumerate(sounds, start=1):
			self.connection.execute(
				"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)", (bank, sound, position)
			)
		PostgresLevels(self.connection).write_own(bank, own)
		return bank

	def properties(self, table: str, identifier: int) -> object:
		row = self.connection.execute(f"SELECT properties FROM {table} WHERE id = %s", (identifier,)).fetchone()
		assert row is not None
		return row[0]


@pytest.fixture
def base(connection: psycopg.Connection) -> Base:
	connection.execute("SET ROLE machincast_interface")
	return Base(connection)


Harness = tuple[LevelsRepository, Maker]


@pytest.fixture(params=["memoire", "postgresql"])
def harness(request: pytest.FixtureRequest) -> Harness:
	if request.param == "memoire":
		stored = InMemoryLevels()
		return stored, stored
	base: Base = request.getfixturevalue("base")
	return PostgresLevels(base.connection), base


def test_un_sonore_rend_sa_mesure_et_son_ajustement(harness: Harness) -> None:
	repository, maker = harness
	quiet, adjusted, new = maker.add_sound(QUIET), maker.add_sound(ADJUSTED), maker.add_sound(Level())

	assert (repository.level(quiet), repository.level(adjusted), repository.level(new)) == (QUIET, ADJUSTED, Level())
	assert repository.levels([adjusted, quiet, 999_999]) == {quiet: QUIET, adjusted: ADJUSTED}
	assert repository.level(999_999) == Level()


def test_l_ajustement_manuel_s_ecrit_au_dixieme_et_se_retire(harness: Harness) -> None:
	repository, maker = harness
	sound = maker.add_sound(QUIET)

	repository.write_manual(sound, 2.54)
	assert repository.level(sound) == Level(QUIET.measured, 2.5)

	repository.write_manual(sound, 0.0)
	assert repository.level(sound) == QUIET


def test_seul_un_stream_est_un_stream(harness: Harness) -> None:
	repository, maker = harness
	sound, stream = maker.add_sound(QUIET), maker.add_stream()

	assert (repository.is_stream(sound), repository.is_stream(stream)) == (False, True)


def test_les_sonores_mesures_ou_qui_ont_un_gain_range(harness: Harness) -> None:
	repository, maker = harness
	quiet, new, given = maker.add_sound(QUIET), maker.add_sound(Level()), maker.add_sound(Level())
	repository.write_applied({given: 3.0, new: 0.0})

	assert repository.measured() == [quiet, given]

	repository.write_applied({given: 0.0})
	assert repository.measured() == [quiet]


def test_une_banque_rend_ses_propres_reglages_et_les_perd(harness: Harness) -> None:
	repository, maker = harness
	bank = maker.add_bank("Pubs", Own(), [])
	assert repository.own(bank) == Own()

	for own in (Own(-16.0, None), Own(None, -6.0), Own(-16.0, -6.0), Own()):
		repository.write_own(bank, own)
		assert repository.own(bank) == own


def test_les_banques_d_un_sonore_sont_par_nom(harness: Harness) -> None:
	repository, maker = harness
	sound, other = maker.add_sound(QUIET), maker.add_sound(QUIET)
	maker.add_bank("pubs", Own(-16.0, None), [other, sound])
	maker.add_bank("Archives", Own(), [sound])
	maker.add_bank("Nuit", Own(), [other])

	assert repository.banks_of(sound) == [("Archives", Own()), ("pubs", Own(-16.0, None))]


# ─── Ce que seul PostgreSQL peut dire ───────────────────────


def test_les_autres_proprietes_du_sonore_restent(base: Base) -> None:
	sound = base.add_file({"autre": 1, "loudness": {"peak": -3.0}})
	repository = PostgresLevels(base.connection)

	repository.write_manual(sound, 2.0)
	repository.write_applied({sound: -0.54})
	assert base.properties("sounds", sound) == {
		"autre": 1,
		"loudness": {"peak": -3.0},
		"loudness_normalization": {"gain": 2.0},
		"applied_gain": -0.5,
	}

	repository.write_manual(sound, 0.0)
	repository.write_applied({sound: 0.0})
	assert base.properties("sounds", sound) == {"autre": 1, "loudness": {"peak": -3.0}}


def test_les_autres_proprietes_de_la_banque_restent(base: Base) -> None:
	bank = base.add_bank("Pubs", Own(), [])
	base.connection.execute("UPDATE banks SET properties = '{\"autre\": 1}' WHERE id = %s", (bank,))
	repository = PostgresLevels(base.connection)

	repository.write_own(bank, Own(-16.04, None))
	assert base.properties("banks", bank) == {"autre": 1, "loudness_normalization": {"target": -16.0}}

	repository.write_own(bank, Own())
	assert base.properties("banks", bank) == {"autre": 1}


def test_un_sonore_dont_le_gain_ne_change_pas_n_est_pas_reecrit(base: Base) -> None:
	"""https://github.com/dascritch/machincast/issues/959 : la ligne garde sa place dans la table (ctid)."""
	kept, changed, bare = base.add_sound(QUIET), base.add_sound(QUIET), base.add_sound(QUIET)
	repository = PostgresLevels(base.connection)
	repository.write_applied({kept: 7.0, changed: 7.0})

	def places() -> dict[int, str]:
		rows = base.connection.execute("SELECT id, ctid::text FROM sounds WHERE id = ANY(%s)", ([kept, changed, bare],))
		return {int(sound): str(place) for sound, place in rows.fetchall()}

	before = places()
	repository.write_applied({kept: 7.02, changed: 5.0, bare: 0.0})

	assert [sound for sound, place in places().items() if place != before[sound]] == [changed]


def test_une_banque_supprimee_ne_compte_plus(base: Base) -> None:
	sound = base.add_sound(QUIET)
	bank = base.add_bank("Pubs", Own(-16.0, None), [sound])
	base.connection.execute("UPDATE banks SET deleted_at = now() WHERE id = %s", (bank,))

	assert PostgresLevels(base.connection).banks_of(sound) == []


def test_un_stream_n_est_jamais_mesure(base: Base) -> None:
	stream = base.add_stream()
	base.connection.execute("UPDATE sounds SET properties = '{\"loudness\": {}}' WHERE id = %s", (stream,))

	assert PostgresLevels(base.connection).measured() == []


def test_un_incident_va_au_log_au_nom_du_sonore(base: Base) -> None:
	"""Au rôle de Machin indexer, le seul à en écrire."""
	sound = base.add_sound(QUIET)
	base.connection.execute("SET ROLE machincast_indexer")

	PostgresLevels(base.connection).record_incident("niveau ajusté", "Le message", sound)

	base.connection.execute("RESET ROLE")
	found = base.connection.execute("SELECT level::text, kind, message, sound_id FROM log").fetchall()
	assert found == [("incident", "niveau ajusté", "Le message", sound)]


def test_l_attente_d_un_verrou_est_bornee_jusqu_a_la_fin_de_la_transaction(base: Base) -> None:
	PostgresLevels(base.connection).wait_at_most(0.2)
	assert base.connection.execute("SHOW lock_timeout").fetchone() == ("200ms",)

	base.connection.rollback()
	assert base.connection.execute("SHOW lock_timeout").fetchone() == ("0",)


def test_machin_indexer_ajuste_un_sonore_et_l_antenne_lit_les_reglages_d_une_banque(base: Base) -> None:
	sound = base.add_sound(ADJUSTED)
	bank = base.add_bank("Pubs", Own(-16.0, None), [sound])
	repository = PostgresLevels(base.connection)

	base.connection.execute("SET ROLE machincast_indexer")
	repository.write_manual(sound, 4.0)
	repository.write_applied({sound: 1.0})
	assert (repository.level(sound).manual, repository.banks_of(sound)) == (4.0, [("Pubs", Own(-16.0, None))])

	base.connection.execute("SET ROLE machincast_player")
	assert repository.own(bank) == Own(-16.0, None)

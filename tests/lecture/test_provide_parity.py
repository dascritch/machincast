"""Parité entre le chemin par la connexion et le chemin par les dépôts de sonores (https://github.com/dascritch/machincast/issues/772).

Les deux chemins doivent rendre le même sonore pour les mêmes données. Tant qu'ils coexistent, une perte de
comportement du chemin qui sert en production reste invisible : ce test la rend visible.
"""

from datetime import UTC, datetime

import psycopg

from machincast.player.airplay_repository import InMemoryRepository as InMemoryAirplay
from machincast.player.history import IN_DATABASE
from machincast.player.rundown import _provide
from machincast.player.sound_postgres import PostgresRepository
from machincast.randomness import create_randomness

INSTANT = datetime(2026, 10, 14, 20, 0, 0, tzinfo=UTC)


def sound(database: psycopg.Connection, name: str) -> int:
	location = f"/sons/{name}.flac"
	line = database.execute(
		"INSERT INTO sounds (type, location, state) VALUES ('file', %s, 'active') RETURNING id", (location,)
	).fetchone()
	assert line is not None
	return int(str(line[0]))


def test_sonore_expire_donne_le_meme_resultat_par_connexion_et_par_depots(
	empty_database: psycopg.Connection,
) -> None:
	active = sound(empty_database, "actif")
	expired = sound(empty_database, "expire")
	empty_database.execute(
		"UPDATE sounds SET broadcast_start = '2025-01-01', broadcast_end = '2025-06-01' WHERE id = %s", (expired,)
	)
	repository = PostgresRepository(empty_database, IN_DATABASE)

	for identifier, expected in ((active, active), (expired, None)):
		by_connection = _provide(
			empty_database, identifier, None, INSTANT, create_randomness(0), frozenset(), IN_DATABASE
		)
		by_repository = _provide(
			None,
			identifier,
			None,
			INSTANT,
			create_randomness(0),
			frozenset(),
			IN_DATABASE,
			sound_repository=repository,
			airplay_repository=InMemoryAirplay(),
		)
		assert by_connection == expected
		assert by_repository == by_connection


def test_sonore_exclu_donne_le_meme_resultat_par_connexion_et_par_depots(empty_database: psycopg.Connection) -> None:
	"""Un sonore présent dans la liste d'exclusion ne sort par aucun des deux chemins."""
	identifier = sound(empty_database, "exclu")
	repository = PostgresRepository(empty_database, IN_DATABASE)

	by_connection = _provide(
		empty_database, identifier, None, INSTANT, create_randomness(0), frozenset({identifier}), IN_DATABASE
	)
	by_repository = _provide(
		None,
		identifier,
		None,
		INSTANT,
		create_randomness(0),
		frozenset({identifier}),
		IN_DATABASE,
		sound_repository=repository,
		airplay_repository=InMemoryAirplay(),
	)
	assert by_connection is None
	assert by_repository == by_connection

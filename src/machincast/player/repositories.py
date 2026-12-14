"""Fabrique des adaptateurs PostgreSQL de la diffusion et de l'ordonnanceur (https://github.com/dascritch/machincast/issues/772).

Regroupe les dépôts de persistance utilisés par le binaire lecture (ScheduleRepository,
SoundRepository, AirplayRepository).
"""

from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.player.airplay_postgres import PostgresRepository as AirplayPostgres
from machincast.player.airplay_repository import AirplayRepository
from machincast.player.schedule_postgres import PostgresRepository as SchedulePostgres
from machincast.player.schedule_repository import ScheduleRepository
from machincast.player.sound_postgres import PostgresRepository as SoundPostgres
from machincast.player.sound_repository import SoundRepository


@dataclass(frozen=True)
class Repositories:
	"""Les dépôts de persistance du binaire lecture."""

	schedule: ScheduleRepository
	sound: SoundRepository
	airplay: AirplayRepository


def postgres_repositories(connection: psycopg.Connection[TupleRow]) -> Repositories:
	"""Adaptateurs PostgreSQL par défaut pour la connexion donnée."""
	return Repositories(
		schedule=SchedulePostgres(connection),
		sound=SoundPostgres(connection),
		airplay=AirplayPostgres(connection),
	)

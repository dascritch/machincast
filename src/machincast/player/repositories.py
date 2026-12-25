"""Fabrique des adaptateurs PostgreSQL de la diffusion et de l'ordonnanceur (https://github.com/dascritch/machincast/issues/772).

Regroupe les dépôts de persistance utilisés par le binaire lecture (ScheduleRepository,
SoundRepository, AirplayRepository).
"""

from collections.abc import Sequence
from dataclasses import dataclass

import psycopg
from psycopg.rows import TupleRow

from machincast.player.airplay_postgres import PostgresRepository as AirplayPostgres
from machincast.player.airplay_repository import AirplayRepository
from machincast.player.history import IN_DATABASE, History
from machincast.player.schedule_postgres import PostgresRepository as SchedulePostgres
from machincast.player.schedule_repository import ScheduleRepository
from machincast.player.sound_postgres import PostgresRepository as SoundPostgres
from machincast.player.sound_repository import SoundRepository
from machincast.shared.grid import Substitution


@dataclass(frozen=True)
class Repositories:
	"""Les dépôts de persistance du binaire lecture."""

	schedule: ScheduleRepository
	sound: SoundRepository
	airplay: AirplayRepository


def postgres_repositories(
	connection: psycopg.Connection[TupleRow], substitutions: Sequence[Substitution], history: History = IN_DATABASE
) -> Repositories:
	"""Adaptateurs PostgreSQL par défaut pour la connexion donnée ; substitutions, celles des plugins dans la grille ; history reçoit les incidents des fichiers,
	sam simulation en mémoire plutôt que la base."""
	return Repositories(
		schedule=SchedulePostgres(connection, substitutions),
		sound=SoundPostgres(connection),
		airplay=AirplayPostgres(connection, history),
	)

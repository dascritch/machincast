"""La prochaine diffusion de chaque événement, pour la colonne « Prochaine diffusion » de l'onglet Événements, et sa
reprogrammation (https://github.com/dascritch/machincast/issues/670).

La prochaine diffusion est le premier moment où l'événement est à l'antenne, d'après le planning du calendrier
(machincast.shared.grid.plan) : une session sautée ne compte pas, ni une session qu'un événement plus prioritaire
recouvre entièrement ; un événement qu'un plugin fait jouer par un autre, comme les émissions en alternance
(plugin alternation), passe aux occurrences que celui-ci lui donne. Rien au-delà de HORIZON, ni pour un secours,
hors de la grille.

Reprogrammer la prochaine diffusion la décale, comme « Décaler cette session… » du calendrier
(https://github.com/dascritch/machincast/issues/631) : la session est sautée, et une copie ponctuelle de son
événement joue au moment choisi, de même durée.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.sessions import Session
from machincast.shared.grid import plan, read_grid, wall_hour

Connection = psycopg.Connection[TupleRow]
HORIZON = timedelta(weeks=8)
"""Jusqu'où chercher la prochaine diffusion : une alternance mensuelle y passe deux fois."""


@dataclass(frozen=True)
class Broadcast:
	"""La prochaine diffusion d'un événement."""

	start: datetime
	"""Le moment où il prend l'antenne, en heure murale ; passé, s'il y est déjà."""
	session: Session
	"""La session qui le fait jouer, celle que la reprogrammation décale ; sans début pour un fil musical permanent."""

	def on_air(self, now: datetime) -> bool:
		return self.start <= wall_hour(now)


def next_broadcasts(connection: Connection, now: datetime) -> dict[int, Broadcast]:
	"""La prochaine diffusion de chaque événement qui en a une avant HORIZON, par identifiant. À appeler dans une
	transaction."""
	moment = wall_hour(now)
	found: dict[int, Broadcast] = {}
	for planned in plan(read_grid(connection), moment, moment + HORIZON):
		occurrence = planned.occurrence
		first = None
		for start, end in planned.plays:
			if (first is None) and (end > moment):
				first = start
		known = found.get(occurrence.event.id)
		if (first is not None) and ((known is None) or (first < known.start)):
			found[occurrence.event.id] = Broadcast(
				first, Session(occurrence.event, (occurrence.start) or (first), occurrence.end)
			)
	return found


def movable(broadcast: Broadcast) -> bool:
	"""Une session datée se décale ; un fil musical permanent n'a pas de session."""
	return broadcast.session.event.start is not None

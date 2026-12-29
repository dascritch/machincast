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

from machincast.i18n import _
from machincast.interface.sessions import Session
from machincast.shared.grid import plan, wall_hour
from machincast.shared.grid_repository import GridRepository

WEEK = timedelta(weeks=1)
HORIZON = 8
"""Les semaines où chercher la prochaine diffusion : une alternance mensuelle y passe deux fois."""


@dataclass(frozen=True)
class Broadcast:
	"""La prochaine diffusion d'un événement."""

	start: datetime
	"""Le moment où il prend l'antenne, en heure murale ; passé, s'il y est déjà."""
	session: Session
	"""La session qui le fait jouer, celle que la reprogrammation décale ; sans début pour un fil musical permanent."""

	def on_air(self, now: datetime) -> bool:
		return self.start <= wall_hour(now)


def next_broadcasts(repository: GridRepository, now: datetime) -> dict[int, Broadcast]:
	"""La prochaine diffusion de chaque événement qui en a une avant HORIZON, par identifiant. À appeler dans une
	transaction. Le planning se fait semaine par semaine : son temps croît comme le carré des occurrences
	(https://github.com/dascritch/machincast/issues/1009)."""
	moment = wall_hour(now)
	events = repository.coming_grid(now)
	found: dict[int, Broadcast] = {}
	for week in range(HORIZON):
		since = moment + (week * WEEK)
		for planned in plan(events, since, since + WEEK):
			occurrence = planned.occurrence
			known = found.get(occurrence.event.id)
			first = next((start for start, _end in planned.plays), None)
			if (first is not None) and ((known is None) or (first < known.start)):
				session = Session(occurrence.event, (occurrence.start) or (first), occurrence.end)
				found[occurrence.event.id] = Broadcast(first, session)
	return found


def refusal(broadcast: Broadcast | None, now: datetime) -> str:
	"""Pourquoi cette prochaine diffusion ne se décale pas ; vide, elle se décale."""
	if broadcast is None:
		return _("No broadcast within eight weeks")
	if broadcast.session.event.start is None:
		return _("A permanent background programming has no session to move")
	if broadcast.on_air(now):
		return _("Already on air")
	return ""

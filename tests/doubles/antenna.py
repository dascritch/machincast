"""Doublure en mémoire du port de l'antenne passée (machincast.webserver.antenna_repository), pour sa suite de contrat
et les scénarios de l'intranet sans PostgreSQL (https://github.com/dascritch/machincast/issues/1177).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.webserver.antenna_repository import INCIDENTS, PLAYS, Incident, PastPlay


class InMemoryAntenna:
	def __init__(self) -> None:
		self.incident_list: list[Incident] = []
		self.play_list: list[PastPlay] = []

	def incidents(self, count: int = INCIDENTS) -> list[Incident]:
		found = sorted(self.incident_list, key=lambda entry: (entry.logged_at, entry.id), reverse=True)
		return found[:count]

	def previous_plays(self, count: int = PLAYS) -> list[PastPlay]:
		found = sorted(self.play_list, key=lambda play: play.start, reverse=True)
		return found[:count]

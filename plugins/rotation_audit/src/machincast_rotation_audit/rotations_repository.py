"""Port de l'audit des rotations (https://github.com/dascritch/machincast/issues/918).

L'avertissement de la fiche d'une banque et la fenêtre du plugin reçoivent un RotationsRepository, jamais une connexion.
PostgresRotations (machincast_rotation_audit.rotations_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie
aussi la doublure en mémoire, InMemoryRotations.
"""

from typing import Protocol

from machincast_rotation_audit.estimate import Event, PlayList, Target


class RotationsRepository(Protocol):
	"""Les événements et leurs listes, qu'il ne fait que lire, l'événement choisi et les rotations visées."""

	def events(self) -> list[Event]:
		"""Les événements non supprimés qui ont une liste, les fils musicaux d'abord, puis par nom."""
		...

	def chosen(self) -> int | None:
		"""L'événement choisi à la dernière sauvegarde, même s'il n'a plus de liste ; None sans choix."""
		...

	def play_list(self, event: int) -> PlayList:
		"""La liste de l'événement, avec les sonores jouables en ce moment : actifs, non supprimés, dans leur période de
		diffusion quand elle est renseignée ; leur maximum de lectures n'est pas compté."""
		...

	def targets(self) -> dict[int, Target]:
		"""La rotation visée de chaque banque surveillée."""
		...

	def save(self, event: int | None, targets: dict[int, Target | None]) -> None:
		"""Choisit l'événement, None gardant le précédent, et règle ces rotations visées : None, la banque n'est plus
		surveillée. Celles des autres banques restent."""
		...

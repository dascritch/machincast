"""Port de l'ordonnanceur vers ses données (https://github.com/dascritch/machincast/issues/773).

L'ordonnanceur ne lit ses données que par un ScheduleRepository, limité aux besoins de chaque opération, et reçoit
des valeurs métier, jamais une ligne de base. Deux adaptateurs le réalisent, et la même suite de contrat
(tests/contrat) les vérifie :

- PostgresRepository (machincast.player.schedule_postgres), la base de production, et le défaut de l'ordonnanceur ;
- InMemoryRepository, ici, en mémoire : il ne touche à aucune base, et les tests métier tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager
from typing import Protocol


class ScheduleRepository(Protocol):
	"""Ce dont l'ordonnanceur a besoin pour ses décisions. Un port s'étend opération par opération."""

	def transaction(self) -> AbstractContextManager[None]:
		"""Lectures cohérentes entre elles : un contexte, que l'adaptateur ouvre et ferme."""
		...

	def has_no_repeat(self, bank: int) -> str | None:
		"""Nom de la banque si elle est marquée « ne pas répéter » ; None si elle ne l'est pas, ou n'existe pas."""
		...


class InMemoryRepository:
	"""Adaptateur en mémoire : les banques marquées « ne pas répéter », par identifiant et nom.

	Il simule la transaction sans effet, puisqu'il n'a pas de concurrence à arbitrer.
	"""

	def __init__(self, marked: dict[int, str] | None = None) -> None:
		self.marked: dict[int, str] = {}
		if marked is not None:
			self.marked.update(marked)

	@contextmanager
	def transaction(self) -> Generator[None]:
		yield

	def has_no_repeat(self, bank: int) -> str | None:
		return self.marked.get(bank)

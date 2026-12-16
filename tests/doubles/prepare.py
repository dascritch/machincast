"""Doublure en mémoire du port de Machin prepare (machincast.prepare.prepare_repository), pour les tests de contrat et
d'intégration (https://github.com/dascritch/machincast/issues/372).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from pathlib import Path

from machincast.prepare.prepare_repository import ActiveFile, Plan, RepositoryError


class InMemoryRepository:
	"""Adaptateur en mémoire : il note ce qu'on lui fait écrire, sans base de données."""

	def __init__(self) -> None:
		self.plans: list[Plan] = []
		self.files: list[ActiveFile] = []
		self.restored: list[Path] = []
		self.unreadable: set[Path] = set()
		"""Les sauvegardes que la restauration refuse."""

	def create(self, plan: Plan) -> None:
		self.plans.append(plan)

	def is_fresh(self) -> bool:
		return (not self.plans) and (not self.files) and (not self.restored)

	def active_files(self) -> list[ActiveFile]:
		return list(self.files)

	def start_over(self) -> None:
		self.plans.clear()
		self.files.clear()
		self.restored.clear()

	def restore(self, dump: Path) -> None:
		self.start_over()
		if dump in self.unreadable:
			raise RepositoryError(f"{dump} is not a MachinCast backup")
		self.restored.append(dump)

"""Doublure en mémoire du port de la suppression (machincast.interface.deletion_repository), pour sa suite de contrat et
les scénarios d'une fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from dataclasses import replace
from datetime import datetime

from machincast.interface.deletion_repository import StoredDeletion
from machincast.plugins.repository import Unreachable


class InMemoryDeletion:
	def __init__(self, *, deferred: bool = True) -> None:
		self.deferred = deferred
		"""Un élément supprimé reste en base, marqué : tous, sauf un feed."""
		self.elements: dict[int, StoredDeletion] = {}
		self.instants: dict[int, datetime] = {}
		"""La suppression de chaque élément marqué."""
		self.taken: dict[int, str] = {}
		"""Ce qu'un autre élément a repris à chacun : son nom, ou son emplacement."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def deleted_at(self, identifier: int) -> datetime | None:
		self._reach()
		return self.instants.get(identifier)

	def stored(self, identifier: int) -> StoredDeletion | None:
		self._reach()
		return self.elements.get(identifier)

	def delete(self, identifier: int, instant: datetime) -> None:
		self._reach()
		if not self.deferred:
			del self.elements[identifier]
			return
		self.elements[identifier] = replace(self.elements[identifier], containers=[])
		self.instants[identifier] = instant

	def taken_by(self, identifier: int) -> str | None:
		self._reach()
		return self.taken.get(identifier)

	def restore(self, identifier: int) -> None:
		self._reach()
		self.instants.pop(identifier, None)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

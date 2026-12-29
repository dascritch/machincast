"""Doublure en mémoire du port de la connexion à la base (machincast.interface.database_link_repository), pour sa suite de
contrat et les scénarios de la fenêtre (https://github.com/dascritch/machincast/issues/1229).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import threading

from machincast.plugins.repository import Unreachable


class InMemoryDatabaseLink:
	def __init__(self) -> None:
		self.error = ""
		"""Ce que répond une base arrêtée ; vide, elle accepte une connexion."""
		self.cut = False
		"""La connexion en place est perdue."""
		self.fresh = False
		"""Une neuve attend de côté."""
		self.attempts = 0
		self.answer = threading.Event()
		"""Pas encore posé, la base ne répond ni oui ni non : open attend."""
		self.answer.set()

	def lost(self) -> bool:
		return self.cut

	def open(self) -> None:
		self.attempts += 1
		self.answer.wait()
		if self.error != "":
			raise Unreachable(self.error)
		self.fresh = True

	def replace(self) -> None:
		if self.fresh:
			self.cut, self.fresh = False, False

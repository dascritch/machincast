"""Doublure en mémoire du port de l'application d'authentification (machincast.interface.authenticators_repository), pour sa
suite de contrat et les scénarios de l'onglet « API » (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.plugins.repository import Unreachable
from machincast.shared.parameters import MissingSecretKey


class InMemoryAuthenticators:
	def __init__(self, *, key: bool = True) -> None:
		self.key = key
		"""Une clé permet de chiffrer celle d'une application."""
		self.secrets: dict[int, str] = {}
		self.browsers: dict[int, int] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def ready(self) -> bool:
		return self.key

	def set_up(self, account: int, secret: str) -> None:
		self._reach()
		if not self.key:
			raise MissingSecretKey
		self.secrets[account] = secret

	def remove(self, account: int) -> None:
		self._reach()
		self.secrets.pop(account, None)

	def forget_browsers(self, account: int) -> int:
		self._reach()
		return self.browsers.pop(account, 0)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

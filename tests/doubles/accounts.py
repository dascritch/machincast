"""Doublure en mémoire du port des comptes de l'intranet (machincast.interface.accounts_repository), pour sa suite de
contrat et les scénarios de l'onglet « API » (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import itertools
from datetime import UTC, datetime

from machincast.interface.accounts_repository import User
from machincast.plugins.repository import Unreachable

MOMENT = datetime(2026, 12, 29, 8, tzinfo=UTC)
"""L'heure de cette base."""


class InMemoryAccounts:
	def __init__(self) -> None:
		self.users: dict[int, User] = {}
		self.passwords: dict[int, str] = {}
		self.opened: dict[int, int] = {}
		"""Les sessions de chaque compte qui ne sont pas invalides."""
		self.identifiers = itertools.count(1)
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def accounts(self) -> list[User]:
		self._reach()
		return sorted(self.users.values(), key=lambda user: (user.name, user.identifier))

	def name_taken(self, name: str) -> bool:
		return any(user.name == name for user in self.accounts())

	def create(self, name: str, password_hash: str, role: str) -> int:
		self._reach()
		identifier = next(self.identifiers)
		self.users[identifier] = User(identifier, name, role, None, MOMENT)
		self.passwords[identifier] = password_hash
		return identifier

	def set_role(self, account: int, role: str) -> None:
		self._reach()
		self.users[account] = self.users[account]._replace(role=role)

	def set_password(self, account: int, password_hash: str) -> int:
		self._reach()
		self.passwords[account] = password_hash
		return self._put_out(account)

	def disable(self, account: int) -> int:
		self._reach()
		self.users[account] = self.users[account]._replace(disabled_at=MOMENT)
		return self._put_out(account)

	def enable(self, account: int) -> None:
		self._reach()
		self.users[account] = self.users[account]._replace(disabled_at=None)

	def delete(self, account: int) -> None:
		self._reach()
		del self.users[account]

	def _put_out(self, account: int) -> int:
		"""Ses sessions se terminent, ses navigateurs s'oublient."""
		self.users[account] = self.users[account]._replace(browsers=0)
		return self.opened.pop(account, 0)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

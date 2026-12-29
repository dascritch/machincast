"""Doublure en mémoire du port des sessions d'un compte (machincast.interface.account_sessions_repository), pour sa suite de
contrat et les scénarios de l'onglet « API » (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from datetime import timedelta

from machincast.interface.account_sessions_repository import Opened
from machincast.plugins.repository import Unreachable
from tests.doubles.accounts import MOMENT


class InMemoryAccountSessions:
	def __init__(self) -> None:
		self.of: dict[int, list[Opened]] = {}
		"""Les sessions de chaque compte, de la plus ancienne à la plus récente."""
		self.hashes: list[str] = []
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def sessions(self, account: int) -> list[Opened]:
		self._reach()
		return list(reversed(self.of.get(account, [])))

	def create(self, account: int, token_hash: str, hours: int) -> None:
		self._reach()
		self.hashes.append(token_hash)
		limit = MOMENT + timedelta(hours=hours)
		opened = Opened(len(self.hashes), "valid", "interface", MOMENT, limit, "", "")
		self.of.setdefault(account, []).append(opened)

	def invalidate(self, session: int) -> None:
		self._reach()
		for account, sessions in self.of.items():
			self.of[account] = [_ended(opened, session) for opened in sessions]

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)


def _ended(opened: Opened, session: int) -> Opened:
	if opened.identifier != session:
		return opened
	return opened._replace(state="invalid")

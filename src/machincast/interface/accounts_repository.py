"""Le port des comptes de l'intranet et de l'API (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.api_tab). L'adaptateur est machincast.interface.accounts_postgres, la doublure des tests
tests.doubles.accounts.

Le mot de passe n'arrive ici que par son empreinte (machincast.shared.passwords)."""

from datetime import datetime
from typing import NamedTuple, Protocol

ROLES = ("consult", "actions")
"""Les rôles d'un compte, dans l'ordre du type api_role."""


class User(NamedTuple):
	"""Un compte, tel que le montre l'onglet."""

	identifier: int
	name: str
	role: str
	disabled_at: datetime | None
	created_at: datetime
	authenticator: bool = False
	"""Son application d'authentification est réglée (https://github.com/dascritch/machincast/issues/601)."""
	browsers: int = 0
	"""Ses navigateurs connus (https://github.com/dascritch/machincast/issues/601)."""


class AccountsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def accounts(self) -> list[User]:
		"""Les comptes, par nom."""
		...

	def name_taken(self, name: str) -> bool:
		"""Un compte porte déjà ce nom."""
		...

	def create(self, name: str, password_hash: str, role: str) -> int:
		"""Un nouveau compte, actif ; son identifiant."""
		...

	def set_role(self, account: int, role: str) -> None: ...

	def set_password(self, account: int, password_hash: str) -> int:
		"""Le nouveau mot de passe, qui met fin aux sessions du compte et oublie ses navigateurs connus : un mot de passe
		qui a fuité cesse aussitôt de servir (https://github.com/dascritch/machincast/issues/548). Le nombre de sessions
		terminées."""
		...

	def disable(self, account: int) -> int:
		"""Le compte ne se connecte plus : ses sessions se terminent, et ses navigateurs connus sont oubliés. Le nombre de
		sessions terminées."""
		...

	def enable(self, account: int) -> None:
		"""Le compte peut de nouveau se connecter ; aucune de ses sessions ne revit
		(https://github.com/dascritch/machincast/issues/548)."""
		...

	def delete(self, account: int) -> None:
		"""Le compte et ses sessions n'existent plus."""
		...

"""Le port des sessions d'un compte de l'intranet (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.api_tab). L'adaptateur est machincast.interface.account_sessions_postgres, la doublure des tests
tests.doubles.account_sessions."""

from datetime import datetime
from typing import NamedTuple, Protocol


class Opened(NamedTuple):
	"""Une session d'un compte, telle que la montre l'onglet."""

	identifier: int
	state: str
	origin: str
	created_at: datetime
	limit: datetime | None
	address: str
	user_agent: str


class AccountSessionsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def sessions(self, account: int) -> list[Opened]:
		"""Les sessions du compte, la plus récente en tête, celles dont le délai est passé devenues invalides ; la limite
		est celle de la validation, ou de la session."""
		...

	def create(self, account: int, token_hash: str, hours: int) -> None:
		"""Une session générée au pupitre, pour l'API : valide aussitôt, pour exactement hours heures
		(https://github.com/dascritch/machincast/issues/720)."""
		...

	def invalidate(self, session: int) -> None:
		"""La session ne sert plus."""
		...

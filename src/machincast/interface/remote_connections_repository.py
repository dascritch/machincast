"""Le port des connexions à distance à valider au pupitre (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.remote_connections). L'adaptateur est machincast.interface.remote_connections_postgres, la doublure
des tests tests.doubles.remote_connections."""

from datetime import datetime
from typing import NamedTuple, Protocol


class Pending(NamedTuple):
	"""Une connexion à distance, à valider au pupitre."""

	identifier: int
	user: str
	user_agent: str
	address: str
	code: str | None
	"""Le code à donner ; aucun quand l'acceptation au pupitre suffit (https://github.com/dascritch/machincast/issues/600)."""
	validate_before: datetime
	attempts: int = 0
	"""Les codes faux déjà saisis (https://github.com/dascritch/machincast/issues/547)."""
	accepted: bool = False
	"""Acceptée au pupitre : son code peut être donné (https://github.com/dascritch/machincast/issues/547)."""


class RemoteConnectionsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def pending(self) -> list[Pending]:
		"""Les connexions à valider de comptes actifs, dans leur délai, la plus ancienne en tête."""
		...

	def accept(self, identifier: int) -> None:
		"""Le pupitre laisse entrer cette connexion : elle peut recevoir son code."""
		...

	def refuse(self, identifier: int) -> None:
		"""La session de cette connexion devient invalide, acceptée ou non."""
		...

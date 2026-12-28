"""Le port de l'écran des incidents (https://github.com/dascritch/machincast/issues/1159, machincast.interface.incidents).
L'adaptateur est machincast.interface.incidents_postgres, la doublure des tests tests.doubles.incidents."""

from datetime import datetime
from typing import NamedTuple, Protocol

from machincast.interface.kinds_repository import KindsRepository


class CitedSound(NamedTuple):
	"""Le sonore que cite une entrée, et de quoi le nommer."""

	identifier: int
	artist: str | None
	title: str | None
	location: str | None
	address: str | None


class Cited(NamedTuple):
	"""La banque ou l'événement que cite une entrée."""

	identifier: int
	name: str


class LogEntry(NamedTuple):
	"""Une entrée du log. Ce qu'elle cite est None quand elle ne cite rien, ou un élément effacé depuis."""

	identifier: int
	logged_at: datetime
	level: str
	kind: str
	message: str
	sound: CitedSound | None = None
	bank: Cited | None = None
	event: Cited | None = None


class IncidentsRepository(KindsRepository, Protocol):
	"""Ces deux lectures rendent limit entrées au plus, de la plus récente à la plus ancienne. Elles lèvent Unreachable
	(machincast.plugins.repository) quand la base ne répond pas."""

	def latest_entries(self, limit: int) -> list[LogEntry]:
		"""Les dernières entrées du log, informations comprises."""
		...

	def latest_incidents(self, limit: int) -> list[LogEntry]:
		"""Les dernières alertes et les derniers incidents."""
		...

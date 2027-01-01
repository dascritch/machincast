"""Le port de l'écran des incidents (https://github.com/dascritch/machincast/issues/1159, machincast.interface.incidents).
L'adaptateur est machincast.interface.incidents_postgres, la doublure des tests tests.doubles.incidents."""

from collections.abc import Sequence
from datetime import datetime
from typing import NamedTuple, Protocol

from machincast.interface.filters import Filter
from machincast.interface.kinds_repository import KindsRepository


class CitedSound(NamedTuple):
	"""Le sonore que cite une entrée, et de quoi le nommer."""

	identifier: int | None = None
	artist: str | None = None
	title: str | None = None
	location: str | None = None
	address: str | None = None


class Cited(NamedTuple):
	"""La banque ou l'événement que cite une entrée."""

	identifier: int | None = None
	name: str | None = None


class LogEntry(NamedTuple):
	"""Une entrée du log. Ce qu'elle cite n'a pas d'identifiant quand elle ne cite rien, ou un élément effacé depuis."""

	identifier: int
	logged_at: datetime
	level: str
	kind: str
	message: str
	sound: CitedSound = CitedSound()
	bank: Cited = Cited()
	event: Cited = Cited()


class IncidentsRepository(KindsRepository, Protocol):
	"""Ces deux lectures rendent limit entrées au plus, de la plus récente à la plus ancienne, parmi celles qui répondent à
	tous les filtres (https://github.com/dascritch/machincast/issues/827). Elles lèvent Unreachable
	(machincast.plugins.repository) quand la base ne répond pas."""

	def latest_entries(self, limit: int, filters: Sequence[Filter] = ()) -> list[LogEntry]:
		"""Les dernières entrées du log, informations comprises."""
		...

	def latest_incidents(self, limit: int, filters: Sequence[Filter] = ()) -> list[LogEntry]:
		"""Les dernières alertes et les derniers incidents."""
		...

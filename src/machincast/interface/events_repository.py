"""Le port de la fiche d'un événement (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.event_card). L'adaptateur est machincast.interface.events_postgres, la doublure des tests
tests.doubles.events. Sa liste d'éléments et ses sessions ont les leurs, machincast.interface.items_repository,
machincast.interface.elements_repository et machincast.interface.event_sessions_repository ; la grille où il prend place,
machincast.shared.grid_repository."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from machincast.interface.insertions_repository import Named


@dataclass(frozen=True)
class StoredEvent:
	name: str
	public_name: str | None
	priority: str
	"""Une valeur d'event_priority : « show », « fallback »…"""
	start: datetime | None
	end: datetime | None
	days: list[str]
	"""Les jours où il revient, de machincast.shared.grid.DAYS ; aucun pour une seule occurrence."""
	hides: bool | None
	"""L'artiste et le titre masqués, ou affichés ; None, selon la séquence, la banque ou le sonore."""
	end_of_list: str
	"""Que faire à la fin de sa liste : « replay », « fallback »…"""
	end_fallback: int | None
	"""Le secours de fin de liste, pour « fallback »."""
	stream_fallback: int | None
	"""Le secours d'un stream de sa liste qui tombe ; None, celui de chaque stream."""


@dataclass(frozen=True)
class DesignatedBy:
	"""Ce qui a un événement pour secours, par nom."""

	events: list[str]
	streams: list[str]
	"""Par titre ; l'adresse nomme celui qui n'en a pas."""


class EventsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def event(self, identifier: int) -> StoredEvent | None: ...

	def fallbacks(self, except_event: int | None) -> list[Named]:
		"""Les événements de secours, non supprimés, sauf celui-ci, par nom."""
		...

	def name_taken(self, name: str, identifier: int | None) -> bool:
		"""Un autre événement, non supprimé, porte ce nom interne."""
		...

	def insert(self, event: StoredEvent) -> int:
		"""L'identifiant du nouvel événement."""
		...

	def update(self, identifier: int, event: StoredEvent) -> None:
		"""Sans toucher aux propriétés d'un plugin."""
		...

	def calls_stream(self, sounds: list[int], banks: list[int], sequences: list[int]) -> bool:
		"""Un stream, non supprimé, parmi ces sonores, dans ces banques, ou dans ces séquences et leurs banques."""
		...

	def designated_by(self, identifier: int) -> DesignatedBy:
		"""Les événements, non supprimés, et les streams dont celui-ci est le secours."""
		...

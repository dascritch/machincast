"""Doublure en mémoire du port des métadonnées (machincast_metadata.metadata_repository), pour tester le catalogue,
l'encadré et la fenêtre du plugin sans PostgreSQL (https://github.com/dascritch/machincast/issues/915)."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from machincast_metadata.fields import Field
from machincast_metadata.metadata_repository import MetadataRepository

from machincast.plugins.repository import Unreachable


class InMemoryMetadata:
	"""Les champs, le répertoire et les valeurs des événements, d'abord vides, comme à l'installation."""

	def __init__(self) -> None:
		self._fields: list[Field] = []
		self._directory: Path | None = None
		self._values: dict[int, dict[str, str]] = {}
		self._shows: list[int] = []

	def add_show(self, event: int) -> None:
		"""Une émission ou un spécial : les seuls événements que lit event_values."""
		self._shows.append(event)

	def fields(self) -> list[Field]:
		return list(self._fields)

	def directory(self) -> Path | None:
		return self._directory

	def save(self, fields: list[Field], directory: Path | None) -> None:
		self._fields = list(fields)
		self._directory = directory
		names = {field.name for field in fields}
		for event, values in self._values.items():
			self._values[event] = {name: text for name, text in values.items() if name in names}

	def event_values(self) -> dict[int, dict[str, str]]:
		return {event: self.values(event) for event in self._shows}

	def values(self, event: int) -> dict[str, str]:
		return dict(self._values.get(event, {}))

	def write_values(self, event: int, values: dict[str, str]) -> None:
		self._values[event] = dict(values)

	@contextmanager
	def opened(self) -> Iterator[MetadataRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		yield self


@contextmanager
def unreachable() -> Iterator[MetadataRepository]:
	"""Une base qui ne répond pas."""
	raise Unreachable("connexion refusée")
	yield

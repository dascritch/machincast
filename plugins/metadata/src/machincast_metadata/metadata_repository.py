"""Port des métadonnées des émissions et de la radio (https://github.com/dascritch/machincast/issues/915).

Le catalogue, l'encadré de la fiche et la fenêtre du plugin reçoivent un MetadataRepository, jamais une connexion.
PostgresMetadata (machincast_metadata.metadata_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la
doublure en mémoire, InMemoryMetadata.
"""

from pathlib import Path
from typing import Protocol

from machincast_metadata.fields import Field


class MetadataRepository(Protocol):
	"""Les champs, le répertoire des documents, et les valeurs des événements, par nom de champ."""

	def fields(self) -> list[Field]:
		"""Les champs, dans leur ordre."""
		...

	def directory(self) -> Path | None:
		"""Le répertoire des documents, ou None tant qu'il n'est pas choisi."""
		...

	def save(self, fields: list[Field], directory: Path | None) -> None:
		"""Les champs tels qu'ils sont réglés, et le répertoire ; un champ qui manque part, et quitte les événements qui
		avaient une valeur pour lui."""
		...

	def event_values(self) -> dict[int, dict[str, str]]:
		"""Les valeurs de chaque émission ou spécial non supprimé, même sans valeur."""
		...

	def values(self, event: int) -> dict[str, str]:
		"""Les valeurs de l'événement."""
		...

	def write_values(self, event: int, values: dict[str, str]) -> None:
		"""Remplace les valeurs de l'événement."""
		...

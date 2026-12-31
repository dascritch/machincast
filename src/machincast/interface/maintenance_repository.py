"""Les ports des fenêtres du menu « Maintenance » (https://github.com/dascritch/machincast/issues/1159) : ce que « Statut des
indexations », « Espace disque », « Sauvegarder sur un support externe » et « Éléments supprimés » lisent dans la base, un
port par fenêtre. Rien n'y est écrit.

Chaque lecture lève Unreachable (machincast.plugins.repository) quand la base ne répond pas. Un même
adaptateur les tient tous, machincast.interface.maintenance_postgres, et une même doublure,
tests.doubles.maintenance.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import NamedTuple, Protocol


@dataclass(frozen=True)
class Status:
	"""Où en sont les indexations. Un répertoire compte une fois, même s'il alimente plusieurs banques ; les sonores sont
	les fichiers non supprimés."""

	started_at: datetime | None
	"""Le dernier démarrage noté de Machin_indexer ; None s'il n'y en a aucun dans le log."""
	directories: int
	scanned: int
	"""Les répertoires parcourus depuis started_at, ou, sans lui, au moins une fois."""
	sounds: int
	summary: int
	"""Les sonores qui n'ont eu qu'une indexation sommaire."""
	complete: int

	@property
	def to_scan(self) -> int:
		return self.directories - self.scanned

	@property
	def not_indexed(self) -> int:
		return self.sounds - self.summary - self.complete


class IndexedDirectory(NamedTuple):
	"""Un répertoire indexé par une banque."""

	directory: Path
	bank: str


class DeletedElement(NamedTuple):
	"""Un élément supprimé, que la base garde jusqu'à sa péremption."""

	category: str
	"""« event », « sequence », « bank » ou « sound »."""
	identifier: int
	name: str
	deleted_at: datetime


class IndexingStatusRepository(Protocol):
	def status(self) -> Status:
		"""Où en sont les indexations."""
		...


class DirectoriesRepository(Protocol):
	def directories(self) -> list[IndexedDirectory]:
		"""Les répertoires des banques non supprimées, par répertoire, puis par banque."""
		...


class ExternalBackupRepository(DirectoriesRepository, Protocol):
	"""Ce que « Sauvegarder sur un support externe » dit avant de lancer la sauvegarde (https://github.com/dascritch/machincast/issues/828)."""

	def database_size(self) -> int:
		"""Les octets qu'occupe la base."""
		...


class DeletedElementsRepository(Protocol):
	def deleted_elements(self) -> list[DeletedElement]:
		"""Les éléments supprimés, du plus récent au plus ancien."""
		...

"""Doublure en mémoire des ports des fenêtres du menu « Maintenance » (machincast.interface.maintenance_repository), pour sa
suite de contrat et les scénarios de ces fenêtres (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from machincast.interface.maintenance_repository import DeletedElement, IndexedDirectory, Status
from machincast.plugins.repository import Unreachable


@dataclass(frozen=True)
class Sound:
	"""Un fichier, et ce que l'indexation en sait, ou un stream, qu'elle ne compte pas."""

	checked: bool = False
	audited: bool = False
	deleted: bool = False
	stream: bool = False


class InMemoryMaintenance:
	def __init__(self) -> None:
		self.started_at: datetime | None = None
		self.banks: dict[str, list[str]] = {}
		"""Les répertoires de chaque banque."""
		self.scans: dict[str, datetime] = {}
		"""Quand chaque répertoire a été parcouru."""
		self.sounds: list[Sound] = []
		self.size = 8_000_000
		"""Les octets de la base : ceux d'une base presque vide."""
		self.deleted: list[DeletedElement] = []
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def status(self) -> Status:
		self._reach()
		directories = set[str]().union(*self.banks.values())
		scanned = [directory for directory in directories if self._scanned(directory)]
		kept = [sound for sound in self.sounds if not ((sound.deleted) or (sound.stream))]
		complete = sum(sound.audited for sound in kept)
		checked = sum(sound.checked for sound in kept)
		return Status(self.started_at, len(directories), len(scanned), len(kept), checked - complete, complete)

	def _scanned(self, directory: str) -> bool:
		if directory not in self.scans:
			return False
		return (self.started_at is None) or (self.scans[directory] >= self.started_at)

	def directories(self) -> list[IndexedDirectory]:
		self._reach()
		found = []
		for bank, listed in self.banks.items():
			found.extend(IndexedDirectory(Path(directory), bank) for directory in listed)
		return sorted(found, key=lambda one: (one.directory, one.bank.lower()))

	def database_size(self) -> int:
		self._reach()
		return self.size

	def deleted_elements(self) -> list[DeletedElement]:
		self._reach()
		by_kind = sorted(self.deleted, key=lambda one: (one.category, one.identifier))
		return sorted(by_kind, key=lambda one: one.deleted_at, reverse=True)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

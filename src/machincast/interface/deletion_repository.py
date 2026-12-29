"""Le port de la suppression d'un élément depuis sa fiche (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.deletion), construit pour un genre d'élément. L'adaptateur est
machincast.interface.deletion_postgres, la doublure des tests tests.doubles.deletion."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class SoundNames:
	"""De quoi nommer un sonore (machincast.interface.display.sound_name)."""

	artist: str | None
	title: str | None
	location: str | None
	"""Le chemin de son fichier."""
	address: str | None
	"""L'adresse de son stream."""


@dataclass(frozen=True)
class Container:
	"""Une liste où figure l'élément."""

	category: str
	name: str
	emptied: bool
	"""Elle n'aura plus rien sans lui."""


@dataclass(frozen=True)
class BankDirectory:
	bank: str
	directory: str


@dataclass(frozen=True)
class StoredDeletion:
	"""Ce que la base dit d'un élément à supprimer."""

	name: str
	"""Vide pour un sonore, qui se nomme par sound."""
	sound: SoundNames | None = None
	containers: list[Container] = field(default_factory=list)
	"""Les banques, puis les séquences, puis les événements, par nom."""
	directories: list[BankDirectory] = field(default_factory=list)
	"""Pour une banque, les siens ; pour un sonore, ceux de toutes les banques."""
	streams: list[str] = field(default_factory=list)
	"""Pour un événement, ceux qu'il secourt ; pour un feed, ceux qui le suivent."""


class DeletionRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def deleted_at(self, identifier: int) -> datetime | None:
		"""L'instant de la demande de suppression ; None pour un élément qui n'est pas supprimé, ou qui ne l'est jamais
		qu'en quittant la base, un feed."""
		...

	def stored(self, identifier: int) -> StoredDeletion | None:
		"""None pour un élément qui n'est plus en base."""
		...

	def delete(self, identifier: int, instant: datetime) -> None:
		"""Retire l'élément des listes qui le contiennent, et le marque « supprimé » à cet instant ; un événement ne secourt
		plus aucun stream. Un feed quitte la base."""
		...

	def taken_by(self, identifier: int) -> str | None:
		"""Le nom, ou l'emplacement d'un sonore, s'il est repris par un autre élément, non supprimé."""
		...

	def restore(self, identifier: int) -> None:
		"""L'élément n'est plus supprimé, sans revenir dans les listes d'où il avait été retiré."""
		...

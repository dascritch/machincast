"""Le port des sonores d'une banque (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.bank_card). L'adaptateur est machincast.interface.bank_sounds_postgres, la doublure des tests
tests.doubles.bank_sounds.

La fiche écrit la liste par tranches, dont elle montre l'avancement : keep, puis place, tranche après tranche."""

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Protocol


@dataclass(frozen=True)
class BankSound:
	"""Ce que montre la ligne d'un sonore."""

	identifier: int | None
	"""None pour un fichier déposé, pas encore en base."""
	artist: str | None
	title: str | None
	duration: timedelta | None
	file: str | None
	"""None pour un stream."""
	address: str
	"""Le fichier, ou l'adresse du stream."""
	state: str


@dataclass(frozen=True)
class BankPage:
	"""Des sonores qui se suivent."""

	sounds: list[BankSound]
	after: int | None = None
	"""La position du dernier, s'il en reste après ; None : tout est lu
	(https://github.com/dascritch/machincast/issues/383)."""
	tail: dict[str, int] = field(default_factory=dict)
	"""Les états de ceux qui restent, et leur nombre."""


class BankSoundsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def page(self, bank: int, after: int, limit: int | None) -> BankPage:
		"""Les sonores de la banque qui suivent cette position, 0 pour le premier ; au plus limit, ou tous."""
		...

	def by_identifier(self, sounds: list[int]) -> list[BankSound]:
		"""Ceux de ces sonores qui sont en base, dans un ordre quelconque."""
		...

	def by_file(self, files: list[str]) -> list[BankSound]:
		"""Les sonores de ces fichiers qui sont en base, dans un ordre quelconque."""
		...

	def locked(self, bank: int) -> list[int]:
		"""Les sonores de la banque, dans son ordre, que rien d'autre ne change jusqu'à la fin de la transaction."""
		...

	def existing(self, sounds: list[int]) -> set[int]:
		"""Ceux de ces sonores qui sont en base."""
		...

	def keep(self, bank: int, sounds: list[int]) -> None:
		"""La banque ne garde que ceux-ci, sans en ajouter."""
		...

	def place(self, bank: int, sounds: list[int], after: int) -> None:
		"""Ces sonores prennent, dans leur ordre, les positions qui suivent celle-ci : ajoutés à la banque s'ils n'y sont
		pas, déplacés sinon. L'unicité des positions n'est vérifiée qu'en fin de transaction."""
		...

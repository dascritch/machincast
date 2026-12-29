"""Le port de la fiche d'une banque (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.bank_card). L'adaptateur est machincast.interface.banks_postgres, la doublure des tests
tests.doubles.banks. Ses sonores ont le leur, machincast.interface.bank_sounds_repository."""

from dataclasses import dataclass, field
from datetime import timedelta
from typing import Protocol


@dataclass(frozen=True)
class StoredBank:
	name: str
	public_name: str | None
	mode: str
	"""L'ordre où elle donne ses sonores : « sequential », « random »…"""
	hides: bool | None
	"""L'artiste et le titre masqués, ou affichés ; None, selon le sonore."""
	no_repeat: bool
	crossfade_start_rule: str = "sound"
	crossfade_start: timedelta = timedelta(0)
	crossfade_end_rule: str = "sound"
	crossfade_end: timedelta = timedelta(0)
	"""Une durée que la règle « sound » n'applique pas est gardée pour plus tard."""
	min_duration: timedelta | None = None
	max_duration: timedelta | None = None
	silence_detection: bool = False
	"""Elle joue ses sonores sans leurs silences détectés."""
	fade_in_rule: str | None = None
	fade_out_rule: str | None = None
	"""Ses règles près d'une crête (https://github.com/dascritch/machincast/issues/823) ; None : sans règle."""
	directories: list[str] = field(default_factory=list)
	"""Les répertoires qu'elle indexe, dans un ordre quelconque."""


class BanksRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def bank(self, identifier: int) -> StoredBank | None: ...

	def name_taken(self, name: str, identifier: int | None) -> bool:
		"""Une autre banque, non supprimée, porte ce nom interne."""
		...

	def insert(self, bank: StoredBank) -> int:
		"""L'identifiant de la nouvelle banque, sans sonore."""
		...

	def update(self, identifier: int, bank: StoredBank) -> None:
		"""Sans toucher à ses sonores, ni aux propriétés d'un plugin."""
		...

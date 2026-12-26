"""Port de la normalisation du niveau (https://github.com/dascritch/machincast/issues/914).

Les fiches d'un sonore et d'une banque, la fenêtre du plugin et la vérification de Machin indexer reçoivent un
LevelsRepository, jamais une connexion. PostgresLevels (machincast_loudness_normalization.levels_postgres) le réalise ; la
suite de contrat (tests/contrat) vérifie aussi la doublure en mémoire, InMemoryLevels.
"""

from typing import Protocol

from machincast_loudness_normalization.rule import Level, Own


class LevelsRepository(Protocol):
	"""La mesure, l'ajustement manuel et le gain rangé des sonores, et les réglages propres aux banques. Les gains
	s'écrivent au dixième de décibel ; un gain de 0 ne laisse rien."""

	def level(self, sound: int) -> Level:
		"""La mesure et l'ajustement manuel du sonore, vides s'il n'en a pas."""
		...

	def levels(self, sounds: list[int]) -> dict[int, Level]:
		"""Les mêmes, pour ces sonores."""
		...

	def is_stream(self, sound: int) -> bool: ...

	def measured(self) -> list[int]:
		"""Les fichiers qui ont une mesure, ou un gain rangé."""
		...

	def write_manual(self, sound: int, gain: float) -> None: ...

	def write_applied(self, gains: dict[int, float]) -> None:
		"""Range le gain appliqué à ces sonores, que le cœur suit pour le seuil des pics de dynamique
		(https://github.com/dascritch/machincast/issues/823), sans réécrire un sonore dont il ne change pas
		(https://github.com/dascritch/machincast/issues/959)."""
		...

	def wait_at_most(self, seconds: float) -> None:
		"""Jusqu'à la fin de la transaction, une écriture n'attend pas plus longtemps un sonore qu'une autre tient."""
		...

	def record_incident(self, kind: str, message: str, sound: int) -> None:
		"""Une ligne « incident » du log, au nom du sonore."""
		...

	def own(self, bank: int) -> Own:
		"""La cible et le plafond propres à la banque."""
		...

	def write_own(self, bank: int, own: Own) -> None: ...

	def banks_of(self, sound: int) -> list[tuple[str, Own]]:
		"""Les banques non supprimées qui contiennent le sonore, par nom sans tenir compte de la casse."""
		...

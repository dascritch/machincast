"""Port des étiquettes d'un sonore (https://github.com/dascritch/machincast/issues/1096).

L'encart de la fiche d'un sonore reçoit un SoundTagsRepository, jamais une connexion. PostgresSoundTags
(machincast_tags.sound_tags_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en
mémoire, InMemorySoundTags.
"""

from collections.abc import Sequence
from typing import Protocol

from machincast_tags.tag import Tag


class SoundTagsRepository(Protocol):
	"""Les étiquettes se rendent par type puis par nom, sans tenir compte des majuscules."""

	def kinds(self) -> list[str]:
		"""Les noms des types, même sans étiquette, par ordre alphabétique."""
		...

	def tags(self) -> list[Tag]: ...

	def tags_of(self, sound: int) -> list[Tag]: ...

	def write(self, sound: int, tags: Sequence[Tag]) -> None:
		"""Celles du sonore, et elles seules ; crée l'étiquette ou le type qui manque. Un nom qui existe déjà garde
		l'écriture qu'il a."""
		...

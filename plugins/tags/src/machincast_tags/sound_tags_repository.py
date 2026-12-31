"""Ports des étiquettes des sonores : d'un seul (https://github.com/dascritch/machincast/issues/1096), et de plusieurs à la
fois (https://github.com/dascritch/machincast/issues/1097).

L'encart de la fiche d'un sonore reçoit un SoundTagsRepository, jamais une connexion ; les entrées du clic droit
(machincast_tags.selection) ouvrent un SelectionTagsRepository le temps d'une action. PostgresSoundTags
(machincast_tags.sound_tags_postgres) les réalise tous deux ; la suite de contrat (tests/contrat) vérifie aussi la
doublure en mémoire, InMemorySoundTags.
"""

from collections.abc import Sequence
from typing import Protocol

from machincast_tags.tag import Kind, Tag


class KnownTags(Protocol):
	"""Ce que propose une saisie. Les étiquettes se rendent par type puis par nom, sans tenir compte des majuscules."""

	def kinds(self) -> list[Kind]:
		"""Les types, même sans étiquette, par nom."""
		...

	def tags(self) -> list[Tag]:
		"""Toutes, avec leur identifiant."""
		...


class SoundTagsRepository(KnownTags, Protocol):
	"""Les étiquettes d'un type réservé à un plugin se lisent, et ne changent pas : ni posées, ni retirées. Un type qui
	n'en accepte qu'une par sonore garde la dernière donnée (https://github.com/dascritch/machincast/issues/1098)."""

	def tags_of(self, sound: int) -> list[Tag]: ...

	def write(self, sound: int, tags: Sequence[Tag]) -> None:
		"""Celles du sonore, et elles seules ; crée l'étiquette ou le type qui manque. Un nom qui existe déjà garde
		l'écriture qu'il a."""
		...


class SelectionTagsRepository(KnownTags, Protocol):
	"""Chaque opération coûte autant de requêtes pour un sonore que pour des milliers, et laisse de côté les étiquettes
	d'un type réservé à un plugin (https://github.com/dascritch/machincast/issues/1098)."""

	def carried(self, sounds: Sequence[int]) -> list[tuple[Tag, int]]:
		"""Les étiquettes de ces sonores, et combien la portent."""
		...

	def add(self, sounds: Sequence[int], tag: Tag) -> int:
		"""Pose l'étiquette, créée avec son type s'il le faut ; rend le nombre de sonores qui ne l'avaient pas. Elle
		remplace celle d'un type qui n'en accepte qu'une."""
		...

	def remove(self, sounds: Sequence[int], tag: Tag) -> int:
		"""Rend le nombre de sonores qui l'avaient. L'étiquette reste au vocabulaire."""
		...

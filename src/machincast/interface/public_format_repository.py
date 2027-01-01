"""Le port du format général du titrage public (https://github.com/dascritch/machincast/issues/170) : celui de tous
les sonores, que règle la fenêtre du plugin « public_title » et que lit l'aperçu des fiches
(machincast.interface.public_title). L'adaptateur est machincast.interface.public_format_postgres, la doublure des tests
tests.doubles.public_format."""

from typing import Protocol


class PublicFormatRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def sounds_format(self) -> str:
		"""Le format général ; vide s'il n'y en a pas."""
		...

	def keep_sounds_format(self, text: str) -> None:
		"""Il remplace le précédent ; vide, il ne sert plus."""
		...

"""Doublure en mémoire du port de la fenêtre de pré-écoute (machincast.interface.preview_repository), pour sa suite de
contrat et les scénarios de la fenêtre (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.interface.preview_repository import StoredSource
from machincast.plugins.repository import Unreachable


class InMemoryPreview:
	def __init__(self) -> None:
		self.sounds: dict[int, StoredSource] = {}
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def stored(self, sound: int) -> StoredSource | None:
		if self.error != "":
			raise Unreachable(self.error)
		return self.sounds.get(sound)

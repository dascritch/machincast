"""Doublure en mémoire du port de l'état des sonores (machincast.interface.sound_states_repository), pour sa suite de
contrat et les scénarios des fiches (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.plugins.repository import Unreachable


class InMemorySoundStates:
	def __init__(self) -> None:
		self.files: dict[int, str] = {}
		"""L'état de chaque fichier ; un stream n'y est pas, il ne se vérifie jamais."""
		self.asked: set[int] = set()
		"""Les fichiers dont la vérification complète est demandée."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def ask_recheck(self, sounds: list[int]) -> list[int]:
		self._reach()
		found = sorted(sound for sound in sounds if self.files.get(sound) in ("disabled", "expired"))
		self.asked |= set(found)
		return found

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

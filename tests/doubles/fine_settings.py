"""Doublure en mémoire du port des réglages fins de lecture (machincast.interface.fine_settings_repository), pour sa suite
de contrat et les scénarios du tableau (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from machincast.interface.fine_settings_repository import Edge, StoredSettings
from machincast.plugins.repository import Unreachable


class InMemoryFineSettings:
	def __init__(self) -> None:
		self.sounds: dict[int, StoredSettings] = {}
		"""Les fichiers de durée connue."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def stored(self, sound: int) -> StoredSettings | None:
		self._reach()
		return self.sounds.get(sound)

	def save(self, sound: int, columns: Mapping[str, Any], points: Mapping[str, object]) -> None:
		self._reach()
		known = self.sounds[sound]
		edited = [name for name in columns if name != "silence_detection"]
		properties = {**known.properties, **points}
		self.sounds[sound] = replace(
			known,
			**columns,
			properties={key: value for key, value in properties.items() if value is not None},
			edited_fields=list(dict.fromkeys([*known.edited_fields, *edited])),
		)

	def measure_silences_again(self, sound: int) -> None:
		self._reach()
		known = self.sounds[sound]
		kept = [name for name in known.edited_fields if name not in ("detected_start", "detected_end")]
		self.sounds[sound] = replace(known, edited_fields=kept)

	def without_crossfade(self, edge: Edge) -> int:
		self._reach()
		return [getattr(sound, f"crossfade_{edge}") for sound in self.sounds.values()].count(None)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

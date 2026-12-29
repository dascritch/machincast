"""Le port du tableau « Paramètres fins de lecture » (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.fine_settings). L'adaptateur est machincast.interface.fine_settings_postgres, la doublure des tests
tests.doubles.fine_settings."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Protocol


@dataclass(frozen=True)
class StoredSettings:
	"""Ce que la base règle d'un fichier de durée connue."""

	duration: timedelta
	detected_start: timedelta | None
	detected_end: timedelta | None
	silence_detection: bool
	"""Il joue sans ses silences détectés."""
	crossfade_start: timedelta | None
	crossfade_end: timedelta | None
	"""None : non réglé à la main."""
	audited: bool
	properties: Mapping[str, Any]
	"""Dont les points et les positions de ses fondus."""
	edited_fields: Sequence[str]
	"""Les champs saisis à la main, que l'indexeur ne change plus."""
	banked: bool
	"""Une banque qui retire les silences détectés le fournit (https://github.com/dascritch/machincast/issues/823) : la
	pré-écoute ne sait pas de laquelle il sort, il est donc joué sans ses silences dès que l'une d'elles le demande."""


class FineSettingsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def stored(self, sound: int) -> StoredSettings | None:
		"""Les réglages de ce sonore ; None pour autre chose qu'un fichier de durée connue."""
		...

	def save(self, sound: int, columns: Mapping[str, object], points: Mapping[str, object]) -> None:
		"""Écrit ces colonnes, et ces points et positions de ses fondus, dont une valeur None retire la clé. L'indexeur ne
		changera plus ces colonnes, sauf silence_detection, qu'il n'écrit jamais."""
		...

	def measure_silences_again(self, sound: int) -> None:
		"""Son début et sa fin joués ne sont plus saisis à la main : l'audit complet les mesurera de nouveau
		(https://github.com/dascritch/machincast/issues/388)."""
		...

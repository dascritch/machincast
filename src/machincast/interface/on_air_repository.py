"""Le port de l'onglet Antenne (https://github.com/dascritch/machincast/issues/1159, machincast.interface.default_screen).
L'adaptateur est machincast.interface.on_air_postgres, la doublure des tests tests.doubles.on_air."""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Protocol

from machincast.interface.plays_repository import DisplayedPlay


@dataclass(frozen=True)
class StoredPlan:
	"""Ce que la base règle d'un fichier de durée connue, et de la banque qui le fournit
	(https://github.com/dascritch/machincast/issues/230)."""

	duration: timedelta
	detected_start: timedelta | None
	detected_end: timedelta | None
	silence_detection: bool
	"""Il joue sans ses silences détectés, par son réglage ou par celui de la banque."""
	crossfade_start: timedelta | None
	crossfade_end: timedelta | None
	audited: bool
	properties: Mapping[str, Any]
	edited_fields: Sequence[str]
	"""Les champs saisis à la main."""
	bank_start_rule: str | None = None
	bank_start: timedelta | None = None
	bank_end_rule: str | None = None
	bank_end: timedelta | None = None
	"""Les règles de crossfade de la banque, et leurs durées ; None sans banque."""
	bank_properties: Mapping[str, Any] | None = None


class OnAirRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def latest_plays(self, count: int) -> list[DisplayedPlay]:
		"""Les derniers passages, count au plus, du plus récent au plus ancien ; aucun d'avant le dernier lancement de
		Machin player (https://github.com/dascritch/machincast/issues/674)."""
		...

	def stored_plan(self, sound: int, bank: int | None) -> StoredPlan | None:
		"""Les réglages d'un sonore, fourni par cette banque ou sans banque ; None pour un stream, un fichier sans durée, ou
		un sonore qui n'est plus en base."""
		...

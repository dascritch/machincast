"""Ce que Machin player demande aux plugins, et leur donne (https://github.com/dascritch/machincast/issues/1155).

Le contrat des trois points auxquels la diffusion attend une réponse : un type figé par question, jusqu'aux feuilles, sans
connexion à la base ni fonction du cœur. Le cœur lit ce qu'il faut avant d'appeler, et ne donne que des valeurs. Un plugin
qui a besoin d'autre chose de la base déclare son dépôt, ouvert sur sa propre connexion (Plugin.repository).

Les propriétés d'un élément sont sa colonne properties : un plugin y lit ce qu'il a rangé sous la clé de son nom.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from machincast.plugins.frozen import frozen


@dataclass(frozen=True)
class WatchedBank:
	"""Une banque qu'un plugin suit (Plugin.watch_banks)."""

	identifier: int
	last_play: datetime | None
	"""Le début du dernier passage qu'elle a fourni, passages prévus compris ; None si elle n'a pas joué."""


@dataclass(frozen=True)
class Candidate:
	"""« player.before_choice » : le sonore que la liste de l'événement donne, avant qu'il soit choisi."""

	instant: datetime
	event: int
	priority: str
	sound: int
	bank: int | None
	sequence: int | None
	duration: timedelta | None
	"""None pour un stream."""
	event_properties: Mapping[str, Any]
	banks: Mapping[str, WatchedBank]
	"""Les banques suivies, par leur nom interne ; une banque absente, ou supprimée, n'y est pas."""
	forecast: bool
	"""Vrai pour un sonore à venir, faux à l'antenne."""

	def __post_init__(self) -> None:
		object.__setattr__(self, "event_properties", frozen(self.event_properties))
		object.__setattr__(self, "banks", frozen(self.banks))


@dataclass(frozen=True)
class SoundToPlay:
	"""« player.sound_gain » et « player.sound_effects » : le sonore choisi, avant qu'il joue."""

	sound: int
	bank: int | None
	event: int
	stream: bool
	properties: Mapping[str, Any]
	"""Celles du sonore, sa mesure « loudness » comprise."""
	bank_properties: Mapping[str, Any]
	"""Celles de la banque qui l'a fourni ; vides sans banque."""

	def __post_init__(self) -> None:
		object.__setattr__(self, "properties", frozen(self.properties))
		object.__setattr__(self, "bank_properties", frozen(self.bank_properties))

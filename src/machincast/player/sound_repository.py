"""Port d'accès aux sonores et à leurs paramètres de lecture (https://github.com/dascritch/machincast/issues/772).

L'ordonnanceur et la diffusion lisent les sonores, vérifient leur jouabilité et leurs paramètres
de lecture (durées, fondus, métadonnées, état sain) uniquement via ce port.

Un adaptateur le réalise en production, PostgresRepository (machincast.player.sound_postgres), et la suite de contrat
(tests/contrat) le vérifie aussi sur le faux en mémoire, InMemoryRepository, dans tests/doubles/sound.py : il ne
touche à aucune base, et les tests tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from __future__ import annotations

from contextlib import AbstractContextManager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Protocol

from machincast.player.airplay_repository import AirplayRepository
from machincast.randomness import Randomness

if TYPE_CHECKING:
	from pathlib import Path

	from machincast.configuration import Crossfades
	from machincast.player.broadcast_types import Parameters
	from machincast.player.history import History
	from machincast.player.rundown import Choice


@dataclass(frozen=True)
class SoundFileRecord:
	"""Informations sur le fichier d'un sonore enregistré en base."""

	location: str | None
	modified_at: datetime | None = None
	size: int | None = None


@dataclass(frozen=True)
class SoundHealth:
	"""État de santé d'un sonore pour la réservation."""

	sound_type: str
	state: str
	location: str | None
	last: bool | None


@dataclass(frozen=True)
class SoundCandidate:
	"""Un sonore candidat dans une banque."""

	sound: int
	location: str
	broadcast_start: datetime | None = None
	broadcast_end: datetime | None = None
	max_plays: int | None = None


@dataclass(frozen=True)
class PlayParameters:
	"""Ce qu'il faut pour jouer un choix : ses paramètres de lecture et le chemin de sa voie.

	path est None quand le fichier du sonore n'est pas jouable (introuvable ou illisible).
	"""

	parameters: Parameters
	path: Path | str | None


class SoundRepository(Protocol):
	"""Ce que l'ordonnanceur et la diffusion attendent pour la sélection et lecture des sonores."""

	def transaction(self) -> AbstractContextManager[None]:
		"""Contexte transactionnel garantissant la cohérence des lectures."""
		...

	def choose_sound(
		self,
		bank: int,
		instant: datetime,
		randomness: Randomness,
		excluded_list: frozenset[int],
		airplay: AirplayRepository,
		history: History,
	) -> int | None:
		"""Sonore fourni par la banque à l'instant donné selon son mode. history est l'historique du moment : une
		prévision lui passe ses passages prévus (PlannedHistory), que l'adaptateur ne connaît pas à sa création."""
		...

	def playable_sound(
		self,
		sound: int,
		instant: datetime,
		airplay: AirplayRepository,
		history: History,
	) -> bool:
		"""Vérifie si le sonore est jouable à l'instant donné, avec l'historique du moment."""
		...

	def file_on_record(self, sound: int) -> SoundFileRecord | None:
		"""Informations sur le fichier du sonore."""
		...

	def health(self, sound: int) -> SoundHealth | None:
		"""Indicateur sain du sonore."""
		...

	def needs_audit(self, sound: int) -> bool:
		"""Vrai si le fichier du sonore n'a pas eu d'audit complet depuis sa dernière modification."""
		...

	def sound_properties(self, sound: int) -> dict[str, Any]:
		"""Propriétés du sonore pour le calcul de gain et d'effets."""
		...

	def listed_files(self, events: list[int]) -> dict[int, list[tuple[int, str | None]]]:
		"""Les fichiers (sonore, emplacement) placés dans la liste de chaque événement donné."""
		...

	def play_parameters(
		self,
		choice: Choice,
		defects: Crossfades,
		key: str | None,
		history: History,
	) -> PlayParameters | None:
		"""Paramètres de lecture du sonore choisi et chemin de sa voie ; None si le port ne connaît pas le sonore.
		history est l'historique du moment, comme pour choose_sound et playable_sound."""
		...

	def reading_parameters(self, choice: Choice, defects: Crossfades, key: str | None) -> Parameters:
		"""Paramètres de lecture du sonore choisi, sans effet de bord : la réservation les lit avant de jouer."""
		...

	def sound_duration(self, sound: int) -> timedelta | None:
		"""Durée du sonore ; None pour un stream, ou s'il n'existe pas."""
		...

	def present_sound_name(self, sound: int) -> str | None:
		"""Titre d'un sonore qui n'est pas supprimé, sinon son emplacement ; None s'il l'est, ou n'existe pas."""
		...

	def sound_name(self, sound: int) -> str | None:
		"""Titre d'un sonore, sinon son emplacement ; None s'il n'existe pas."""
		...

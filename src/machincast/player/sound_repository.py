"""Port d'accès aux sonores et à leurs paramètres de lecture (https://github.com/dascritch/machincast/issues/772).

L'ordonnanceur et la diffusion lisent les sonores, vérifient leur jouabilité et leurs paramètres
de lecture (durées, fondus, métadonnées, état sain) uniquement via ce port.

Deux adaptateurs le réalisent, et la même suite de contrat (tests/contrat) les vérifie :

- PostgresRepository (machincast.player.sound_postgres), la base de production ;
- InMemoryRepository, en mémoire : il ne touche à aucune base, et les tests tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

from __future__ import annotations

import copy
from collections.abc import Generator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Protocol

from machincast.player.airplay_repository import AirplayRepository
from machincast.player.history import IN_DATABASE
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


class InMemoryRepository:
	"""Adaptateur en mémoire pour SoundRepository."""

	def __init__(self) -> None:
		self._sounds: dict[int, SoundFileRecord] = {}
		self._health: dict[int, SoundHealth] = {}
		self._properties: dict[int, dict[str, Any]] = {}
		self._bank_sounds: dict[int, list[int]] = {}
		self._play_parameters: dict[int, PlayParameters] = {}
		self._expired: set[int] = set()
		self._audited: set[int] = set()
		self._listed: dict[int, list[tuple[int, str | None]]] = {}

	def add_listed_file(self, event: int, sound: int, location: str | None) -> None:
		"""Le sonore est placé dans la liste de l'événement."""
		self._listed.setdefault(event, []).append((sound, location))

	def listed_files(self, events: list[int]) -> dict[int, list[tuple[int, str | None]]]:
		found: dict[int, list[tuple[int, str | None]]] = {}
		for event in events:
			found[event] = list(self._listed.get(event, []))
		return found

	def mark_audited(self, sound: int) -> None:
		"""Le sonore a eu son audit complet : il n'est plus à analyser."""
		self._audited.add(sound)

	@contextmanager
	def transaction(self) -> Generator[None]:
		"""Une copie des données, rendue si le bloc lève une exception : l'annulation d'une transaction."""
		saved_sounds = copy.deepcopy(self._sounds)
		saved_health = copy.deepcopy(self._health)
		saved_properties = copy.deepcopy(self._properties)
		saved_banks = copy.deepcopy(self._bank_sounds)
		saved_plays = copy.deepcopy(self._play_parameters)
		saved_expired = set(self._expired)
		try:
			yield
		except Exception:
			self._sounds = saved_sounds
			self._health = saved_health
			self._properties = saved_properties
			self._bank_sounds = saved_banks
			self._play_parameters = saved_plays
			self._expired = saved_expired
			raise

	def expire(self, sound: int) -> None:
		"""Le sonore a dépassé sa fin de diffusion : il n'est plus jouable, comme en base (broadcast_end passée)."""
		self._expired.add(sound)

	def add_sound(
		self,
		sound: int,
		location: str = "",
		bank: int | None = None,
		properties: dict[str, Any] | None = None,
	) -> None:
		self._sounds[sound] = SoundFileRecord(location=location)
		self._health[sound] = SoundHealth(sound_type="file", state="active", location=location, last=True)
		self._properties[sound] = (properties) or ({})
		if bank is not None:
			self._bank_sounds.setdefault(bank, []).append(sound)

	def choose_sound(
		self,
		bank: int,
		instant: datetime,
		randomness: Randomness,
		excluded_list: frozenset[int],
		airplay: AirplayRepository,
		history: History,
	) -> int | None:
		"""Le premier sonore jouable de la banque qui n'a pas encore été joué ou prévu ; quand il n'en reste plus, le
		cycle reprend au premier jouable. None si la banque n'a rien de jouable."""
		candidates = []
		for sound in self._bank_sounds.get(bank, []):
			if (sound not in excluded_list) and (sound not in self._expired):
				candidates.append(sound)
		if not candidates:
			return None
		# Sans connexion, l'historique ne lit que ce qui lui a été passé (passages prévus) ; la base n'est pas lue, et
		# l'historique de la base ne compte alors aucun passage.
		played: set[int] = set()
		if history is not IN_DATABASE:
			played = set(history.played_via_bank(None, bank))
		for sound in candidates:
			if sound not in played:
				return sound
		return candidates[0]

	def playable_sound(
		self,
		sound: int,
		instant: datetime,
		airplay: AirplayRepository,
		history: History,
	) -> bool:
		return (sound in self._sounds) and (sound not in self._expired)

	def file_on_record(self, sound: int) -> SoundFileRecord | None:
		return self._sounds.get(sound)

	def health(self, sound: int) -> SoundHealth | None:
		return self._health.get(sound)

	def needs_audit(self, sound: int) -> bool:
		record = self._sounds.get(sound)
		if (record is None) or (record.location is None):
			return False
		return sound not in self._audited

	def sound_properties(self, sound: int) -> dict[str, Any]:
		return self._properties.get(sound, {})

	def set_play_parameters(self, sound: int, parameters: Parameters, path: Path | str | None = None) -> None:
		"""Ce que le test fait jouer pour ce sonore : ses paramètres et le chemin de sa voie."""
		self._play_parameters[sound] = PlayParameters(parameters=parameters, path=path)

	def play_parameters(
		self,
		choice: Choice,
		defects: Crossfades,
		key: str | None,
		history: History,
	) -> PlayParameters | None:
		return self._play_parameters.get(choice.sound)

	def reading_parameters(self, choice: Choice, defects: Crossfades, key: str | None) -> Parameters:
		stored = self._play_parameters.get(choice.sound)
		if stored is not None:
			return stored.parameters
		# Import local : broadcast_types importe rundown, qui importe ce module.
		from machincast.player.broadcast_types import Parameters as ReadParameters

		return ReadParameters(None, timedelta(0), timedelta(0))

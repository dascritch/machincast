"""Port de l'historique de diffusion et du journal des incidents (https://github.com/dascritch/machincast/issues/772).

Tout ce que la diffusion et l'ordonnanceur lisent dans l'historique (compteurs de lectures, cycles des banques,
position dans les listes) et tout ce qu'ils y écrivent (passages, log, expirations) passe par ce port.
Il reçoit et rend des valeurs métier, jamais de ligne psycopg.

Deux adaptateurs le réalisent, et la même suite de contrat (tests/contrat) les vérifie :

- PostgresRepository (machincast.player.airplay_postgres), la base de production ;
- InMemoryRepository, en mémoire : il ne touche à aucune base, et les tests tournent sans serveur.

Ce module n'importe ni psycopg ni la base : il se charge seul.
"""

import copy
import uuid
from collections.abc import Collection, Generator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class LastPlay:
	"""Le passage le plus récent de tout l'historique, et la banque qui l'a fourni."""

	id: uuid.UUID
	bank: int | None
	"""None pour un sonore placé directement dans un événement."""
	start: datetime | None = None
	event: int | None = None
	item: int | None = None
	"""Élément de la liste de l'événement qui l'a fait jouer."""
	item_sequence: int | None = None
	"""Élément de la séquence qui l'a fait jouer (https://github.com/dascritch/machincast/issues/99)."""


@dataclass(frozen=True)
class PlayStart:
	"""Paramètres du début d'un passage en airplay (https://github.com/dascritch/machincast/issues/441)."""

	sound: int
	bank: int | None
	event: int | None
	item: int | None
	instant: datetime
	sequence: int | None = None
	item_sequence: int | None = None
	lender: int | None = None


@dataclass(frozen=True)
class Play:
	"""Un passage enregistré au début de sa diffusion."""

	id: uuid.UUID
	sound: int
	bank: int | None
	event: int | None
	item: int | None
	start: datetime
	sequence: int | None = None
	"""Séquence qui a fait jouer le sonore (https://github.com/dascritch/machincast/issues/99)."""
	item_sequence: int | None = None
	"""Élément de cette séquence."""
	lender: int | None = None
	"""L'événement au nom de qui le passage est joué (https://github.com/dascritch/machincast/issues/399)."""

	@classmethod
	def of(cls, start: PlayStart) -> "Play":
		"""Le passage qui commence ainsi, sous un identifiant neuf."""
		return cls(
			uuid.uuid4(),
			start.sound,
			start.bank,
			start.event,
			start.item,
			start.instant,
			start.sequence,
			start.item_sequence,
			start.lender,
		)


@dataclass(frozen=True)
class Expiry:
	"""Une exclusion expirée lors d'un contrôle de péremption."""

	sound: int
	cause: str


@dataclass(frozen=True)
class LogRecord:
	"""Une entrée consignée dans le journal."""

	level: str
	kind: str
	message: str
	instant: datetime | None
	"""None : l'heure de l'écriture, comme la base y met celle de son serveur."""
	sound: int | None = None
	bank: int | None = None
	event: int | None = None
	origin: str | None = None
	api_user: str | None = None


class AirplayRepository(Protocol):
	"""Ce que la diffusion et l'ordonnanceur attendent de la persistance de l'historique et du log."""

	def transaction(self) -> AbstractContextManager[None]:
		"""Contexte transactionnel garantissant la cohérence des écritures et lectures."""
		...

	def record(
		self,
		level: str,
		kind: str,
		message: str,
		instant: datetime | None = None,
		sound: int | None = None,
		bank: int | None = None,
		event: int | None = None,
		origin: str | None = None,
		api_user: str | None = None,
	) -> None:
		"""Consigne un événement ou incident dans le journal."""
		...

	def begin_play(self, start: PlayStart) -> Play:
		"""Enregistre le démarrage d'un passage et retourne son identifiant."""
		...

	def finish_play(
		self,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = "interrupted playback",
	) -> None:
		"""Enregistre la fin ou l'incident d'un passage."""
		...

	def close_unfinished(self, instant: datetime) -> None:
		"""Clôture les passages restés sans fin lors d'un arrêt brutal précédent."""
		...

	def expire(self, instant: datetime, sound: int | None = None) -> list[Expiry]:
		"""Purger les exclusions temporaires expirées."""
		...

	def last_play(self) -> LastPlay | None:
		"""Passage le plus récent, tous événements confondus ; None si vide."""
		...

	def last_item(self, event: int, since: datetime | None) -> int | None:
		"""Dernier élément joué pour une occurrence d'événement."""
		...

	def last_play_of_banks(self, banks: Collection[int]) -> datetime | None:
		"""Heure de début du dernier passage pour l'une des banques spécifiées."""
		...

	def plays(self, sounds: Collection[int]) -> dict[int, int]:
		"""Nombre de passages de chaque sonore sur tout l'historique."""
		...

	def played_via_bank(self, bank: int) -> list[int]:
		"""Sonores joués via la banque, du plus récent au plus ancien."""
		...

	def played_files(self, event: int, since: datetime, until: datetime | None) -> list[int]:
		"""Fichiers joués par l'événement dans l'intervalle donné, du plus ancien au plus récent."""
		...


@dataclass
class PlayRecord:
	"""Enregistrement interne d'un passage en mémoire."""

	play: Play
	end: datetime | None = None
	cut: bool = False
	error: str | None = None
	kind: str = "interrupted playback"


class InMemoryRepository:
	"""Adaptateur en mémoire de l'historique et du log.

	Il simule les écritures et lectures en mémoire sans base de données.
	La transaction crée une copie de sauvegarde et restaure l'état en cas d'exception (rollback).
	"""

	def __init__(self) -> None:
		self._plays: list[PlayRecord] = []
		self._logs: list[LogRecord] = []
		self._streams: set[int] = set()

	def declare_stream(self, sound: int) -> None:
		"""Déclare un sonore de type flux ; les autres sont des fichiers. La base le lit dans `sounds.type`."""
		self._streams.add(sound)

	@contextmanager
	def transaction(self) -> Generator[None]:
		saved_plays = copy.deepcopy(self._plays)
		saved_logs = copy.deepcopy(self._logs)
		try:
			yield
		except Exception:
			self._plays = saved_plays
			self._logs = saved_logs
			raise

	def record(
		self,
		level: str,
		kind: str,
		message: str,
		instant: datetime | None = None,
		sound: int | None = None,
		bank: int | None = None,
		event: int | None = None,
		origin: str | None = None,
		api_user: str | None = None,
	) -> None:
		"""Ajoute une entrée au log ; sans instant, elle le garde vide, là où la base met l'heure de son serveur."""
		self._logs.append(
			LogRecord(
				level=level,
				kind=kind,
				message=message,
				instant=instant,
				sound=sound,
				bank=bank,
				event=event,
				origin=origin,
				api_user=api_user,
			)
		)

	def begin_play(self, start: PlayStart) -> Play:
		play = Play.of(start)
		self._plays.append(PlayRecord(play=play))
		return play

	def finish_play(
		self,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = "interrupted playback",
	) -> None:
		"""Termine le passage ; une erreur se consigne en incident, une coupure nette en information."""
		for record in reversed(self._plays):
			if record.play.id == play.id:
				record.end = instant
				record.cut = cut
				record.error = error
				record.kind = kind
				break
		if error is not None:
			self.record("incident", kind, error, instant, sound=play.sound, bank=play.bank, event=play.event)
			return
		if cut:
			self.record("info", "clean cut", "clean cut", instant, sound=play.sound, bank=play.bank, event=play.event)

	def close_unfinished(self, instant: datetime) -> None:
		for record in self._plays:
			if record.end is None:
				record.end = instant

	def expire(self, instant: datetime, sound: int | None = None) -> list[Expiry]:
		return []

	def last_play(self) -> LastPlay | None:
		if not self._plays:
			return None
		last = self._plays[-1].play
		return LastPlay(
			id=last.id,
			bank=last.bank,
			start=last.start,
			event=last.event,
			item=last.item,
			item_sequence=last.item_sequence,
		)

	def last_item(self, event: int, since: datetime | None) -> int | None:
		for record in reversed(self._plays):
			if (
				(record.play.event == event)
				and (record.play.item is not None)
				and ((since is None) or (record.play.start >= since))
			):
				return record.play.item
		return None

	def last_play_of_banks(self, banks: Collection[int]) -> datetime | None:
		bank_set = set(banks)
		latest: datetime | None = None
		for record in self._plays:
			if (
				(record.play.bank is not None)
				and (record.play.bank in bank_set)
				and ((latest is None) or (record.play.start > latest))
			):
				latest = record.play.start
		return latest

	def plays(self, sounds: Collection[int]) -> dict[int, int]:
		sound_set = set(sounds)
		counts: dict[int, int] = {}
		for sound in sound_set:
			counts[sound] = 0
		for record in self._plays:
			if record.play.sound in counts:
				counts[record.play.sound] += 1
		return counts

	def played_via_bank(self, bank: int) -> list[int]:
		result: list[int] = []
		for record in reversed(self._plays):
			if record.play.bank == bank:
				result.append(record.play.sound)
		return result

	def played_files(self, event: int, since: datetime, until: datetime | None) -> list[int]:
		result: list[int] = []
		for record in self._plays:
			if (
				(record.play.event == event)
				and (record.play.sound not in self._streams)
				and (record.play.start >= since)
				and ((until is None) or (record.play.start < until))
			):
				result.append(record.play.sound)
		return result

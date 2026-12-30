"""Doublure en mémoire du port d'historique (machincast.player.airplay_repository), pour les tests de contrat et d'intégration.

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

import copy
from collections.abc import Collection, Generator
from contextlib import contextmanager
from datetime import datetime

from machincast.player.airplay_repository import Expiry, LastPlay, LogRecord, Play, PlayRecord, PlayStart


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

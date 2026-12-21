"""Historique de diffusion, en base ou en mémoire (https://github.com/dascritch/machincast/issues/21).

Tout ce que le binaire lecture lit dans l'airplay pour décider (compteurs de lectures, cycles des banques, position
dans les listes), et tout ce qu'il y écrit (passages, log, expirations), passe par un Historique :

- HistoryInDatabase (IN_DATABASE), pour la diffusion : il lit et écrit la base, par machincast.player.saving et
  machincast.player.expiry ;
- SimulatedHistory (machincast.player.simulation), pour la simulation : il lit la base sans jamais y écrire, et tient
  en mémoire les passages, le log et les expirations simulés, dont ses lectures tiennent compte ;
- HistoryInPlayback et PlannedHistory, pour anticiper une décision ou prévoir les sonores à venir : ils lisent
  l'historique de la diffusion sans jamais y écrire, le second en y ajoutant des passages prévus.

Les deux donnent les mêmes réponses pour un même historique : la logique de lecture est la même en diffusion et en
simulation.
"""

import uuid
from collections.abc import Collection
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Protocol

import psycopg
from psycopg.rows import TupleRow

from machincast.conversion import integer_or_none
from machincast.i18n import N_
from machincast.player import queries, saving
from machincast.player.airplay_repository import AirplayRepository
from machincast.player.airplay_repository import (
	Expiry as Expiry,
)
from machincast.player.airplay_repository import (
	LastPlay as LastPlay,
)
from machincast.player.airplay_repository import (
	Play as Play,
)
from machincast.player.airplay_repository import (
	PlayStart as PlayStart,
)
from machincast.player.expiry import expire

Connection = psycopg.Connection[TupleRow]


def require_connection(connection: Connection | None) -> Connection:
	"""La connexion d'un historique en base : sans elle, il n'a rien à lire ni à écrire."""
	if connection is None:
		raise ValueError("l'historique en base exige une connexion")
	return connection


class History(Protocol):
	def plays(self, connection: Connection | None, sounds: Collection[int]) -> dict[int, int]:
		"""Passages de chaque sonore (lignes de début), sur tout l'historique, quelle que soit la banque."""
		...

	def played_via_bank(self, connection: Connection | None, bank: int) -> list[int]:
		"""Sonores joués via la banque, du passage le plus récent au plus ancien."""
		...

	def last_item(self, connection: Connection | None, event: int, since: datetime | None) -> int | None:
		"""Élément de l'événement joué en dernier, depuis cet instant s'il est donné ; un passage hors de la liste,
		inséré à la main ou stream d'un feed, n'en est pas un (https://github.com/dascritch/machincast/issues/530)."""
		...

	def last_play(self, connection: Connection | None) -> LastPlay | None:
		"""Passage le plus récent, tous événements confondus ; None si l'historique est vide."""
		...

	def played_files(
		self, connection: Connection | None, event: int, since: datetime, until: datetime | None
	) -> list[int]:
		"""Les fichiers joués par l'événement depuis cet instant, et avant l'autre s'il est donné, du plus ancien au plus
		récent, sans les streams (https://github.com/dascritch/machincast/issues/692)."""
		...

	def last_play_of_banks(self, connection: Connection | None, banks: Collection[int]) -> datetime | None:
		"""Début du dernier passage fourni par l'une de ces banques ; None si aucune n'a joué
		(https://github.com/dascritch/machincast/issues/640)."""
		...

	def begin_play(
		self,
		connection: Connection | None,
		start: PlayStart,
	) -> Play: ...

	def finish_play(
		self,
		connection: Connection | None,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = N_("interrupted playback"),
	) -> None: ...

	def record(
		self,
		connection: Connection | None,
		level: str,
		kind: str,
		message: str,
		instant: datetime | None = None,
		sound: int | None = None,
		bank: int | None = None,
		event: int | None = None,
		origin: str | None = None,
		api_user: str | None = None,
	) -> None: ...

	def expire(self, connection: Connection | None, instant: datetime, sound: int | None = None) -> list[Expiry]: ...

	def close_unfinished(self, connection: Connection | None, instant: datetime) -> None:
		"""Ferme les passages restés sans fin, au démarrage de Machin player
		(https://github.com/dascritch/machincast/issues/674)."""
		...


@dataclass(frozen=True)
class HistoryInPlayback:
	"""Un historique qui lit celui qu'il enveloppe, sans jamais rien écrire : pour anticiper une décision sans en
	laisser de trace (https://github.com/dascritch/machincast/issues/169)."""

	source: History

	def plays(self, connection: Connection | None, sounds: Collection[int]) -> dict[int, int]:
		return self.source.plays(connection, sounds)

	def played_via_bank(self, connection: Connection | None, bank: int) -> list[int]:
		return self.source.played_via_bank(connection, bank)

	def last_item(self, connection: Connection | None, event: int, since: datetime | None) -> int | None:
		return self.source.last_item(connection, event, since)

	def last_play(self, connection: Connection | None) -> LastPlay | None:
		return self.source.last_play(connection)

	def played_files(
		self, connection: Connection | None, event: int, since: datetime, until: datetime | None
	) -> list[int]:
		return self.source.played_files(connection, event, since, until)

	def last_play_of_banks(self, connection: Connection | None, banks: Collection[int]) -> datetime | None:
		return self.source.last_play_of_banks(connection, banks)

	def begin_play(
		self,
		connection: Connection | None,
		start: PlayStart,
	) -> Play:
		raise AssertionError("une anticipation ne commence aucun passage")

	def finish_play(
		self,
		connection: Connection | None,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = N_("interrupted playback"),
	) -> None:
		raise AssertionError("une anticipation ne termine aucun passage")

	def record(
		self,
		connection: Connection | None,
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
		"""Rien n'est consigné : ce sera fait quand la décision sera prise pour de bon."""

	def expire(self, connection: Connection | None, instant: datetime, sound: int | None = None) -> list[Expiry]:
		return []

	def close_unfinished(self, connection: Connection | None, instant: datetime) -> None:
		"""Une anticipation ne ferme rien."""


@dataclass(frozen=True)
class PlannedHistory(HistoryInPlayback):
	"""Un historique qui lit celui qu'il enveloppe, suivi des passages prévus, sans jamais rien écrire : pour prévoir
	les sonores à venir (https://github.com/dascritch/machincast/issues/228). Les passages prévus, du plus ancien au
	plus récent, comptent comme s'ils avaient été joués ; la liste s'allonge au fil de la prévision. Ce que les
	décisions consigneraient est gardé dans consignes, sans heure : la diffusion le consigne quand le sonore prévu
	devient le prochain."""

	planned_list: list[Play] = field(default_factory=list)
	recorded_list: list[dict[str, Any]] = field(default_factory=list)

	def record(
		self,
		connection: Connection | None,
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
		"""Note la ligne du log sans l'écrire : une anticipation n'écrit rien en base."""
		self.recorded_list.append(
			{
				"level": level,
				"kind": kind,
				"message": message,
				"sound": sound,
				"bank": bank,
				"event": event,
			}
		)

	def plays(self, connection: Connection | None, sounds: Collection[int]) -> dict[int, int]:
		counts = self.source.plays(connection, sounds)
		for play in self.planned_list:
			if play.sound in counts:
				counts[play.sound] += 1
		return counts

	def played_via_bank(self, connection: Connection | None, bank: int) -> list[int]:
		planned_list = []
		for play in reversed(self.planned_list):
			if play.bank == bank:
				planned_list.append(play.sound)
		return planned_list + self.source.played_via_bank(connection, bank)

	def last_item(self, connection: Connection | None, event: int, since: datetime | None) -> int | None:
		for play in reversed(self.planned_list):
			if (play.event == event) and (play.item is not None) and ((since is None) or (play.start >= since)):
				return play.item
		return self.source.last_item(connection, event, since)

	def played_files(
		self, connection: Connection | None, event: int, since: datetime, until: datetime | None
	) -> list[int]:
		"""Les fichiers joués, puis ceux prévus : seuls les fichiers se prévoient dans une occurrence qui rejoue."""
		found = self.source.played_files(connection, event, since, until)
		for play in self.planned_list:
			if (play.event == event) and (play.start >= since) and ((until is None) or (play.start < until)):
				found.append(play.sound)
		return found

	def last_play(self, connection: Connection | None) -> LastPlay | None:
		if not self.planned_list:
			return self.source.last_play(connection)
		play = self.planned_list[-1]
		return LastPlay(play.id, play.bank, play.start, play.event, play.item, play.item_sequence)

	def last_play_of_banks(self, connection: Connection | None, banks: Collection[int]) -> datetime | None:
		for play in reversed(self.planned_list):
			if play.bank in banks:
				return play.start
		return self.source.last_play_of_banks(connection, banks)


class HistoryInDatabase:
	"""L'airplay et le log de la base, avec les droits de la lecture."""

	def plays(self, connection: Connection | None, sounds: Collection[int]) -> dict[int, int]:
		lines = queries.play_counts(require_connection(connection), sounds)
		counts = {}
		for sound, count in lines:
			counts[int(str(sound))] = int(str(count))
		plays = {}
		for wanted in sounds:
			plays[wanted] = counts.get(wanted, 0)
		return plays

	def played_via_bank(self, connection: Connection | None, bank: int) -> list[int]:
		lines = queries.played_via_bank(require_connection(connection), bank)
		played_via_bank = []
		for line in lines:
			played_via_bank.append(int(str(line[0])))
		return played_via_bank

	def last_item(self, connection: Connection | None, event: int, since: datetime | None) -> int | None:
		line = queries.last_item(require_connection(connection), event, since)
		if (line is None) or (line[0] is None):
			return None
		return int(str(line[0]))

	def played_files(
		self, connection: Connection | None, event: int, since: datetime, until: datetime | None
	) -> list[int]:
		found = []
		for line in queries.played_files(require_connection(connection), event, since, until):
			found.append(int(str(line[0])))
		return found

	def last_play(self, connection: Connection | None) -> LastPlay | None:
		"""Le passage le plus récent, tous événements confondus ; None si l'historique est vide."""
		line = queries.last_play(require_connection(connection))
		if line is None:
			return None
		play, bank, start, event, item, item_sequence = line
		if isinstance(start, datetime):
			known_start = start
		else:
			known_start = None
		return LastPlay(
			uuid.UUID(str(play)),
			integer_or_none(bank),
			known_start,
			integer_or_none(event),
			integer_or_none(item),
			integer_or_none(item_sequence),
		)

	def last_play_of_banks(self, connection: Connection | None, banks: Collection[int]) -> datetime | None:
		line = queries.last_play_of_banks(require_connection(connection), list(banks))
		if (line is None) or (not isinstance(line[0], datetime)):
			return None
		return line[0]

	def begin_play(
		self,
		connection: Connection | None,
		start: PlayStart,
	) -> Play:
		return saving.begin_play(require_connection(connection), start)

	def finish_play(
		self,
		connection: Connection | None,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = N_("interrupted playback"),
	) -> None:
		saving.finish_play(require_connection(connection), play, instant, cut=cut, error=error, kind=kind)

	def record(
		self,
		connection: Connection | None,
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
		"""Ajoute une ligne au log de la base ; sans instant, l'heure du serveur PostgreSQL."""
		saving.record(
			require_connection(connection),
			level,
			kind,
			message,
			instant,
			sound,
			bank,
			event,
			origin=origin,
			api_user=api_user,
		)

	def expire(self, connection: Connection | None, instant: datetime, sound: int | None = None) -> list[Expiry]:
		return expire(require_connection(connection), instant, sound)

	def close_unfinished(self, connection: Connection | None, instant: datetime) -> None:
		saving.close_unfinished(require_connection(connection), instant)


@dataclass
class AirplayHistory:
	"""L'historique lu et écrit par le port de l'airplay, sans connexion : la source sur laquelle les passages en cours
	et prévus se superposent (https://github.com/dascritch/machincast/issues/772)."""

	airplay: AirplayRepository

	def plays(self, connection: Connection | None, sounds: Collection[int]) -> dict[int, int]:
		return self.airplay.plays(sounds)

	def played_via_bank(self, connection: Connection | None, bank: int) -> list[int]:
		return self.airplay.played_via_bank(bank)

	def last_item(self, connection: Connection | None, event: int, since: datetime | None) -> int | None:
		return self.airplay.last_item(event, since)

	def last_play(self, connection: Connection | None) -> LastPlay | None:
		return self.airplay.last_play()

	def played_files(
		self, connection: Connection | None, event: int, since: datetime, until: datetime | None
	) -> list[int]:
		return self.airplay.played_files(event, since, until)

	def last_play_of_banks(self, connection: Connection | None, banks: Collection[int]) -> datetime | None:
		return self.airplay.last_play_of_banks(banks)

	def begin_play(self, connection: Connection | None, start: PlayStart) -> Play:
		return self.airplay.begin_play(start)

	def finish_play(
		self,
		connection: Connection | None,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = N_("interrupted playback"),
	) -> None:
		self.airplay.finish_play(play, instant, cut=cut, error=error, kind=kind)

	def record(
		self,
		connection: Connection | None,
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
		self.airplay.record(level, kind, message, instant, sound, bank, event, origin=origin, api_user=api_user)

	def expire(self, connection: Connection | None, instant: datetime, sound: int | None = None) -> list[Expiry]:
		return self.airplay.expire(instant, sound)

	def close_unfinished(self, connection: Connection | None, instant: datetime) -> None:
		self.airplay.close_unfinished(instant)


IN_DATABASE: History = HistoryInDatabase()
"""Historique de la diffusion : la base."""

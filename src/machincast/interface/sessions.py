"""Sessions sautées d'un événement (https://github.com/dascritch/machincast/issues/273), communes au calendrier et à la
fiche d'un événement (https://github.com/dascritch/machincast/issues/295).

Une session sautée se note en base par le jour où elle commence (event_skips). Elle se rétablit tant qu'elle n'a
pas commencé, et qu'aucun événement de même priorité n'a pris sa place (chevauchee). Le jour seul compte : une session
sautée le reste quand l'heure de l'événement change, et la fiche de l'événement l'annonce (next_skipped).

Une session se décale (https://github.com/dascritch/machincast/issues/631) : elle est sautée, et une copie ponctuelle
de son événement joue au nouveau moment, de même durée (moved_to). Rien ne les relie en base : rétablir la session laisse
la copie, qui se supprime depuis sa fiche.

Ces règles ne touchent pas la base : les sessions s'y écrivent par machincast.interface.event_sessions_repository
(https://github.com/dascritch/machincast/issues/1159).
"""

import dataclasses
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from machincast.shared.grid import NEVER, Event, overlap, sessions, wall_hour
from machincast.shared.grid_repository import GridRepository

ONE_DAY = timedelta(days=1)


@dataclass(frozen=True)
class Session:
	"""Une session d'un événement, en heure murale du poste ; sans fin, elle dure jusqu'au bout de sa liste."""

	event: Event
	start: datetime
	end: datetime | None


def past(session: Session, now: datetime) -> bool:
	"""Finie ; une session sans fin l'est le lendemain de son début."""
	moment = wall_hour(now)
	if session.end is None:
		return session.start.date() < moment.date()
	return session.end <= moment


def started(session: Session, now: datetime) -> bool:
	return session.start <= wall_hour(now)


def next_skipped(event: Event, now: datetime) -> Session | None:
	"""La première session sautée de l'événement qui n'est pas encore passée : en cours, ou à venir. Un saut dont le
	jour n'a plus de session, après un changement des jours de l'événement, ne compte pas."""
	for day in sorted(event.skipped_list):
		for start, end in sessions(event, day, day + ONE_DAY):
			session = Session(event, start, end)
			if not past(session, now):
				return session
	return None


def overlapped(repository: GridRepository, session: Session, now: datetime) -> tuple[Event, datetime] | None:
	"""L'événement de même priorité qui a pris la place de la session, et le premier instant commun ; None si elle
	peut revenir."""
	only = Event(
		id=session.event.id,
		name=session.event.name,
		priority=session.event.priority,
		start=session.start,
		end=session.end,
		days=frozenset(),
		modified_at=NEVER,
	)
	others = []
	for other in repository.grid():
		if other.id != session.event.id:
			others.append(other)
	return overlap(only, others, since=wall_hour(now))


def own_overlap(repository: GridRepository, identifier: int, now: datetime) -> tuple[Event, datetime] | None:
	"""L'événement de même priorité que celui-ci chevauche dans la grille à partir de maintenant, et le premier instant
	commun ; None sans chevauchement. Un événement qu'un autre fait jouer, une émission d'un créneau en alternance, n'est
	pas dans la grille : il ne joue jamais son propre créneau, et ne chevauche rien
	(https://github.com/dascritch/machincast/issues/702)."""
	events = {event.id: event for event in repository.grid()}
	own = events.pop(identifier, None)
	if own is None:
		return None
	return overlap(own, events.values(), since=now)


def moved_to(session: Session, start: datetime) -> Session:
	"""La session à ce début, de même durée."""
	end = None
	if session.end is not None:
		end = start + (session.end - session.start)
	return Session(session.event, start, end)


def moved_overlap(
	events: Iterable[Event], session: Session, start: datetime, now: datetime
) -> tuple[Event, datetime] | None:
	"""L'événement de cette grille, de même priorité, que la session décalée à start chevaucherait, et le premier instant commun ; None si
	elle peut y jouer. La session d'origine, sautée, ne compte plus ; les autres sessions de son événement, si."""
	moved = Event(
		id=0,
		name=session.event.name,
		priority=session.event.priority,
		start=start,
		end=moved_to(session, start).end,
		days=frozenset(),
		modified_at=NEVER,
	)
	others = []
	for other in events:
		if other.id == session.event.id:
			other = dataclasses.replace(other, skipped_list=other.skipped_list | {session.start.date()})
		others.append(other)
	return overlap(moved, others, since=wall_hour(now))


def moved_name(taken: Callable[[str], bool], named: str) -> str:
	"""Le nom de la copie : named, ou named suivi d'un numéro s'il est pris."""
	name, rank = named, 1
	while taken(name):
		rank += 1
		name = f"{named} ({rank})"
	return name

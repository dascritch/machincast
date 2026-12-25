"""Le planning à exporter (https://github.com/dascritch/machincast/issues/662) : les sessions des émissions et des
spéciaux de la grille, du premier jour au dernier, comme le calendrier de l'interface les montre.

- Une session qu'un plugin fait jouer par un autre événement, un créneau en alternance
  (https://github.com/dascritch/machincast/issues/609), a les noms de l'émission qui la joue.
- Une rediffusion (https://github.com/dascritch/machincast/issues/664) a ceux de l'émission rediffusée, et le début de
  la session qu'elle rejoue (Event.replaying).
- Une session annulée n'est gardée qu'à la demande, marquée comme telle.
- Ses métadonnées sont celles qu'un plugin donne à l'événement, comme celui des métadonnées
  (https://github.com/dascritch/machincast/issues/649, point « grid.event_metadata ») : l'export montre les champs
  choisis.
- Sa couleur est celle qu'un plugin donne à l'événement, comme celui des couleurs des émissions
  (https://github.com/dascritch/machincast/issues/628, point « grid.event_colour »), avec le texte noir ou blanc le plus
  lisible dessus ; aucune sans plugin qui la donne.

- La semaine type (https://github.com/dascritch/machincast/issues/817) est celle de l'interface
  (https://github.com/dascritch/machincast/issues/757) : chaque émission et chaque spécial récurrents à leurs jours,
  sans dates, avec leur récurrence quand ce n'est pas chaque semaine (typical_sessions).
- Un jour commence à l'heure de [grid] day_start (https://github.com/dascritch/machincast/issues/817) : à 4 h, une
  session de 2 h le lundi est du dimanche.

Les dates possibles vont du lendemain du jour le plus ancien que la base garde, la purge effaçant ce qui a plus de
database.retention jours, au jour qui en est autant après aujourd'hui (bounds).
"""

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.calendar import typical_blocks
from machincast.shared import week as first_day
from machincast.shared.colours import event_colour, readable_text
from machincast.shared.grid import Priority, plan, wall_hour
from machincast.shared.grid_postgres import current_grid
from machincast.shared.metadata import Values, event_metadata

Connection = psycopg.Connection[TupleRow]

PRINTED = (Priority.SHOW, Priority.SPECIAL)
"""Les émissions et les spéciaux : ni le fil musical, ni le secours."""
WEEK, DAY, TYPICAL = "week", "day", "typical"
LAYOUTS = (WEEK, DAY, TYPICAL)
INTERNAL, PUBLIC = "internal", "public"
NAMES = (INTERNAL, PUBLIC)
PDF, HTML, CSV = "pdf", "html", "csv"
FORMATS = (PDF, HTML, CSV)
DEFAULT_WEEKS = 4
"""Le planning proposé : les quatre semaines à venir."""


@dataclass(frozen=True)
class Options:
	"""Ce que la fenêtre demande : la présentation, les noms, les sessions annulées, les rediffusions et les couleurs à
	montrer, les dates et le format."""

	first: date
	last: date
	layout: str = WEEK
	names: str = PUBLIC
	cancelled: bool = False
	reruns: bool = True
	colours: bool = True
	format: str = PDF
	metadata: tuple[str, ...] = ()
	"""Les champs de métadonnées à montrer, par leur nom (https://github.com/dascritch/machincast/issues/649)."""
	details: bool = False
	"""Par semaine, chaque bloc dit aussi ses heures et sa priorité (https://github.com/dascritch/machincast/issues/717)."""


@dataclass(frozen=True)
class Session:
	"""Une session du planning."""

	event: int
	"""L'événement qui la joue."""
	start: datetime
	end: datetime
	"""Sa fin, ou, sans fin, celle que dessine le calendrier : le début suivant, au plus tard minuit."""
	internal_name: str
	public_name: str | None
	priority: str
	cancelled: bool = False
	rerun: datetime | None = None
	"""Pour une rediffusion, le début de la session qu'elle rejoue."""
	colour: str | None = None
	text_colour: str | None = None
	metadata: Mapping[str, str] = field(default_factory=Values)
	"""Ses métadonnées, par nom de champ ; vide pour un champ sans valeur."""
	rhythm: str | None = None
	"""Sa récurrence, dans la semaine type (https://github.com/dascritch/machincast/issues/817) ; None dans un planning
	daté."""
	share: float | None = None
	"""Dans la semaine type, la part de la largeur de son créneau que prend son bloc quand elle y est seule, que donne
	un plugin (https://github.com/dascritch/machincast/issues/856) ; None, toute."""

	def name(self, names: str) -> str:
		"""Le nom public, sinon le nom interne ; ou le nom interne."""
		if names == PUBLIC:
			return (self.public_name) or (self.internal_name)
		return self.internal_name


TYPICAL_DAY = date(2001, 1, 1)
"""Un jour de la semaine que dessine la semaine type, qui n'a pas de dates : seuls comptent les jours de la semaine."""


def typical_days() -> list[date]:
	"""Les sept jours de la semaine type, du premier jour de la semaine réglé
	(https://github.com/dascritch/machincast/issues/762)."""
	first = first_day.start(TYPICAL_DAY)
	found = []
	for offset in range(first_day.WEEK):
		found.append(first + timedelta(days=offset))
	return found


def bounds(today: date, retention: int) -> tuple[date, date]:
	"""Les dates possibles : du lendemain du jour que la purge efface, à autant de jours après aujourd'hui."""
	return today - timedelta(days=retention - 1), today + timedelta(days=retention)


def default_dates(today: date) -> tuple[date, date]:
	"""Le planning proposé : du premier jour de cette semaine, lundi ou dimanche selon [grid] first_day
	(https://github.com/dascritch/machincast/issues/762), au dernier, DEFAULT_WEEKS semaines plus tard."""
	first = first_day.start(today)
	return first, first + timedelta(weeks=DEFAULT_WEEKS) - timedelta(days=1)


def _names(connection: Connection, identifiers: list[int]) -> dict[int, tuple[str, str | None]]:
	found: dict[int, tuple[str, str | None]] = {}
	for identifier, internal, public in connection.execute(
		"SELECT id, internal_name, public_name FROM events WHERE id = ANY(%s)", (identifiers,)
	).fetchall():
		public_name = None
		if public is not None:
			public_name = str(public)
		found[int(str(identifier))] = (str(internal), public_name)
	return found


def sessions(connection: Connection, first: date, last: date, *, cancelled: bool = False) -> list[Session]:
	"""Les sessions des émissions et des spéciaux qui commencent du premier jour au dernier, compris, par début ; les
	sessions annulées, avec cancelled. Celles d'un événement supprimé depuis, d'avant sa suppression, comprises. Un jour
	commence à l'heure réglée par [grid] day_start (https://github.com/dascritch/machincast/issues/817) : à 4 h, une
	session de 2 h le lundi est du dimanche."""
	with connection.transaction():
		planned = plan(
			current_grid(connection).grid_with_deleted(),
			first_day.opening(first),
			first_day.opening(last + timedelta(days=1)),
			first_day.day_start(),
		)
	kept = []
	for session in planned:
		start = session.occurrence.start
		event = session.occurrence.event
		if (event.priority in PRINTED) and (start is not None) and ((cancelled) or (not session.skipped)):
			kept.append(session)
	identifiers = []
	for session in kept:
		identifiers.append(session.occurrence.event.id)
	with connection.transaction():
		names = _names(connection, identifiers)
	found = []
	for session in kept:
		event = session.occurrence.event
		start = session.occurrence.start
		assert start is not None
		if first <= first_day.grid_day(wall_hour(start)) <= last:
			internal, public = names.get(event.id, (event.name, None))
			colour = event_colour(event.id, str(event.priority))
			text_colour = None
			if colour is not None:
				text_colour = readable_text(colour)
			rerun = None
			if (event.replaying is not None) and (event.replaying.start is not None):
				rerun = event.replaying.start
			found.append(
				Session(
					event=event.id,
					start=wall_hour(start),
					end=wall_hour(session.end),
					internal_name=internal,
					public_name=public,
					priority=str(event.priority),
					cancelled=session.skipped,
					rerun=rerun,
					colour=colour,
					text_colour=text_colour,
					metadata=event_metadata(event.id),
				)
			)
	found.sort(key=_order)
	return found


def typical_sessions(connection: Connection) -> list[Session]:
	"""Les sessions de la semaine type, comme l'interface la montre (machincast.interface.typical_week,
	https://github.com/dascritch/machincast/issues/757) : chaque émission et chaque spécial récurrents à leurs jours,
	avec leur récurrence, sur les jours de typical_days (https://github.com/dascritch/machincast/issues/817)."""
	found = []
	for block in typical_blocks(connection, current_grid(connection), typical_days()):
		event = block.event
		if event.priority in PRINTED:
			colour = event_colour(event.id, str(event.priority))
			text_colour = None
			if colour is not None:
				text_colour = readable_text(colour)
			found.append(
				Session(
					event=event.id,
					start=block.start,
					end=block.end,
					internal_name=event.name,
					public_name=block.public_name,
					priority=str(event.priority),
					colour=colour,
					text_colour=text_colour,
					metadata=event_metadata(event.id),
					rhythm=block.rhythm,
					share=block.share,
				)
			)
	return found


def _order(session: Session) -> tuple[datetime, str]:
	return session.start, session.internal_name

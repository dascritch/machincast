"""Ce que les templates savent de l'antenne (https://github.com/dascritch/machincast/issues/123).

Une Antenna donne les événements et les titres par rang : 0 pour celui en cours, -1 pour le suivant, -2 pour celui
d'après…, 1 pour le précédent, 2 pour celui d'avant… Un rang inconnu donne un Item vide, dont chaque champ est None,
que le template rend vide.

build la lit comme Machin player l'annonce : le sonore en cours et les sonores passés de l'airplay, avec le texte de la
page publique, masquage appliqué ; le prochain sonore, ceux qui le suivent et l'événement suivant, de l'état que publie
la socket d'état (Context.playing dans Machin player, sa première ligne dans Machin interface) ; les événements passés,
de l'airplay. sample est l'antenne d'exemple de « Tester le fichier » et de « Tester l'envoi ».
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.configuration import Metadata
from machincast.conversion import text_or_none
from machincast.i18n import current, short_date
from machincast.player.outputs import first_public_name, hides, public_text, read_plays
from machincast.shared import week as first_day
from machincast.shared.colours import event_colour, readable_text
from machincast.shared.grid import Priority, plan
from machincast.shared.grid_postgres import current_grid
from machincast.shared.metadata import Values, event_metadata
from machincast.shared.metadata import fields as metadata_fields
from machincast.webserver import hour_grid
from machincast_push import queries
from machincast_push.texts import t

Connection = psycopg.Connection[TupleRow]

PREVIOUS = 5
"""Le nombre de titres et d'événements passés que l'antenne connaît."""
GRID_DAYS = 14
"""La grille publiée, par défaut : deux semaines à venir, du début du jour, et la semaine en cours depuis son premier jour
(https://github.com/dascritch/machincast/issues/760) ; une publication en règle la durée (model.Publication.days)."""
PUBLISHED = (Priority.SHOW, Priority.SPECIAL)
"""Seuls les émissions et les spéciaux sont publiés : ni fil musical, ni imprévu."""


@dataclass(frozen=True)
class Show:
	"""Une session de la grille : son nom public, sinon son nom interne, sa priorité (show ou special), son début et sa
	fin, un identifiant stable, pour un agenda (UID iCalendar), et sa couleur « #rrggbb », que donne un plugin, comme
	celui des couleurs des émissions (point « grid.event_colour »), avec le texte noir ou blanc le plus lisible dessus ;
	aucune sans plugin qui la donne."""

	name: str
	public_name: str | None
	internal_name: str
	priority: str
	start: datetime
	end: datetime
	event: int
	uid: str
	colour: str | None = None
	text_colour: str | None = None
	rerun: datetime | None = None
	"""Pour une rediffusion, le début de la session qu'elle rejoue (Event.replaying,
	https://github.com/dascritch/machincast/issues/664) ; None pour une session qui n'en est pas une, ou quand la
	publication ne signale pas les rediffusions (model.Publication.reruns)."""
	metadata: Mapping[str, str] = field(default_factory=Values)
	"""Ses métadonnées, que donne un plugin, comme celui des métadonnées (point « grid.event_metadata »,
	https://github.com/dascritch/machincast/issues/649) : show.metadata.podcast ; vide pour un champ sans valeur."""


@dataclass(frozen=True)
class Item:
	"""Un événement ou un titre : son nom public, et ce qu'on en sait. Pour un titre masqué, artist et title sont vides,
	et name est le nom public qui les remplace, comme sur la page publique."""

	name: str | None = None
	public_name: str | None = None
	internal_name: str | None = None
	artist: str | None = None
	title: str | None = None
	start: datetime | None = None
	end: datetime | None = None
	duration: float | None = None
	metadata: Mapping[str, str] = field(default_factory=Values)
	"""Pour un événement, ses métadonnées, que donne un plugin (point « grid.event_metadata »,
	https://github.com/dascritch/machincast/issues/649) : event(0).metadata.podcast ; vide pour un champ sans valeur, et
	pour un titre."""


EMPTY = Item()


@dataclass(frozen=True)
class Antenna:
	now: datetime
	events: Mapping[int, Item] = field(default_factory=dict)
	titles: Mapping[int, Item] = field(default_factory=dict)
	shows: tuple["Show", ...] = ()
	"""La grille, pour les publications de la grille (https://github.com/dascritch/machincast/issues/303) : du premier
	jour de la semaine en cours au dernier jour publié (https://github.com/dascritch/machincast/issues/760)."""
	days: int = GRID_DAYS
	"""Les jours à venir de la grille publiée, du début du jour (model.Publication.days) : ils disent jusqu'où elle va."""
	week_shows: tuple["Show", ...] | None = None
	"""Les sessions des semaines entières de la grille horaire, du premier jour de la semaine en cours au dernier de celle du
	dernier jour publié (week_shows, https://github.com/dascritch/machincast/issues/760) ; None : celles de shows."""

	def grid(self) -> list["Show"]:
		"""Les émissions et les spéciaux de la grille, du premier jour de la semaine en cours au dernier jour publié, ce qui a déjà
		été diffusé compris (https://github.com/dascritch/machincast/issues/760), dans l'ordre."""
		return list(self.shows)

	def event(self, rank: int = 0) -> Item:
		return self.events.get(rank, EMPTY)

	def hour_grid(self, *fields: str, details: bool = False, link: str = "") -> str:
		"""La grille, en grille horaire, comme l'agenda de l'intranet (machincast.webserver.hour_grid,
		https://github.com/dascritch/machincast/issues/715) : un document HTML autonome, une semaine après l'autre,
		entières, du premier jour de la semaine en cours au dernier de celle du dernier jour publié (days), les jours passés de la
		semaine en cours compris (https://github.com/dascritch/machincast/issues/760) ; sous le nom, la valeur des champs
		de métadonnées donnés, hour_grid("podcast") ; avec details, chaque bloc dit aussi ses heures et sa priorité,
		hour_grid(details=True) (https://github.com/dascritch/machincast/issues/717) ; avec link, le nom d'un champ de
		métadonnées, le bloc d'une session dont ce champ a une adresse http:// ou https:// en est le lien entier,
		hour_grid(link="site") (https://github.com/dascritch/machincast/issues/761)."""
		exported = []
		start, end = weeks_bounds(self.now, self.days)
		first = start.date()
		last = end.date() - timedelta(days=1)
		shows = self.shows
		if self.week_shows is not None:
			shows = self.week_shows
		for show in shows:
			name = show.name
			if show.rerun is not None:
				name += t(" (rerun of {day})").format(day=short_date(show.rerun.date()))
			values = []
			for chosen in fields:
				value = show.metadata.get(chosen, "")
				if value != "":
					values.append(value)
			exported.append(
				hour_grid.Exported(
					show.event,
					name,
					show.priority,
					show.start,
					show.end,
					show.colour,
					metadata=tuple(values),
					link=_link(show, link),
				)
			)
		return hour_grid.document(
			t("Programme schedule"), hour_grid.weeks(exported, first, last, _week_title, details=details), current()
		)

	def title(self, rank: int = 0) -> Item:
		return self.titles.get(rank, EMPTY)


def _link(show: "Show", field: str) -> str:
	"""La valeur du champ de métadonnées de la session qui donne l'adresse de sa page ; vide sans champ."""
	if field == "":
		return ""
	return show.metadata.get(field, "")


def _week_title(first: date) -> str:
	return t("Week of {day}").format(day=short_date(first))


def _hour(day: datetime, hours: int, minutes: int = 0) -> datetime:
	return day.replace(hour=hours, minute=minutes, second=0, microsecond=0)


def _sample_show(
	name: str, priority: Priority, start: datetime, end: datetime, event: int, rerun: datetime | None = None
) -> Show:
	"""Une session d'exemple, à la couleur de sa priorité, quand un plugin en donne une ; rerun, celle d'une
	rediffusion."""
	colour = event_colour(None, str(priority))
	return Show(
		name,
		name,
		name,
		str(priority),
		start,
		end,
		event,
		f"{event}-{start.astimezone(UTC):%Y%m%dT%H%M%SZ}@sample",
		colour,
		_text_colour(colour),
		rerun,
		metadata_fields(),
	)


def _text_colour(colour: str | None) -> str | None:
	if colour is None:
		return None
	return readable_text(colour)


def sample(now: datetime) -> Antenna:
	"""Une antenne d'exemple, autour de l'heure donnée, pour essayer un template sans attendre l'antenne."""
	start = _hour(now, now.hour)
	day = _hour(now, 0)
	return Antenna(
		now=now,
		shows=(
			_sample_show("La matinale", Priority.SHOW, day + timedelta(hours=7), day + timedelta(hours=9), 1),
			_sample_show(
				"Le journal", Priority.SHOW, day + timedelta(hours=12), day + timedelta(hours=12, minutes=15), 2
			),
			_sample_show(
				"Concert", Priority.SPECIAL, day + timedelta(days=1, hours=20), day + timedelta(days=1, hours=22), 3
			),
			_sample_show(
				"La matinale",
				Priority.SHOW,
				day + timedelta(days=1, hours=23),
				day + timedelta(days=2, hours=1),
				1,
				day + timedelta(hours=7),
			),
		),
		events={
			1: Item("Fil de nuit", "Fil de nuit", "Fil de nuit", start=start - timedelta(hours=1), end=start),
			0: Item(
				"La matinale",
				"La matinale",
				"Matinale",
				start=start,
				end=start + timedelta(hours=1),
				metadata=metadata_fields(),
			),
			-1: Item(
				"Le journal",
				"Le journal",
				"Journal",
				start=start + timedelta(hours=1),
				end=start + timedelta(hours=1, minutes=15),
			),
		},
		titles={
			1: Item("Radio – Jingle", artist="Radio", title="Jingle", duration=5.0),
			0: Item(
				"Les Gaufres – Café à minuit",
				artist="Les Gaufres",
				title="Café à minuit",
				start=now,
				end=now + timedelta(seconds=214),
				duration=214.0,
			),
			-1: Item("Rita – Tango", artist="Rita", title="Tango", duration=180.0),
		},
	)


def _moment(value: object) -> datetime | None:
	"""Une heure de la socket d'état : ISO 8601, ou heure murale du poste sans fuseau."""
	if not isinstance(value, str):
		return None
	found = datetime.fromisoformat(value)
	if found.tzinfo is None:
		return found.astimezone()
	return found


def _number(value: object) -> float | None:
	if (isinstance(value, (int, float))) and (not isinstance(value, bool)):
		return float(value)
	return None


def _identifier(value: object) -> int | None:
	if (isinstance(value, int)) and (not isinstance(value, bool)):
		return value
	return None


def _artist_and_title(artist: str | None, title: str | None) -> str | None:
	parts = []
	for part in (artist, title):
		if part:
			parts.append(part)
	if parts == []:
		return None
	return " – ".join(parts)


@dataclass
class _Reader:
	connection: Connection
	metadata: Metadata
	names: dict[int, tuple[str | None, str | None]] = field(default_factory=dict)

	def event(self, identifier: int | None, start: datetime | None = None, end: datetime | None = None) -> Item:
		"""L'événement, sous son nom public, sinon son nom interne."""
		if identifier is None:
			return EMPTY
		if identifier not in self.names:
			with self.connection.transaction():
				row = queries.event_names(self.connection, identifier)
			self.names[identifier] = (None, None)
			if row is not None:
				self.names[identifier] = (text_or_none(row[0]), text_or_none(row[1]))
		internal, public = self.names[identifier]
		return Item((public) or (internal), public, internal, start=start, end=end, metadata=event_metadata(identifier))

	def coming_title(self, sound: Mapping[str, Any]) -> Item:
		"""Un sonore annoncé par la socket d'état, masqué comme la page publique le masquerait."""
		artist = text_or_none(sound.get("artist"))
		title = text_or_none(sound.get("title"))
		references = (
			(_identifier(sound.get("lender_id"))) or (_identifier(sound.get("event_id"))),
			_identifier(sound.get("sequence_id")),
			_identifier(sound.get("bank_id")),
			_identifier(sound.get("sound_id")),
		)
		with self.connection.transaction():
			row = queries.masks(self.connection, references)
		hidings: tuple[bool | None, ...] = (None, None, None, None)
		names: tuple[object, ...] = (None, None, None)
		if row is not None:
			hidings = (row[0], row[1], row[2], row[3])
			names = (row[4], row[5], row[6])
		duration = _number(sound.get("duration"))
		end = _moment(sound.get("estimated_end"))
		start = None
		if (end is not None) and (duration is not None):
			start = end - timedelta(seconds=duration)
		if hides(hidings, default=self.metadata.hide):
			public = (first_public_name(*names)) or (self.metadata.public_text)
			return Item(public, start=start, end=end, duration=duration)
		name = (_artist_and_title(artist, title)) or (first_public_name(*names)) or (self.metadata.public_text)
		return Item(name, artist=artist, title=title, start=start, end=end, duration=duration)


def _titles_from_airplay(reader: _Reader) -> dict[int, Item]:
	"""Le titre en cours, au rang 0, et les passés, de l'airplay, masquage appliqué."""
	titles: dict[int, Item] = {}
	lines = read_plays(reader.connection, PREVIOUS + 1)
	rank = 1
	if (lines != []) and (lines[0].end is None):
		rank = 0
	for line in lines:
		hidden = hides(line.hidings, default=reader.metadata.hide)
		artist, title = line.artist, line.title
		if hidden:
			artist, title = None, None
		duration = None
		if line.duration is not None:
			duration = line.duration.total_seconds()
		titles[rank] = Item(
			public_text(line, reader.metadata),
			artist=artist,
			title=title,
			start=line.start,
			end=line.end,
			duration=duration,
		)
		rank += 1
	return titles


def _past_events(reader: _Reader, current: int | None) -> dict[int, Item]:
	"""Les événements passés, de l'airplay : chaque suite de passages d'un autre événement que celui en cours, du plus
	récent au plus ancien, de son premier passage au début du suivant."""
	with reader.connection.transaction():
		rows = queries.recent_events(reader.connection)
	runs: list[tuple[int | None, datetime, datetime | None]] = []
	for identifier, started in rows:
		known = _identifier(identifier)
		if (runs != []) and (runs[-1][0] == known):
			runs[-1] = (known, started, runs[-1][2])
		else:
			end = None
			if runs != []:
				end = runs[-1][1]
			runs.append((known, started, end))
	events: dict[int, Item] = {}
	rank = 1
	for identifier, start, end in runs:
		if (identifier is not None) and (identifier != current) and (rank <= PREVIOUS):
			events[rank] = reader.event(identifier, start, end)
			rank += 1
	return events


def _current_event(reader: _Reader, state: Mapping[str, Any] | None) -> tuple[int | None, Item]:
	current = None
	if state is not None:
		current = state.get("current")
	if isinstance(current, dict):
		identifier = (_identifier(current.get("lender_id"))) or (_identifier(current.get("event_id")))
		return identifier, reader.event(
			identifier, _moment(current.get("event_start")), _moment(current.get("event_end"))
		)
	with reader.connection.transaction():
		row = queries.ongoing_event(reader.connection)
	if row is None:
		return None, EMPTY
	identifier = _identifier(row[0])
	return identifier, reader.event(identifier)


def build(connection: Connection, state: Mapping[str, Any] | None, metadata: Metadata, now: datetime) -> Antenna:
	"""L'antenne du moment, de la base et du dernier état publié (None s'il n'est pas connu : sans prochain titre ni
	prochain événement, l'événement en cours étant celui du passage en cours)."""
	reader = _Reader(connection, metadata)
	current, current_item = _current_event(reader, state)
	events = _past_events(reader, current)
	events[0] = current_item
	titles = _titles_from_airplay(reader)
	if state is not None:
		following = state.get("next_event")
		if isinstance(following, dict):
			events[-1] = reader.event(
				_identifier(following.get("id")), _moment(following.get("start")), _moment(following.get("end"))
			)
		coming = []
		if isinstance(state.get("next"), dict):
			coming.append(state["next"])
		upcoming = state.get("upcoming")
		if isinstance(upcoming, list):
			coming += upcoming
		rank = -1
		for sound in coming:
			if isinstance(sound, dict):
				titles[rank] = reader.coming_title(sound)
				rank -= 1
	return Antenna(now=now, events=events, titles=titles)


def grid_shows(connection: Connection, now: datetime, days: int = GRID_DAYS) -> tuple[Show, ...]:
	"""Les émissions et les spéciaux de la grille, du premier jour de la semaine en cours, ce qui a déjà été diffusé compris
	(https://github.com/dascritch/machincast/issues/760), au dernier de tant de jours à venir, sans les sessions
	annulées, telles que le calendrier de l'interface les montre (https://github.com/dascritch/machincast/issues/303)."""
	return _shows(connection, weeks_bounds(now, days)[0], grid_end(now, days))


def weeks_bounds(now: datetime, days: int) -> tuple[datetime, datetime]:
	"""Les semaines entières de la grille horaire : du premier jour de la semaine en cours, à son début, au premier jour
	de celle qui suit le dernier jour publié (https://github.com/dascritch/machincast/issues/760) ; lundi ou dimanche,
	selon [grid] first_day (https://github.com/dascritch/machincast/issues/762) ; un jour commence à minuit, ou à
	l'heure de [grid] day_start (https://github.com/dascritch/machincast/issues/817) : à 4 h, à 2 h du matin, on est
	encore la veille."""
	today = first_day.grid_day(now.astimezone())
	last = today + timedelta(days=days - 1)
	start = first_day.opening(first_day.start(today)).astimezone()
	end = first_day.opening(first_day.last(last) + timedelta(days=1)).astimezone()
	return start, end


def week_shows(connection: Connection, now: datetime, days: int = GRID_DAYS) -> tuple[Show, ...]:
	"""Les émissions et les spéciaux des semaines entières de la grille horaire, du premier jour de la semaine en cours au
	dimanche de celle du dernier jour publié, jours passés compris, comme grid_shows
	(https://github.com/dascritch/machincast/issues/760)."""
	start, end = weeks_bounds(now, days)
	return _shows(connection, start, end)


def _shows(connection: Connection, start: datetime, end: datetime) -> tuple[Show, ...]:
	"""Les émissions et les spéciaux de la grille qui touchent la période [start, end[ : ceux qui commencent avant end,
	et finissent après start ; plan remonte des jours avant start, pour une occurrence qui la toucherait encore."""
	with connection.transaction():
		planned = plan(current_grid(connection).grid(), start, end, first_day.day_start())
	names: dict[int, tuple[str | None, str | None]] = {}
	found = []
	for session in planned:
		event = session.occurrence.event
		begins_at = session.occurrence.start
		if (
			(event.priority in PUBLISHED)
			and (not session.skipped)
			and (begins_at is not None)
			and (begins_at.astimezone() < end)
			and (session.end.astimezone() > start)
		):
			if event.id not in names:
				with connection.transaction():
					row = queries.event_names(connection, event.id)
				names[event.id] = (None, None)
				if row is not None:
					names[event.id] = (text_or_none(row[0]), text_or_none(row[1]))
			internal, public = names[event.id]
			begins = begins_at.astimezone()
			colour = event_colour(event.id, str(event.priority))
			rerun = None
			replayed = event.replaying
			if (replayed is not None) and (replayed.start is not None):
				rerun = replayed.start.astimezone()
			found.append(
				Show(
					name=(public) or (internal) or (event.name),
					public_name=public,
					internal_name=(internal) or (event.name),
					priority=str(event.priority),
					start=begins,
					end=session.end.astimezone(),
					event=event.id,
					uid=f"{event.id}-{begins.astimezone(UTC):%Y%m%dT%H%M%SZ}@machincast",
					colour=colour,
					text_colour=_text_colour(colour),
					rerun=rerun,
					metadata=event_metadata(event.id),
				)
			)
	found.sort(key=_show_order)
	return tuple(found)


def grid_end(now: datetime, days: int) -> datetime:
	"""La fin de la grille publiée : le début d'un jour, tant de jours après celui du jour en cours, à minuit ou à
	l'heure de [grid] day_start (https://github.com/dascritch/machincast/issues/817)."""
	return first_day.opening(first_day.grid_day(now.astimezone()) + timedelta(days=days)).astimezone()


def within(shows: tuple[Show, ...], now: datetime, days: int, *, reruns: bool = True) -> tuple[Show, ...]:
	"""Les sessions de la grille qui commencent avant la fin de ces jours à venir ; sans reruns, aucune n'est signalée
	comme une rediffusion (https://github.com/dascritch/machincast/issues/664)."""
	return _before(shows, grid_end(now, days), reruns=reruns)


def weeks_within(
	shows: tuple[Show, ...] | None, now: datetime, days: int, *, reruns: bool = True
) -> tuple[Show, ...] | None:
	"""Les sessions des semaines entières de la grille horaire d'une publication de tant de jours, comme within
	(https://github.com/dascritch/machincast/issues/760) ; None sans elles."""
	if shows is None:
		return None
	return _before(shows, weeks_bounds(now, days)[1], reruns=reruns)


def _before(shows: tuple[Show, ...], end: datetime, *, reruns: bool) -> tuple[Show, ...]:
	found = []
	for show in shows:
		if show.start < end:
			kept = show
			if not reruns:
				kept = replace(show, rerun=None)
			found.append(kept)
	return tuple(found)


def _show_order(show: Show) -> tuple[datetime, str]:
	return show.start, show.name

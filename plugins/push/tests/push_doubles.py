"""La grille, l'airplay et les réglages d'un scénario du plugin « push »
(https://github.com/dascritch/machincast/issues/916) : en mémoire, c'est aussi la doublure du port
(machincast_push.push_repository) ; en base, les mêmes préparations et relectures, en SQL."""

import json
from collections.abc import Collection, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol

import psycopg
from machincast_push import model
from machincast_push.model import Destination, Lines, Publication
from machincast_push.push_repository import MOST_INCIDENTS, LogEntry, Masks, PushRepository, References
from tests.doubles.grid import InMemoryGrid

from machincast import plugins
from machincast.player.outputs import Line
from machincast.plugins.repository import Unreachable
from machincast.shared import parameters
from machincast.shared.grid import DAYS, Event, substitutions_of
from machincast.shared.log_ends import ENDS
from machincast.shared.parameters import MissingSecretKey, Parameter, WrongSecretKey, merged
from machincast.shared.public_text import fixed_name
from machincast.shared.queries import SOUNDS_FORMAT_PARAMETER

MINUTE = timedelta(minutes=1)
FIRST_SAVE = datetime(2026, 12, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Play:
	"""Un passage à préparer, d'une minute s'il est terminé."""

	start: datetime
	title: str = "Café à minuit"
	artist: str = "Les Gaufres"
	references: References = field(default_factory=References)
	lender: int | None = None
	"""L'événement qui lui prête son nom."""
	ended: bool = True


class Scene(Protocol):
	"""Ce qu'un scénario prépare et relit, en mémoire ou en base."""

	def add_event(self, event: Event, public_name: str | None = None, *, hides: bool | None = None) -> int: ...

	def add_origin(self, kind: str, name: str, public_name: str | None = None, *, hides: bool | None = None) -> int:
		"""Une séquence (« sequences ») ou une banque (« banks »)."""
		...

	def add_sound(self, artist: str, title: str, *, hides: bool | None = None) -> int: ...

	def add_play(self, play: Play) -> None:
		"""Un passage de plus, après les autres ; en cours, il ne l'est plus au suivant."""
		...

	def skip(self, event: int, day: date) -> None: ...

	def store(self, parameter: Parameter, key: str | None) -> None:
		"""Un paramètre tel quel, comme un déploiement l'écrirait."""
		...

	def parameters(self, scope: str, key: str | None) -> dict[str, Parameter]: ...

	def add_log(self, level: str, kind: str, message: str, at: datetime) -> int:
		"""Une ligne de plus au log."""
		...

	def noted(self) -> list[tuple[str, str]]:
		"""Le genre et le message de chaque incident du log."""
		...


@dataclass(frozen=True)
class _Named:
	name: str
	public_name: str | None
	hides: bool | None


@dataclass(frozen=True)
class _Stored:
	public: str
	secret: Mapping[str, Any] = field(default_factory=dict)
	key: str | None = None
	saved: datetime | None = None


def _kept(secrets: Mapping[str, Any]) -> dict[str, Any]:
	"""Ces secrets, vrai à la place de chaque valeur."""
	found: dict[str, Any] = {}
	for name, value in secrets.items():
		found[name] = True
		if isinstance(value, dict):
			found[name] = dict.fromkeys(value, True)
	return found


class InMemoryPush:
	"""Des événements, des passages et des paramètres. Les plugins chargés dans le scénario, comme les rediffusions,
	répondent comme pour la vraie grille."""

	def __init__(self) -> None:
		self._events: dict[int, Event] = {}
		self._named: dict[str, dict[int, _Named]] = {"events": {}, "sequences": {}, "banks": {}, "sounds": {}}
		self._plays: list[Play] = []
		self._stored: dict[tuple[str, str], _Stored] = {}
		self._log: list[LogEntry] = []
		self._told: dict[tuple[str, str], int] = {}
		self.reachable = True
		self._saves = 0
		self.decrypted: list[str] = []
		"""Les destinations dont les secrets ont été demandés."""

	@contextmanager
	def opened(self) -> Iterator[PushRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self

	# ─── Ce que prépare et relit un scénario ───────────────

	def _add(self, kind: str, named: _Named) -> int:
		identifier = len(self._named[kind]) + 1
		self._named[kind][identifier] = named
		return identifier

	def add_event(self, event: Event, public_name: str | None = None, *, hides: bool | None = None) -> int:
		identifier = self._add("events", _Named(event.name, public_name, hides))
		self._events[identifier] = replace(event, id=identifier)
		return identifier

	def add_origin(self, kind: str, name: str, public_name: str | None = None, *, hides: bool | None = None) -> int:
		return self._add(kind, _Named(name, public_name, hides))

	def add_sound(self, artist: str, title: str, *, hides: bool | None = None) -> int:
		return self._add("sounds", _Named(f"{artist} – {title}", None, hides))

	def add_play(self, play: Play) -> None:
		self._plays = [replace(older, ended=True) for older in self._plays] + [play]

	def skip(self, event: int, day: date) -> None:
		found = self._events[event]
		self._events[event] = replace(found, skipped_list=found.skipped_list | {day})

	def store(self, parameter: Parameter, key: str | None) -> None:
		stored = _Stored(json.dumps(parameter.public), parameter.secret, key, self._next())
		self._stored[(parameter.scope, parameter.name)] = stored

	def _next(self) -> datetime:
		"""L'heure d'un enregistrement, une seconde après le précédent."""
		self._saves += 1
		return FIRST_SAVE + timedelta(seconds=self._saves)

	def parameters(self, scope: str, key: str | None) -> dict[str, Parameter]:
		found = {}
		for (stored_scope, name), stored in sorted(self._stored.items()):
			if stored_scope == scope:
				if (key is not None) and (stored.secret != {}) and (key != stored.key):
					raise WrongSecretKey(scope)
				secret = dict(stored.secret)
				if key is None:
					secret = {}
				found[name] = Parameter(
					scope, name, json.loads(stored.public), secret, stored.secret != {}, stored.saved
				)
		return found

	def add_log(self, level: str, kind: str, message: str, at: datetime) -> int:
		self._log.append(LogEntry(len(self._log) + 1, at, level, kind, message))
		return len(self._log)

	def noted(self) -> list[tuple[str, str]]:
		return [(entry.kind, entry.message) for entry in self._log if entry.level == "incident"]

	# ─── Le port ───────────────────────────────────────────

	def grid(self) -> list[Event]:
		return InMemoryGrid(list(self._events.values()), substitutions_of(plugins.active().points)).grid()

	def event_names(self, identifiers: Collection[int]) -> Mapping[int, tuple[str, str | None]]:
		found = {}
		for identifier, event in self._named["events"].items():
			if identifier in identifiers:
				found[identifier] = (event.name, fixed_name(event.public_name))
		return found

	def _of(self, kind: str, identifier: int | None) -> _Named:
		return self._named[kind].get((identifier) or (0), _Named("", None, None))

	def _sounds_format(self) -> str | None:
		scope, name = SOUNDS_FORMAT_PARAMETER
		stored = self.parameters(scope, None).get(name)
		if stored is None:
			return None
		return str(stored.public["format"])

	def masks(self, references: References) -> Masks:
		event, sequence = self._of("events", references.event), self._of("sequences", references.sequence)
		bank, sound = self._of("banks", references.bank), self._of("sounds", references.sound)
		return Masks(
			(event.hides, sequence.hides, bank.hides, sound.hides),
			(event.public_name, sequence.public_name, bank.public_name, self._sounds_format()),
		)

	def _latest(self) -> list[Play]:
		return sorted(self._plays, key=lambda play: play.start, reverse=True)

	def plays(self, count: int) -> list[Line]:
		found = []
		for play in self._latest()[:count]:
			references = replace(play.references, event=(play.lender) or (play.references.event))
			masks = self.masks(references)
			end, duration, without_incident = None, None, None
			if play.ended:
				end, duration, without_incident = play.start + MINUTE, MINUTE, True
			found.append(
				Line(
					start=play.start,
					end=end,
					duration=duration,
					without_incident=without_incident,
					artist=play.artist,
					title=play.title,
					location=f"/srv/{play.title}.flac",
					event=(self._of("events", references.event).name) or (None),
					public_names=masks.names,
					sequence=(self._of("sequences", references.sequence).name) or (None),
					bank=(self._of("banks", references.bank).name) or (None),
					hidings=masks.hidings,
				)
			)
		return found

	def recent_events(self) -> list[tuple[int | None, datetime]]:
		return [((play.lender) or (play.references.event), play.start) for play in self._latest()]

	def ongoing_event(self) -> int | None:
		for play in self._latest():
			if not play.ended:
				return (play.lender) or (play.references.event)
		return None

	def incidents(self, lines: Lines, after: int, since: datetime, until: datetime) -> list[LogEntry]:
		found = []
		for entry in self._log:
			wanted = {True: lines.ends, False: entry.level in lines.levels}[entry.kind in ENDS]
			if (wanted) and (entry.identifier > after) and (since <= entry.at <= until):
				found.append(entry)
		return found[:MOST_INCIDENTS]

	def last_logged(self) -> int:
		return len(self._log)

	def told(self, publication: str, destination: str) -> int | None:
		return self._told.get((publication, destination))

	def tell(self, publication: str, destination: str, last: int) -> None:
		self._told[publication, destination] = last

	def destinations(self) -> dict[str, Destination]:
		found = self.parameters(model.DESTINATIONS, None)
		return {name: model.destination_from(parameter) for name, parameter in found.items()}

	def destination(self, name: str, key: str | None) -> Destination | None:
		self.decrypted.append(name)
		found = self.parameters(model.DESTINATIONS, key).get(name)
		if found is None:
			return None
		return model.destination_from(found)

	def kept_secrets(self, key: str | None) -> Mapping[str, Mapping[str, Any]]:
		if key is None:
			return {}
		return {
			name: _kept(parameter.secret)
			for name, parameter in self.parameters(model.DESTINATIONS, key).items()
			if parameter.has_secret
		}

	def publications(self) -> dict[str, Publication]:
		found = self.parameters(model.PUBLICATIONS, None)
		return {name: model.publication_from(parameter) for name, parameter in found.items()}

	def save_destination(self, destination: Destination, secret_changes: Mapping[str, Any], key: str | None) -> None:
		identity = (model.DESTINATIONS, destination.name)
		kept = self._stored.get(identity, _Stored(""))
		if key is None:
			if any(value is not None for value in secret_changes.values()):
				raise MissingSecretKey
			key = kept.key
		elif (kept.secret != {}) and (kept.key != key):
			raise WrongSecretKey(model.DESTINATIONS)
		else:
			kept = replace(kept, secret=merged(kept.secret, secret_changes))
		public = json.dumps(model.destination_public(destination))
		self._stored[identity] = replace(kept, public=public, key=key, saved=self._next())

	def delete_destination(self, name: str) -> None:
		self._stored.pop((model.DESTINATIONS, name), None)

	def save_publication(self, publication: Publication) -> None:
		if self.publications().get(publication.name, publication).trigger != publication.trigger:
			self._forget(publication.name)
		public = json.dumps(model.publication_public(publication))
		self._stored[(model.PUBLICATIONS, publication.name)] = _Stored(public)

	def delete_publication(self, name: str) -> None:
		self._stored.pop((model.PUBLICATIONS, name), None)
		self._forget(name)

	def _forget(self, name: str) -> None:
		self._told = {key: last for key, last in self._told.items() if key[0] != name}

	def note_incident(self, kind: str, message: str, instant: datetime) -> None:
		self.add_log("incident", kind, message, instant)


class Base:
	"""Les mêmes préparations et relectures, dans une base PostgreSQL."""

	def __init__(self, connection: psycopg.Connection[Any]) -> None:
		self.connection = connection

	def _created(self, query: str, values: tuple[object, ...]) -> int:
		found = self.connection.execute(query, values).fetchone()
		assert found is not None
		return int(found[0])

	def add_event(self, event: Event, public_name: str | None = None, *, hides: bool | None = None) -> int:
		return self._created(
			"INSERT INTO events (internal_name, public_name, priority, starts_at, ends_at, recurrence_days, hide_metadata)"
			" VALUES (%s, %s, %s, %s, %s, %s::weekday[], %s) RETURNING id",
			(
				event.name,
				public_name,
				str(event.priority),
				event.start,
				event.end,
				[DAYS[day] for day in event.days],
				hides,
			),
		)

	def add_origin(self, kind: str, name: str, public_name: str | None = None, *, hides: bool | None = None) -> int:
		query = {
			"sequences": "INSERT INTO sequences (internal_name, public_name, hide_metadata) VALUES (%s, %s, %s) RETURNING id",
			"banks": "INSERT INTO banks (internal_name, public_name, hide_metadata, mode) VALUES (%s, %s, %s, 'sequential')"
			" RETURNING id",
		}[kind]
		return self._created(query, (name, public_name, hides))

	def add_sound(self, artist: str, title: str, *, hides: bool | None = None) -> int:
		return self._created(
			"INSERT INTO sounds (type, location, artist, title, hide_metadata) VALUES ('file', %s, %s, %s, %s)"
			" RETURNING id",
			(f"/srv/{title}.flac", artist, title, hides),
		)

	def add_play(self, play: Play) -> None:
		self._end_plays()
		of = play.references
		self.connection.execute(
			"INSERT INTO airplay (play_id, started_at, sound_id, event_id, sequence_id, bank_id, lender_event_id, artist,"
			" title, location) VALUES (gen_random_uuid(), %s, %s, %s, %s, %s, %s, %s, %s, %s)",
			(
				play.start,
				of.sound,
				of.event,
				of.sequence,
				of.bank,
				play.lender,
				play.artist,
				play.title,
				f"/srv/{play.title}.flac",
			),
		)
		if play.ended:
			self._end_plays()

	def _end_plays(self) -> None:
		self.connection.execute(
			"UPDATE airplay SET ended_at = started_at + interval '1 minute', played_duration = interval '1 minute',"
			" without_incident = true WHERE ended_at IS NULL"
		)

	def skip(self, event: int, day: date) -> None:
		self.connection.execute("INSERT INTO event_skips (event_id, day) VALUES (%s, %s)", (event, day))

	def store(self, parameter: Parameter, key: str | None) -> None:
		identity = (parameter.scope, parameter.name)
		parameters.write(self.connection, identity, parameter.public, parameter.secret, key)

	def parameters(self, scope: str, key: str | None) -> dict[str, Parameter]:
		return {found.name: found for found in parameters.read_scope(self.connection, scope, key)}

	def add_log(self, level: str, kind: str, message: str, at: datetime) -> int:
		return self._created(
			"INSERT INTO log (level, kind, message, logged_at) VALUES (%s, %s, %s, %s) RETURNING id",
			(level, kind, message, at),
		)

	def noted(self) -> list[tuple[str, str]]:
		return self.connection.execute("SELECT kind, message FROM log WHERE level = 'incident' ORDER BY id").fetchall()

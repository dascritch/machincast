"""Les feeds et les événements d'un scénario de l'imprévu vers un feed
(https://github.com/dascritch/machincast/issues/910) : en mémoire, c'est aussi la doublure du port
(machincast_breaking_feed.breakings_repository) ; en base, les mêmes préparations et relectures, en SQL."""

import json
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Any, Protocol

import psycopg
from machincast_breaking_feed.breaking import KEY, Breaking, Feed
from machincast_breaking_feed.breakings_repository import BreakingsRepository

from machincast.plugins.repository import Unreachable
from machincast.shared.grid import NEVER, Event, Priority


@dataclass(frozen=True)
class Stored:
	"""Un événement, tel que le relit un scénario."""

	id: int
	name: str
	public_name: str | None
	priority: str
	start: datetime | None
	end: datetime | None
	titles: tuple[str, ...]
	"""Sa liste, par les titres de ses sonores."""
	properties: Mapping[str, Any]
	deleted: bool = False


@dataclass(frozen=True)
class Stream:
	id: int
	title: str
	feed: int
	state: str = "active"
	deleted: bool = False


class Scene(Protocol):
	"""Ce qu'un scénario prépare et relit, en mémoire ou en base."""

	def add_event(self, event: Stored) -> int: ...

	def add_feed(self, feed: Feed) -> int: ...

	def add_stream(self, stream: Stream) -> int: ...

	def events(self) -> list[Stored]: ...

	def streams(self) -> list[Stream]: ...


class InMemoryBreakings:
	"""Des feeds, des streams et des événements, par identifiant."""

	def __init__(self) -> None:
		self._feeds: dict[int, Feed] = {}
		self._streams: dict[int, Stream] = {}
		self._events: dict[int, Stored] = {}
		self.reachable = True

	@contextmanager
	def opened(self) -> Iterator[BreakingsRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self

	# ─── Ce que prépare et relit un scénario ───────────────

	def add_event(self, event: Stored) -> int:
		identifier = len(self._events) + 1
		self._events[identifier] = replace(event, id=identifier)
		return identifier

	def add_feed(self, feed: Feed) -> int:
		identifier = len(self._feeds) + 1
		self._feeds[identifier] = replace(feed, id=identifier)
		return identifier

	def change_feed(self, feed: Feed) -> None:
		self._feeds[feed.id] = feed

	def clear_feeds(self) -> None:
		self._feeds.clear()
		self._streams.clear()

	def add_stream(self, stream: Stream) -> int:
		identifier = len(self._streams) + 1
		self._streams[identifier] = replace(stream, id=identifier)
		return identifier

	def delete_event(self, name: str) -> None:
		for event in self.events():
			if event.name == name:
				self._events[event.id] = replace(event, deleted=True)

	def events(self) -> list[Stored]:
		return list(self._events.values())

	def streams(self) -> list[Stream]:
		return list(self._streams.values())

	# ─── Le port ───────────────────────────────────────────

	def feeds(self) -> list[Feed]:
		return sorted(self._feeds.values(), key=lambda feed: (feed.name, feed.id))

	def grid(self) -> list[Event]:
		found = []
		for event in self.events():
			if not event.deleted:
				found.append(
					Event(
						event.id,
						event.name,
						Priority(event.priority),
						event.start,
						event.end,
						frozenset(),
						NEVER,
						properties=event.properties,
					)
				)
		return found

	def stream_of(self, feed: Feed) -> int:
		for stream in self.streams():
			if (stream.feed == feed.id) and (stream.state == "active") and (not stream.deleted):
				return stream.id
		return self.add_stream(Stream(0, feed.name, feed.id))

	def name_taken(self, name: str) -> bool:
		return any((event.name == name) and (not event.deleted) for event in self.events())

	def create(self, breaking: Breaking) -> None:
		title = self._streams[self.stream_of(breaking.feed)].title
		properties = {KEY: {"feed": breaking.feed.id}}
		self.add_event(
			Stored(
				0, breaking.name, breaking.public_name, "breaking", breaking.start, breaking.end, (title,), properties
			)
		)

	def mark_deleted(self, event: int) -> None:
		found = self._events.get(event)
		if (found is not None) and (found.priority == "breaking") and (KEY in found.properties):
			self._events[event] = replace(found, deleted=True)


class Base:
	"""Les mêmes préparations et relectures, dans une base PostgreSQL."""

	def __init__(self, connection: psycopg.Connection[Any]) -> None:
		self.connection = connection

	def _created(self, query: str, values: tuple[object, ...]) -> int:
		found = self.connection.execute(query, values).fetchone()
		assert found is not None
		return int(found[0])

	def add_event(self, event: Stored) -> int:
		return self._created(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at, properties)"
			" VALUES (%s, %s, %s, %s, %s::jsonb) RETURNING id",
			(event.name, event.priority, event.start, event.end, json.dumps(event.properties)),
		)

	def add_feed(self, feed: Feed) -> int:
		return self._created(
			"INSERT INTO feeds (name, url, buffer_duration) VALUES (%s, %s, make_interval(secs => %s)) RETURNING id",
			(feed.name, feed.address, feed.buffer),
		)

	def add_stream(self, stream: Stream) -> int:
		return self._created(
			"INSERT INTO sounds (type, title, feed_id, state, deleted_at)"
			" VALUES ('stream', %s, %s, %s, CASE WHEN %s THEN now() END) RETURNING id",
			(stream.title, stream.feed, stream.state, stream.deleted),
		)

	def events(self) -> list[Stored]:
		found = []
		for *columns, titles, properties, deleted in self.connection.execute(
			"SELECT e.id, e.internal_name, e.public_name, e.priority::text, e.starts_at, e.ends_at,"
			" ARRAY(SELECT s.title FROM event_items i JOIN sounds s ON s.id = i.sound_id"
			" WHERE i.event_id = e.id ORDER BY i.position), e.properties, e.deleted_at IS NOT NULL"
			" FROM events e ORDER BY e.id"
		).fetchall():
			found.append(Stored(*columns, tuple(titles), properties, deleted))
		return found

	def streams(self) -> list[Stream]:
		found = []
		for columns in self.connection.execute(
			"SELECT id, title, feed_id, state::text, deleted_at IS NOT NULL FROM sounds WHERE type = 'stream' ORDER BY id"
		).fetchall():
			found.append(Stream(*columns))
		return found

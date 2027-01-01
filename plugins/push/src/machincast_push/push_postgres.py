"""Adaptateur PostgreSQL des ports du plugin « push » (https://github.com/dascritch/machincast/issues/916), au rôle de
Machin cast ou de l'interface. Les destinations et les publications sont des
paramètres du cœur (machincast.shared.parameters), les secrets chiffrés par PostgreSQL."""

from collections.abc import Collection, Mapping
from datetime import datetime
from typing import Any

import psycopg

from machincast.player.outputs import Line, read_plays
from machincast.player.saving import record
from machincast.shared import parameters
from machincast.shared.grid import Event
from machincast.shared.grid_postgres import current_grid
from machincast.shared.log_ends import ENDS
from machincast.shared.public_text import fixed_name
from machincast.shared.queries import SOUNDS_FORMAT
from machincast_push import model
from machincast_push.model import Destination, Lines, Publication
from machincast_push.push_repository import MOST_INCIDENTS, LogEntry, Masks, References

Connection = psycopg.Connection[Any]

RECENT_PLAYS = 200
"""Les derniers passages lus pour retrouver les événements passés."""


class PostgresPush:
	"""Le dépôt sur une connexion ouverte, dans la transaction de celui qui l'ouvre."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	# ─── L'antenne et la grille ────────────────────────────

	def grid(self) -> list[Event]:
		return current_grid(self._connection).grid()

	def event_names(self, identifiers: Collection[int]) -> Mapping[int, tuple[str, str | None]]:
		found = {}
		for identifier, internal, public in self._connection.execute(
			"SELECT id, internal_name, public_name FROM events WHERE id = ANY(%s)", (list(identifiers),)
		).fetchall():
			found[int(identifier)] = (str(internal), fixed_name(public))
		return found

	def masks(self, references: References) -> Masks:
		event, sequence, bank, sound = references.event, references.sequence, references.bank, references.sound
		found = self._connection.execute(
			"SELECT (SELECT hide_metadata FROM events WHERE id = %s), (SELECT hide_metadata FROM sequences WHERE id = %s),"
			" (SELECT hide_metadata FROM banks WHERE id = %s), (SELECT hide_metadata FROM sounds WHERE id = %s),"
			" (SELECT public_name FROM events WHERE id = %s), (SELECT public_name FROM sequences WHERE id = %s),"
			f" (SELECT public_name FROM banks WHERE id = %s), {SOUNDS_FORMAT}",
			(event, sequence, bank, sound, event, sequence, bank),
		).fetchone()
		assert found is not None
		return Masks(found[:4], found[4:])

	def plays(self, count: int) -> list[Line]:
		return read_plays(self._connection, count)

	def recent_events(self) -> list[tuple[int | None, datetime]]:
		return self._connection.execute(
			"SELECT COALESCE(lender_event_id, event_id), started_at FROM airplay ORDER BY started_at DESC, id DESC LIMIT %s",
			(RECENT_PLAYS,),
		).fetchall()

	def ongoing_event(self) -> int | None:
		found = self._connection.execute(
			"SELECT COALESCE(lender_event_id, event_id) FROM airplay WHERE ended_at IS NULL"
			" ORDER BY started_at DESC, id DESC LIMIT 1"
		).fetchone()
		if found is None:
			return None
		event: int | None = found[0]
		return event

	def incidents(self, lines: Lines, after: int, since: datetime, until: datetime) -> list[LogEntry]:
		found = self._connection.execute(
			"SELECT id, logged_at, level::text, kind, message FROM log"
			" WHERE CASE WHEN kind = ANY(%s) THEN %s ELSE level = ANY(%s::log_level[]) END AND id > %s"
			" AND logged_at BETWEEN %s AND %s ORDER BY id LIMIT %s",
			(list(ENDS), lines.ends, list(lines.levels), after, since, until, MOST_INCIDENTS),
		).fetchall()
		return [LogEntry(*line) for line in found]

	# ─── Les destinations et les publications ──────────────

	def destinations(self) -> dict[str, Destination]:
		found = parameters.read_scope(self._connection, model.DESTINATIONS, None)
		return {parameter.name: model.destination_from(parameter) for parameter in found}

	def destination(self, name: str, key: str | None) -> Destination | None:
		found = parameters.read(self._connection, model.DESTINATIONS, name, key)
		if found is None:
			return None
		return model.destination_from(found)

	def kept_secrets(self, key: str | None) -> Mapping[str, Mapping[str, Any]]:
		return parameters.kept(self._connection, model.DESTINATIONS, key)

	def publications(self) -> dict[str, Publication]:
		found = parameters.read_scope(self._connection, model.PUBLICATIONS, None)
		return {parameter.name: model.publication_from(parameter) for parameter in found}

	def save_destination(self, destination: Destination, secret_changes: Mapping[str, Any], key: str | None) -> None:
		identity = (model.DESTINATIONS, destination.name)
		parameters.write(self._connection, identity, model.destination_public(destination), secret_changes, key)

	def delete_destination(self, name: str) -> None:
		parameters.delete(self._connection, model.DESTINATIONS, name)

	def save_publication(self, publication: Publication) -> None:
		identity = (model.PUBLICATIONS, publication.name)
		if self.publications().get(publication.name, publication).trigger != publication.trigger:
			self._forget(publication.name)
		parameters.write(self._connection, identity, model.publication_public(publication), {}, None)

	def delete_publication(self, name: str) -> None:
		parameters.delete(self._connection, model.PUBLICATIONS, name)
		self._forget(name)

	def _forget(self, name: str) -> None:
		for told in parameters.read_scope(self._connection, model.TOLD + name, None):
			parameters.delete(self._connection, model.TOLD + name, told.name)

	def note_incident(self, kind: str, message: str, instant: datetime) -> None:
		record(self._connection, "incident", kind, message, instant)

	def last_logged(self) -> int:
		found = self._connection.execute("SELECT COALESCE(max(id), 0) FROM log").fetchone()
		assert found is not None
		return int(found[0])

	def told(self, publication: str, destination: str) -> int | None:
		found = parameters.read(self._connection, model.TOLD + publication, destination, None)
		if found is None:
			return None
		return int(found.public["last"])

	def tell(self, publication: str, destination: str, last: int) -> None:
		parameters.write(self._connection, (model.TOLD + publication, destination), {"last": last}, {}, None)

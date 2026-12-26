"""Adaptateur PostgreSQL du port de l'audit des rotations (https://github.com/dascritch/machincast/issues/918).

Il ne fait que lire les événements, leurs listes, les séquences, les banques et les sonores. Les rotations visées et
l'événement choisi sont des paramètres de la table parameters du cœur (machincast.shared.parameters) : un par banque
surveillée, de portée SCOPE, nommé « bank-<identifiant> », avec l'intervalle visé et sa marge, en heures ; et l'événement,
de portée SETTINGS, nommé EVENT. Le plugin n'a ni table ni colonne à lui.
"""

from typing import Any

import psycopg

from machincast.shared import parameters
from machincast_rotation_audit.estimate import Bank, Event, PlayList, Slot, Target

Connection = psycopg.Connection[Any]
SCOPE = "rotation_audit"
SETTINGS = "rotation_audit_settings"
EVENT = "event"
PREFIX = "bank-"
PLAYABLE = (
	"s.state = 'active' AND s.deleted_at IS NULL AND (s.broadcast_start IS NULL OR s.broadcast_start <= now())"
	" AND (s.broadcast_end IS NULL OR s.broadcast_end > now())"
)


def _hours(value: object) -> float | None:
	if (isinstance(value, bool)) or (not isinstance(value, (int, float))) or (value < 0):
		return None
	return float(value)


class PostgresRotations:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, par exemple."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def events(self) -> list[Event]:
		found = self._connection.execute(
			"SELECT e.id, e.internal_name FROM events e WHERE e.deleted_at IS NULL"
			" AND EXISTS (SELECT 1 FROM event_items i WHERE i.event_id = e.id)"
			" ORDER BY e.priority <> 'background_programming', e.internal_name, e.id"
		).fetchall()
		return [Event(int(identifier), str(name)) for identifier, name in found]

	def chosen(self) -> int | None:
		found = parameters.read(self._connection, SETTINGS, EVENT, None)
		if found is None:
			return None
		event = found.public.get("event")
		if not isinstance(event, int):
			return None
		return event

	def play_list(self, event: int) -> PlayList:
		"""Une séquence supprimée ne fournit rien, un sonore qui ne peut pas passer non plus."""
		items = self._connection.execute(
			"SELECT i.bank_id, extract(epoch FROM s.duration)::float FROM unfolded_items i"
			" LEFT JOIN sequences q ON q.id = i.sequence_id"
			f" LEFT JOIN sounds s ON s.id = i.sound_id AND {PLAYABLE}"
			" WHERE i.event_id = %s AND q.deleted_at IS NULL AND num_nonnulls(i.bank_id, s.id) = 1"
			" ORDER BY i.position, i.sequence_position",
			(event,),
		).fetchall()
		banks = self._banks([bank for bank, _duration in items if bank is not None])
		durations = {bank.identifier: bank.duration for bank in banks}
		slots = [Slot(bank, durations.get(bank, duration)) for bank, duration in items]
		return PlayList(slots, banks)

	def _banks(self, identifiers: list[int]) -> list[Bank]:
		"""Les banques non supprimées, dans l'ordre des noms."""
		found = self._connection.execute(
			"SELECT b.id, b.internal_name, count(s.id), extract(epoch FROM avg(s.duration))::float FROM banks b"
			" LEFT JOIN bank_sounds bs ON bs.bank_id = b.id"
			f" LEFT JOIN sounds s ON s.id = bs.sound_id AND {PLAYABLE}"
			" WHERE b.id = ANY(%s) AND b.deleted_at IS NULL GROUP BY b.id ORDER BY b.internal_name, b.id",
			(identifiers,),
		).fetchall()
		return [Bank(int(identifier), str(name), int(titles), duration) for identifier, name, titles, duration in found]

	def targets(self) -> dict[int, Target]:
		"""Un paramètre mal formé, qu'un déploiement a pu écrire, est ignoré."""
		found = {}
		for parameter in parameters.read_scope(self._connection, SCOPE, None):
			identifier = parameter.name.removeprefix(PREFIX)
			interval = _hours(parameter.public.get("interval"))
			margin = _hours(parameter.public.get("margin"))
			if (identifier.isdigit()) and (interval is not None) and (margin is not None):
				found[int(identifier)] = Target(interval, margin)
		return found

	def save(self, event: int | None, targets: dict[int, Target | None]) -> None:
		if event is not None:
			parameters.write(self._connection, (SETTINGS, EVENT), {"event": event}, {}, None)
		for bank, target in targets.items():
			self._save_target(f"{PREFIX}{bank}", target)

	def _save_target(self, name: str, target: Target | None) -> None:
		if target is None:
			parameters.delete(self._connection, SCOPE, name)
			return
		public = {"interval": target.interval, "margin": target.margin}
		parameters.write(self._connection, (SCOPE, name), public, {}, None)

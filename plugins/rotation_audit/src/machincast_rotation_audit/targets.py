"""Les rotations visées, et l'événement estimé (https://github.com/dascritch/machincast/issues/433).

Ce sont des paramètres de la table parameters du cœur (machincast.shared.parameters) : un par banque surveillée, de
portée SCOPE, nommé « bank-<identifiant> », avec l'intervalle visé entre deux passages d'un même titre et sa marge, en
heures ; et l'événement estimé, de portée SETTINGS, nommé EVENT. Sans lui, ou s'il n'a plus de liste, c'est le premier
fil antenne. Le plugin n'a ni table ni colonne à lui.
"""

from datetime import UTC, datetime

from machincast.shared import parameters
from machincast_rotation_audit import queries
from machincast_rotation_audit.estimate import Bank, Rotation, Slot, Target, rotations
from machincast_rotation_audit.queries import Connection

SCOPE = "rotation_audit"
SETTINGS = "rotation_audit_settings"
EVENT = "event"
PREFIX = "bank-"


def _name(bank: int) -> str:
	return f"{PREFIX}{bank}"


def _hours(value: object) -> float | None:
	if (isinstance(value, bool)) or (not isinstance(value, (int, float))) or (value < 0):
		return None
	return float(value)


def read_targets(connection: Connection) -> dict[int, Target]:
	"""Les rotations visées, par banque ; un paramètre mal formé est ignoré."""
	found = {}
	for parameter in parameters.read_scope(connection, SCOPE, None):
		identifier = parameter.name.removeprefix(PREFIX)
		interval = _hours(parameter.public.get("interval"))
		margin = _hours(parameter.public.get("margin"))
		if (identifier.isdigit()) and (interval is not None) and (margin is not None):
			found[int(identifier)] = Target(interval, margin)
	return found


def write_target(connection: Connection, bank: int, target: Target | None) -> None:
	"""La rotation visée de la banque ; None, elle n'est plus surveillée."""
	if target is None:
		parameters.delete(connection, SCOPE, _name(bank))
		return
	parameters.write(connection, (SCOPE, _name(bank)), {"interval": target.interval, "margin": target.margin}, {}, None)


def write_event(connection: Connection, event: int) -> None:
	parameters.write(connection, (SETTINGS, EVENT), {"event": event}, {}, None)


def events(connection: Connection) -> list[tuple[int, str, str]]:
	"""Les événements qui ont une liste, les fils antenne d'abord."""
	found = []
	for identifier, name, priority in queries.events(connection):
		found.append((int(identifier), str(name), str(priority)))
	return found


def chosen_event(connection: Connection) -> tuple[int, str] | None:
	"""L'événement estimé et son nom : celui choisi, s'il a encore une liste, sinon le premier fil antenne, sinon le
	premier événement ; None sans événement qui ait une liste."""
	found = events(connection)
	if found == []:
		return None
	chosen = parameters.read(connection, SETTINGS, EVENT, None)
	if chosen is not None:
		for identifier, name, _priority in found:
			if identifier == chosen.public.get("event"):
				return identifier, name
	return found[0][0], found[0][1]


def audit(connection: Connection, event: int, instant: datetime | None = None) -> list[Rotation]:
	"""Les rotations estimées des banques de la liste de l'événement, dans l'ordre de leurs noms."""
	if instant is None:
		instant = datetime.now(UTC)
	lines = queries.items(connection, event)
	bank_ids = []
	sound_ids = []
	for bank, sound in lines:
		if bank is not None:
			bank_ids.append(int(bank))
		if sound is not None:
			sound_ids.append(int(sound))
	bank_list = []
	durations: dict[int | None, float | None] = {}
	for identifier, name, titles, duration in queries.banks(connection, bank_ids, instant):
		bank_list.append(Bank(int(identifier), str(name), int(titles), duration))
		durations[int(identifier)] = duration
	sound_durations = {}
	for identifier, duration in queries.sounds(connection, sound_ids, instant):
		sound_durations[int(identifier)] = duration
	slots = []
	for bank, sound in lines:
		if bank is not None:
			slots.append(Slot(int(bank), durations.get(int(bank))))
		if (sound is not None) and (int(sound) in sound_durations):
			slots.append(Slot(None, sound_durations[int(sound)]))
	return rotations(slots, bank_list)

"""Adaptateur PostgreSQL du port de la normalisation du niveau (https://github.com/dascritch/machincast/issues/914).

L'ajustement manuel d'un sonore est dans sa colonne properties, sous la clé du plugin, comme la cible et le plafond
propres à une banque dans la sienne ; sans eux, la clé en est retirée, sans toucher aux autres, ni à la mesure du cœur,
sous la clé « loudness ».
"""

from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from machincast.shared.crossfade_peak import GAIN_KEY
from machincast_loudness_normalization.rule import KEY, MEASURE, Level, Own, bank_values, manual, measure

Connection = psycopg.Connection[Any]


class PostgresLevels:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, par exemple."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def level(self, sound: int) -> Level:
		return self.levels([sound]).get(sound, Level())

	def levels(self, sounds: list[int]) -> dict[int, Level]:
		found = {}
		for sound, properties in self._connection.execute(
			"SELECT id, properties FROM sounds WHERE id = ANY(%s) ORDER BY id", (sounds,)
		).fetchall():
			found[int(sound)] = Level(measure(properties), manual(properties))
		return found

	def is_stream(self, sound: int) -> bool:
		found = self._connection.execute("SELECT type::text FROM sounds WHERE id = %s", (sound,)).fetchone()
		return (found is not None) and (found[0] == "stream")

	def measured(self) -> list[int]:
		found = self._connection.execute(
			"SELECT id FROM sounds WHERE type = 'file' AND (properties ? %s OR properties ? %s) ORDER BY id",
			(MEASURE, GAIN_KEY),
		).fetchall()
		return [int(sound) for (sound,) in found]

	def write_manual(self, sound: int, gain: float) -> None:
		values = {}
		if gain != 0:
			values["gain"] = round(gain, 1)
		self._write("sounds", sound, values)

	def write_applied(self, gains: dict[int, float]) -> None:
		"""En deux requêtes seulement, quel que soit le nombre de sonores."""
		rounded = {sound: round(value, 1) for sound, value in gains.items()}
		given = {sound: value for sound, value in rounded.items() if value != 0}
		self._connection.execute(
			"UPDATE sounds AS s SET properties = s.properties || jsonb_build_object(%s::text, v.gain)"
			" FROM unnest(%s::bigint[], %s::float8[]) AS v(id, gain)"
			" WHERE s.id = v.id AND (s.properties -> %s) IS DISTINCT FROM to_jsonb(v.gain)",
			(GAIN_KEY, list(given), list(given.values()), GAIN_KEY),
		)
		self._connection.execute(
			"UPDATE sounds SET properties = properties - %s WHERE id = ANY(%s) AND properties ? %s",
			(GAIN_KEY, [sound for sound, value in rounded.items() if value == 0], GAIN_KEY),
		)

	def wait_at_most(self, seconds: float) -> None:
		self._connection.execute("SELECT set_config('lock_timeout', %s, true)", (f"{round(seconds * 1000)}ms",))

	def record_incident(self, kind: str, message: str, sound: int) -> None:
		self._connection.execute(
			"INSERT INTO log (level, kind, message, sound_id) VALUES ('incident', %s, %s, %s)", (kind, message, sound)
		)

	def own(self, bank: int) -> Own:
		found = self._connection.execute("SELECT properties FROM banks WHERE id = %s", (bank,)).fetchone()
		if found is None:
			return Own()
		return bank_values(found[0])

	def write_own(self, bank: int, own: Own) -> None:
		values = {}
		if own.target is not None:
			values["target"] = round(own.target, 1)
		if own.ceiling is not None:
			values["ceiling"] = round(own.ceiling, 1)
		self._write("banks", bank, values)

	def banks_of(self, sound: int) -> list[tuple[str, Own]]:
		found = self._connection.execute(
			"SELECT b.internal_name, b.properties FROM bank_sounds bs JOIN banks b ON b.id = bs.bank_id"
			" WHERE bs.sound_id = %s AND b.deleted_at IS NULL ORDER BY lower(b.internal_name), b.id",
			(sound,),
		).fetchall()
		return [(str(name), bank_values(properties)) for name, properties in found]

	def _write(self, table: str, identifier: int, values: dict[str, float]) -> None:
		"""Les valeurs du plugin pour cet élément ; sans valeur, sa clé quitte ses propriétés."""
		if values == {}:
			self._connection.execute(
				f"UPDATE {table} SET properties = properties - %s WHERE id = %s", (KEY, identifier)
			)
			return
		self._connection.execute(
			f"UPDATE {table} SET properties = properties || jsonb_build_object(%s::text, %s::jsonb) WHERE id = %s",
			(KEY, Jsonb(values), identifier),
		)

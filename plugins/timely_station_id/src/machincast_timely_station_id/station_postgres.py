"""Adaptateur PostgreSQL du port du station ID régulier (https://github.com/dascritch/machincast/issues/921).

Le choix d'un événement est dans sa colonne properties, sous la clé du plugin : {"timely_station_id": true} ; non
coché, la clé en est retirée, sans toucher aux autres.
"""

from typing import Any

import psycopg

Connection = psycopg.Connection[Any]
KEY = "timely_station_id"


class PostgresStation:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, par exemple."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def regular(self, event: int) -> bool:
		found = self._connection.execute(
			"SELECT COALESCE((properties ->> %s)::boolean, false) FROM events WHERE id = %s", (KEY, event)
		).fetchone()
		return (found is not None) and (found[0] is True)

	def write_regular(self, event: int, *, regular: bool) -> None:
		if regular:
			self._connection.execute(
				"UPDATE events SET properties = properties || jsonb_build_object(%s::text, true) WHERE id = %s",
				(KEY, event),
			)
			return
		self._connection.execute("UPDATE events SET properties = properties - %s WHERE id = %s", (KEY, event))

	def bank_names(self) -> list[str]:
		found = self._connection.execute(
			"SELECT internal_name FROM banks WHERE deleted_at IS NULL ORDER BY lower(internal_name), id"
		).fetchall()
		return [str(name) for (name,) in found]

	def banks(self, names: tuple[str, ...]) -> dict[str, int]:
		"""L'identifiant de chaque banque nommée, non supprimée. Hors du port : seul Machin player s'en sert, le temps que
		son point donne ces identifiants (https://github.com/dascritch/machincast/issues/848)."""
		found = self._connection.execute(
			"SELECT id, internal_name FROM banks WHERE internal_name = ANY(%s) AND deleted_at IS NULL", (list(names),)
		).fetchall()
		return {str(name): int(identifier) for identifier, name in found}

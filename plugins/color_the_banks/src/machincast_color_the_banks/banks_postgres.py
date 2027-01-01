"""Adaptateur PostgreSQL du port des couleurs des banques (https://github.com/dascritch/machincast/issues/1312).

La couleur d'une banque est dans sa colonne properties, sous la clé du plugin, sans toucher aux autres ; la frise, un
paramètre de la table parameters du cœur, que l'interface écrit sans droit d'administrateur.
"""

from typing import Any

import psycopg

from machincast.shared import parameters

Connection = psycopg.Connection[Any]
KEY = "color_the_banks"
"""La clé du plugin dans la colonne properties des banques, et sa portée dans la table parameters."""
TIMELINE = "timeline"


class PostgresColours:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, par exemple."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def colours(self) -> dict[str, str]:
		found = self._connection.execute(
			"SELECT internal_name, properties -> %s ->> 'colour' FROM banks"
			" WHERE deleted_at IS NULL AND properties -> %s ->> 'colour' IS NOT NULL",
			(KEY, KEY),
		).fetchall()
		return dict(found)

	def colour(self, bank: int) -> str | None:
		found = self._connection.execute(
			"SELECT properties -> %s ->> 'colour' FROM banks WHERE id = %s", (KEY, bank)
		).fetchone()
		if found is None:
			return None
		colour: str | None = found[0]
		return colour

	def write_colour(self, bank: int, colour: str | None) -> None:
		self._connection.execute("UPDATE banks SET properties = properties - %s WHERE id = %s", (KEY, bank))
		if colour is not None:
			self._connection.execute(
				"UPDATE banks SET properties = properties"
				" || jsonb_build_object(%s::text, jsonb_build_object('colour', %s::text)) WHERE id = %s",
				(KEY, colour, bank),
			)

	def on_timeline(self) -> bool:
		found = parameters.read(self._connection, KEY, TIMELINE, None)
		return (found is not None) and (found.public.get("on") is True)

	def colour_timeline(self, *, on: bool) -> None:
		parameters.write(self._connection, (KEY, TIMELINE), {"on": on}, {}, None)

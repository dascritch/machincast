"""Adaptateur PostgreSQL du port du genre des fichiers (https://github.com/dascritch/machincast/issues/1100), au rôle de
Machin indexer, qui crée une étiquette, mais pas un type.

Le genre déjà repris est dans la colonne properties du sonore, sous la clé du plugin : une étiquette retirée à la main ne
revient donc pas à la lecture suivante.
"""

from typing import Any

import psycopg

from machincast_tags.vocabulary_postgres import FILE_GENRES, KEY

Connection = psycopg.Connection[Any]


class PostgresFileGenres:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def taken(self, sound: int) -> str | None:
		found = self._connection.execute(
			"SELECT properties -> %s ->> 'genre' FROM sounds WHERE id = %s", (KEY, sound)
		).fetchone()
		if (found is None) or (found[0] is None):
			return None
		return str(found[0])

	def take(self, sound: int, genre: str) -> None:
		"""Un sonore effacé de la base entre-temps est laissé de côté."""
		found = self._connection.execute(
			f"SELECT id FROM tag_types k WHERE {FILE_GENRES} AND NOT k.exclusive"
		).fetchone()
		if found is None:
			return
		kind = int(found[0])
		self._connection.execute(
			"DELETE FROM sound_tags st USING tags t WHERE t.id = st.tag_id AND t.tag_type_id = %s AND st.sound_id = %s"
			" AND lower(t.name) = lower(%s)",
			(kind, sound, self.taken(sound)),
		)
		self._connection.execute(
			"INSERT INTO tags (tag_type_id, name) VALUES (%s, %s) ON CONFLICT (tag_type_id, lower(name)) DO NOTHING",
			(kind, genre),
		)
		self._connection.execute(
			"INSERT INTO sound_tags (sound_id, tag_id) SELECT s.id, t.id FROM sounds s CROSS JOIN tags t"
			" JOIN tag_types k ON k.id = t.tag_type_id"
			" WHERE s.id = %s AND k.id = %s AND lower(t.name) = lower(%s) AND NOT (k.single AND EXISTS ("
			"SELECT 1 FROM sound_tags st JOIN tags own ON own.id = st.tag_id"
			" WHERE st.sound_id = s.id AND own.tag_type_id = k.id)) ON CONFLICT DO NOTHING",
			(sound, kind, genre),
		)
		self._connection.execute(
			"UPDATE sounds SET properties = properties || jsonb_build_object(%s::text, jsonb_build_object('genre', %s::text))"
			" WHERE id = %s",
			(KEY, genre, sound),
		)

"""Adaptateur PostgreSQL du port des étiquettes d'un sonore (https://github.com/dascritch/machincast/issues/1096), sur les
tables du cœur (https://github.com/dascritch/machincast/issues/1095)."""

from collections.abc import Iterable, Sequence
from typing import Any

import psycopg

from machincast_tags.tag import Tag

Connection = psycopg.Connection[Any]


class PostgresSoundTags:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def kinds(self) -> list[str]:
		found = self._connection.execute("SELECT name FROM tag_types ORDER BY lower(name)").fetchall()
		return [str(name) for (name,) in found]

	def tags(self) -> list[Tag]:
		return _tags(
			self._connection.execute(
				"SELECT t.name, k.name FROM tags t JOIN tag_types k ON k.id = t.tag_type_id"
				" ORDER BY lower(k.name), lower(t.name)"
			).fetchall()
		)

	def tags_of(self, sound: int) -> list[Tag]:
		return _tags(
			self._connection.execute(
				"SELECT t.name, k.name FROM sound_tags s JOIN tags t ON t.id = s.tag_id"
				" JOIN tag_types k ON k.id = t.tag_type_id WHERE s.sound_id = %s ORDER BY lower(k.name), lower(t.name)",
				(sound,),
			).fetchall()
		)

	def write(self, sound: int, tags: Sequence[Tag]) -> None:
		"""En cinq requêtes, quel que soit le nombre d'étiquettes. Un type ou une étiquette qu'une autre fiche vient de
		créer est repris."""
		kinds, names = [tag.kind for tag in tags], [tag.name for tag in tags]
		self._connection.execute(
			"INSERT INTO tag_types (name) SELECT g.kind FROM unnest(%s::text[]) AS g(kind)"
			" ON CONFLICT (lower(name)) DO NOTHING",
			(kinds,),
		)
		self._connection.execute(
			"INSERT INTO tags (tag_type_id, name) SELECT k.id, g.name FROM unnest(%s::text[], %s::text[]) AS g(kind, name)"
			" JOIN tag_types k ON lower(k.name) = lower(g.kind) ON CONFLICT (tag_type_id, lower(name)) DO NOTHING",
			(kinds, names),
		)
		found = self._connection.execute(
			"SELECT t.id FROM unnest(%s::text[], %s::text[]) AS g(kind, name)"
			" JOIN tag_types k ON lower(k.name) = lower(g.kind)"
			" JOIN tags t ON t.tag_type_id = k.id AND lower(t.name) = lower(g.name)",
			(kinds, names),
		).fetchall()
		carried = [int(tag) for (tag,) in found]
		self._connection.execute(
			"DELETE FROM sound_tags WHERE sound_id = %s AND tag_id <> ALL(%s::bigint[])", (sound, carried)
		)
		self._connection.execute(
			"INSERT INTO sound_tags (sound_id, tag_id) SELECT %s, g.tag FROM unnest(%s::bigint[]) AS g(tag)"
			" ON CONFLICT DO NOTHING",
			(sound, carried),
		)


def _tags(rows: Iterable[Sequence[Any]]) -> list[Tag]:
	return [Tag(str(name), str(kind)) for name, kind in rows]

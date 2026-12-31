"""Adaptateur PostgreSQL du port des types et des étiquettes (https://github.com/dascritch/machincast/issues/1098), sur les
tables du cœur (https://github.com/dascritch/machincast/issues/1095)."""

from itertools import groupby
from typing import Any

import psycopg
from psycopg.types.json import Jsonb

from machincast.shared.result import Err, Ok, Result
from machincast_tags.sound_tags_postgres import OWNER
from machincast_tags.tag import Kind, Tag
from machincast_tags.vocabulary_repository import GENRE, KindRefusal, KindUse, NameTaken, SeveralTags

Connection = psycopg.Connection[Any]
KEY = "tags"
"""La clé du plugin dans les colonnes properties."""
FILE_GENRES = f"k.properties -> '{KEY}' ? 'file_genres'"
"""Le type k reçoit le genre des fichiers (https://github.com/dascritch/machincast/issues/1100) ; renommé, il le reçoit encore."""
FOUND = (
	"(SELECT t.id FROM tags t JOIN tag_types k ON k.id = t.tag_type_id"
	" WHERE lower(t.name) = lower(%s) AND lower(k.name) = lower(%s) AND NOT k.exclusive)"
)
"""L'étiquette de ce nom et de ce type, si chacun peut la changer."""


class PostgresVocabulary:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def vocabulary(self) -> list[KindUse]:
		found = self._connection.execute(
			f"SELECT k.name, k.single, {OWNER}, t.name, count(s.id) FROM tag_types k"
			" LEFT JOIN tags t ON t.tag_type_id = k.id"
			" LEFT JOIN sound_tags st ON st.tag_id = t.id"
			" LEFT JOIN sounds s ON s.id = st.sound_id AND s.deleted_at IS NULL"
			" GROUP BY k.id, t.id ORDER BY lower(k.name), lower(t.name)"
		).fetchall()
		uses = []
		for (name, single, owner), rows in groupby(found, key=lambda row: row[:3]):
			tags = [(Tag(str(tag), str(name)), int(count)) for *_kind, tag, count in rows if tag is not None]
			uses.append(KindUse(Kind(str(name), bool(single), str(owner)), tuple(tags)))
		return uses

	def save_kind(self, name: str, kind: Kind) -> Result[None, KindRefusal]:
		if (
			self._count(
				"SELECT count(*) FROM tag_types WHERE lower(name) = lower(%s) AND lower(name) <> lower(%s)",
				kind.name,
				name,
			)
			> 0
		):
			return Err(NameTaken())
		several = self._count(
			"SELECT count(*) FROM (SELECT st.sound_id FROM sound_tags st JOIN tags t ON t.id = st.tag_id"
			" JOIN tag_types k ON k.id = t.tag_type_id JOIN sounds s ON s.id = st.sound_id"
			" WHERE %s AND lower(k.name) = lower(%s) AND s.deleted_at IS NULL"
			" GROUP BY st.sound_id HAVING count(*) > 1) AS several",
			kind.single,
			name,
		)
		if several > 0:
			return Err(SeveralTags(several))
		self._connection.execute(
			"UPDATE tag_types SET name = %s, single = %s WHERE lower(name) = lower(%s) AND NOT exclusive",
			(kind.name, kind.single, name),
		)
		return Ok(None)

	def rename(self, tag: Tag, name: str) -> None:
		self._connection.execute(f"UPDATE tags SET name = %s WHERE id = {FOUND}", (name, tag.name, tag.kind))

	def merge(self, tag: Tag, into: Tag) -> None:
		self._connection.execute(
			f"INSERT INTO sound_tags (sound_id, tag_id) SELECT s.sound_id, {FOUND} FROM sound_tags s"
			f" WHERE s.tag_id = {FOUND} ON CONFLICT DO NOTHING",
			(into.name, into.kind, tag.name, tag.kind),
		)
		self.delete(tag)

	def delete(self, tag: Tag) -> None:
		self._connection.execute(f"DELETE FROM tags WHERE id = {FOUND}", (tag.name, tag.kind))

	def delete_kind(self, name: str) -> None:
		self._connection.execute(
			"DELETE FROM tag_types k WHERE lower(k.name) = lower(%s) AND NOT k.exclusive"
			" AND NOT EXISTS (SELECT 1 FROM tags t WHERE t.tag_type_id = k.id)",
			(name,),
		)

	def file_genres_kind(self) -> str:
		found = self._connection.execute(f"SELECT k.name FROM tag_types k WHERE {FILE_GENRES}").fetchone()
		if found is None:
			return ""
		return str(found[0])

	def tag_file_genres(self, *, on: bool) -> None:
		self._connection.execute(f"UPDATE tag_types k SET properties = k.properties - '{KEY}' WHERE {FILE_GENRES}")
		if on:
			self._connection.execute(
				"INSERT INTO tag_types AS k (name, properties) VALUES (%s, jsonb_build_object(%s::text, %s::jsonb))"
				" ON CONFLICT (lower(name)) DO UPDATE SET properties = k.properties || excluded.properties"
				" WHERE NOT k.exclusive",
				(GENRE, KEY, Jsonb({"file_genres": True})),
			)

	def _count(self, query: str, *values: str | bool) -> int:
		found = self._connection.execute(query, values).fetchone()
		assert found is not None
		return int(found[0])

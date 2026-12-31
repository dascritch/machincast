"""Adaptateur PostgreSQL des ports des étiquettes, celui d'un sonore (https://github.com/dascritch/machincast/issues/1096)
et celui de plusieurs à la fois (https://github.com/dascritch/machincast/issues/1097), sur les tables du cœur
(https://github.com/dascritch/machincast/issues/1095)."""

from collections.abc import Iterable, Sequence
from typing import Any

import psycopg

from machincast_tags.tag import Kind, Tag

Connection = psycopg.Connection[Any]
OWNER = "CASE WHEN k.exclusive THEN k.plugin ELSE '' END"
"""Le plugin qui seul change le type k ; vide, chacun le peut (https://github.com/dascritch/machincast/issues/1098)."""


class PostgresSoundTags:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, par exemple."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def kinds(self) -> list[Kind]:
		found = self._connection.execute(
			f"SELECT k.name, k.single, {OWNER} FROM tag_types k ORDER BY lower(k.name)"
		).fetchall()
		return [Kind(str(name), bool(single), str(owner)) for name, single, owner in found]

	def tags(self) -> list[Tag]:
		found = self._connection.execute(
			"SELECT t.name, k.name, t.id FROM tags t JOIN tag_types k ON k.id = t.tag_type_id"
			" ORDER BY lower(k.name), lower(t.name)"
		).fetchall()
		return [Tag(str(name), str(kind), int(identifier)) for name, kind, identifier in found]

	def tags_of(self, sound: int) -> list[Tag]:
		return _tags(
			self._connection.execute(
				"SELECT t.name, k.name FROM sound_tags s JOIN tags t ON t.id = s.tag_id"
				" JOIN tag_types k ON k.id = t.tag_type_id WHERE s.sound_id = %s ORDER BY lower(k.name), lower(t.name)",
				(sound,),
			).fetchall()
		)

	def write(self, sound: int, tags: Sequence[Tag]) -> None:
		"""En cinq requêtes, quel que soit le nombre d'étiquettes."""
		carried = self._kept(tags)
		self._connection.execute(
			"DELETE FROM sound_tags s USING tags t JOIN tag_types k ON k.id = t.tag_type_id"
			" WHERE t.id = s.tag_id AND NOT k.exclusive AND s.sound_id = %s AND s.tag_id <> ALL(%s::bigint[])",
			(sound, carried),
		)
		self._connection.execute(
			"INSERT INTO sound_tags (sound_id, tag_id) SELECT %s, g.tag FROM unnest(%s::bigint[]) AS g(tag)"
			" ON CONFLICT DO NOTHING",
			(sound, carried),
		)

	def carried(self, sounds: Sequence[int]) -> list[tuple[Tag, int]]:
		found = self._connection.execute(
			"SELECT t.name, k.name, count(*) FROM sound_tags s JOIN tags t ON t.id = s.tag_id"
			" JOIN tag_types k ON k.id = t.tag_type_id WHERE s.sound_id = ANY(%s::bigint[]) AND NOT k.exclusive"
			" GROUP BY t.id, t.name, k.name ORDER BY lower(k.name), lower(t.name)",
			(list(sounds),),
		).fetchall()
		return [(Tag(str(name), str(kind)), int(count)) for name, kind, count in found]

	def add(self, sounds: Sequence[int], tag: Tag) -> int:
		"""Un sonore effacé de la base entre-temps est laissé de côté."""
		kept = self._kept([tag])
		self._connection.execute(
			"DELETE FROM sound_tags s USING tags t JOIN tag_types k ON k.id = t.tag_type_id"
			" JOIN tags new ON new.tag_type_id = k.id"
			" WHERE t.id = s.tag_id AND k.single AND new.id = ANY(%s::bigint[]) AND t.id <> new.id"
			" AND s.sound_id = ANY(%s::bigint[])",
			(kept, list(sounds)),
		)
		return self._connection.execute(
			"INSERT INTO sound_tags (sound_id, tag_id) SELECT s.id, g.tag"
			" FROM sounds s CROSS JOIN unnest(%s::bigint[]) AS g(tag) WHERE s.id = ANY(%s::bigint[])"
			" ON CONFLICT DO NOTHING",
			(kept, list(sounds)),
		).rowcount

	def remove(self, sounds: Sequence[int], tag: Tag) -> int:
		return self._connection.execute(
			"DELETE FROM sound_tags s USING tags t JOIN tag_types k ON k.id = t.tag_type_id"
			" WHERE t.id = s.tag_id AND NOT k.exclusive AND s.sound_id = ANY(%s::bigint[])"
			" AND lower(t.name) = lower(%s) AND lower(k.name) = lower(%s)",
			(list(sounds), tag.name, tag.kind),
		).rowcount

	def _kept(self, tags: Sequence[Tag]) -> list[int]:
		"""Les identifiants de ces étiquettes, créées avec leurs types s'ils manquent. Un type ou une étiquette qu'une
		autre fiche vient de créer est repris ; un type réservé à un plugin est laissé de côté, et d'un type qui n'accepte
		qu'une étiquette, la dernière reste."""
		kinds, names = [tag.kind for tag in tags], [tag.name for tag in tags]
		self._connection.execute(
			"INSERT INTO tag_types (name) SELECT g.kind FROM unnest(%s::text[]) AS g(kind)"
			" ON CONFLICT (lower(name)) DO NOTHING",
			(kinds,),
		)
		self._connection.execute(
			"INSERT INTO tags (tag_type_id, name) SELECT k.id, g.name FROM unnest(%s::text[], %s::text[]) AS g(kind, name)"
			" JOIN tag_types k ON lower(k.name) = lower(g.kind) WHERE NOT k.exclusive"
			" ON CONFLICT (tag_type_id, lower(name)) DO NOTHING",
			(kinds, names),
		)
		found = self._connection.execute(
			"SELECT t.id, k.id, k.single FROM unnest(%s::text[], %s::text[]) WITH ORDINALITY AS g(kind, name, rank)"
			" JOIN tag_types k ON lower(k.name) = lower(g.kind)"
			" JOIN tags t ON t.tag_type_id = k.id AND lower(t.name) = lower(g.name) WHERE NOT k.exclusive ORDER BY g.rank",
			(kinds, names),
		).fetchall()
		kept = {(kind, {True: 0, False: tag}[single]): int(tag) for tag, kind, single in found}
		return list(kept.values())


def _tags(rows: Iterable[Sequence[Any]]) -> list[Tag]:
	return [Tag(str(name), str(kind)) for name, kind in rows]

"""Requêtes communes aux fiches (https://github.com/dascritch/machincast/issues/442).

La table est une constante du code de l'appelant (deletion.CATEGORIES), jamais une saisie."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def name_in_use(connection: Connection, table: str, name: str) -> bool:
	"""Un élément non supprimé de la table porte ce nom interne."""
	taken = connection.execute(
		f"SELECT 1 FROM {table} WHERE internal_name = %s AND deleted_at IS NULL", (name,)
	).fetchone()
	return taken is not None


def exists(connection: Connection, table: str, identifier: int | None, *, not_deleted: bool = False) -> bool:
	"""L'élément est en base, même supprimé sauf avec not_deleted ; la table est une constante, jamais une saisie."""
	condition = ""
	if not_deleted:
		condition = " AND deleted_at IS NULL"
	return connection.execute(f"SELECT 1 FROM {table} WHERE id = %s{condition}", (identifier,)).fetchone() is not None


def sounds_of_files(connection: Connection, files: list[str]) -> dict[str, int]:
	"""Le sonore non supprimé de chacun de ces fichiers, sauf ceux qui ne sont pas en base."""
	lines = connection.execute(
		"SELECT location, id FROM sounds WHERE location = ANY(%s) AND deleted_at IS NULL", (files,)
	).fetchall()
	return {str(file): int(str(sound)) for file, sound in lines}


def create_preview_sounds(connection: Connection, files: list[str]) -> dict[str, int]:
	"""Des fichiers déposés entrent en base à l'état aperçu ; leurs sonores."""
	lines = connection.execute(
		"INSERT INTO sounds (type, location, state) SELECT 'file', file, 'preview' FROM unnest(%s::text[]) AS file"
		" RETURNING location, id",
		(files,),
	).fetchall()
	return {str(file): int(str(sound)) for file, sound in lines}


def row(connection: Connection, table: str, identifier: int) -> dict[str, object]:
	"""La ligne de l'élément, en JSON, pour les plugins (https://github.com/dascritch/machincast/issues/591) ; la table
	est une constante, jamais une saisie."""
	line = connection.execute(f"SELECT to_jsonb(t) FROM {table} t WHERE id = %s", (identifier,)).fetchone()
	assert line is not None
	found = line[0]
	assert isinstance(found, dict)
	return found

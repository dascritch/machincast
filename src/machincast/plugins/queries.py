"""Les requêtes SQL de la vérification des plugins (https://github.com/dascritch/machincast/issues/585)."""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def missing_tables(connection: Connection, tables: list[str]) -> list[str]:
	"""Les tables de la liste qui ne sont pas dans le schéma public ; il ne faut aucun droit sur elles."""
	rows = connection.execute(
		"SELECT name FROM unnest(%s::text[]) AS name WHERE to_regclass('public.' || quote_ident(name)) IS NULL"
		" ORDER BY name",
		(tables,),
	).fetchall()
	missing = []
	for (name,) in rows:
		missing.append(str(name))
	return missing


def applied_migrations(connection: Connection, identifiers: list[str]) -> set[str]:
	"""Les migrations de la liste déjà appliquées, d'après la table de yoyo, que chaque rôle lit
	(https://github.com/dascritch/machincast/issues/759)."""
	rows = connection.execute(
		"SELECT migration_id FROM _yoyo_migration WHERE migration_id = ANY(%s)", (identifiers,)
	).fetchall()
	found = set()
	for (identifier,) in rows:
		found.add(str(identifier))
	return found

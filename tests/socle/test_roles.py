"""Étapes des scénarios des rôles PostgreSQL (https://github.com/dascritch/machincast/issues/4)."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import timedelta

import psycopg
import pytest
from psycopg import sql
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.database import Role, cancel_migrations, open_connection, url_yoyo
from tests.database_fixtures import authorisation_command, sample_database_parameters

scenarios("roles.feature")

Connection = psycopg.Connection[tuple[object, ...]]

# Une requête par table et par opération. Les clauses WHERE false suffisent : PostgreSQL vérifie
# les droits avant d'exécuter, même quand aucune ligne n'est concernée.
INSERTIONS: dict[str, str] = {
	"sounds": "INSERT INTO sounds (type, location) VALUES ('file', '/essai/insertion.flac')",
	"feeds": "INSERT INTO feeds (name, url) VALUES ('Essai', 'https://flux.exemple/essai')",
	"banks": "INSERT INTO banks (internal_name, mode) VALUES ('Essai', 'random')",
	"bank_directories": "INSERT INTO bank_directories (bank_id, directory) VALUES ({banque}, '/essai')",
	"bank_sounds": "INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES ({banque}, {sonore}, 1)",
	"events": "INSERT INTO events (internal_name, priority) VALUES ('Essai', 'background_programming')",
	"event_items": ("INSERT INTO event_items (event_id, position, sound_id) VALUES ({evenement}, 1, {sonore})"),
	"event_skips": "INSERT INTO event_skips (event_id, day) VALUES ({evenement}, '2026-10-21')",
	"sequences": "INSERT INTO sequences (internal_name) VALUES ('Essai')",
	"sequence_items": ("INSERT INTO sequence_items (sequence_id, position, sound_id) VALUES ({sequence}, 1, {sonore})"),
	"airplay": "INSERT INTO airplay (play_id) VALUES (gen_random_uuid())",
	"log": "INSERT INTO log (level, kind) VALUES ('info', 'essai')",
	"api_users": "INSERT INTO api_users (name, password_hash) VALUES ('essai', 'scrypt$essai')",
	"api_sessions": (
		"INSERT INTO api_sessions (user_id, token_hash, code, validate_before)"
		" VALUES ({compte}, repeat('a', 64), '123456', clock_timestamp())"
	),
	"api_browsers": "INSERT INTO api_browsers (user_id, token_hash) VALUES ({compte}, repeat('b', 64))",
	"parameters": "INSERT INTO parameters (scope, name) VALUES ('push', 'rds_fm')",
	"tag_types": "INSERT INTO tag_types (name) VALUES ('Essai')",
	"tags": "INSERT INTO tags (name, tag_type_id) VALUES ('essai', {type})",
	"sound_tags": "INSERT INTO sound_tags (sound_id, tag_id) VALUES ({sonore}, {etiquette})",
}
CHANGES: dict[str, str] = {
	"sounds": "title = NULL",
	"feeds": "url = 'https://flux.exemple/autre'",
	"banks": "hide_metadata = NULL",
	"bank_directories": "directory = '/autre'",
	"bank_sounds": "position = 2",
	"events": "public_name = NULL",
	"event_items": "position = 2",
	"event_skips": "day = '2026-10-22'",
	"sequences": "public_name = NULL",
	"sequence_items": "position = 2",
	"airplay": "title = NULL",
	"log": "message = ''",
	"api_users": "role = 'actions'",
	"api_sessions": "attempts = 1",
	"api_browsers": "used_at = clock_timestamp()",
	"parameters": "updated_at = clock_timestamp()",
	"tag_types": "name = 'Autre'",
	"tags": "name = 'autre'",
	"sound_tags": "tag_id = 2",
}


@dataclass
class Context:
	connection: Connection
	references: dict[str, int] = field(default_factory=dict)


@pytest.fixture
def context(empty_database: psycopg.Connection[tuple[object, ...]]) -> Context:
	return Context(connection=empty_database)


@contextmanager
def in_as_long_as_that(connection: Connection, role: str, validate: bool = False) -> Iterator[None]:
	"""Exécute un bloc dans une transaction avec le rôle donné ; annulée sauf si valider."""
	with connection.transaction(force_rollback=not validate):
		connection.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
		yield


def _columns(context: Context, relation: str) -> str:
	"""Toutes les colonnes d'une table ou d'une vue, lues dans le catalogue : la liste que `SELECT *` aurait lue
	(https://github.com/dascritch/machincast/issues/1176). Un sondage des droits garde ainsi son sens."""
	rows = context.connection.execute(
		"SELECT attname FROM pg_attribute WHERE attrelid = %s::regclass AND attnum > 0 AND NOT attisdropped ORDER BY attnum",
		(relation,),
	).fetchall()
	return ", ".join(f'"{name}"' for (name,) in rows)


def allowed(context: Context, role: str, query: str) -> bool:
	"""Vrai si le rôle peut exécuter la requête ; faux si PostgreSQL la refuse faute de droits."""
	try:
		with in_as_long_as_that(context.connection, role):
			context.connection.execute(query.format(**context.references))
	except psycopg.errors.InsufficientPrivilege:
		return False
	return True


def insert(context: Context, query: str) -> int:
	line = context.connection.execute(query + " RETURNING id").fetchone()
	assert line is not None
	return int(str(line[0]))


# ─── Étant donné ───────────────────────────────────────────


@given("une base de test migrée avec les éléments de référence")
def database(context: Context) -> None:
	"""La fixture empty_database fournit déjà une base migrée et purgée."""
	r = context.references
	r["banque"] = insert(context, "INSERT INTO banks (internal_name, mode) VALUES ('Jingles', 'random')")
	r["sonore"] = insert(
		context, "INSERT INTO sounds (type, location, title) VALUES ('file', '/reference.flac', 'Référence')"
	)
	r["evenement"] = insert(
		context, "INSERT INTO events (internal_name, priority) VALUES ('Fil', 'background_programming')"
	)
	r["sequence"] = insert(context, "INSERT INTO sequences (internal_name) VALUES ('Passage publicitaire')")
	r["compte"] = insert(context, "INSERT INTO api_users (name, password_hash) VALUES ('regie', 'scrypt$regie')")
	r["type"] = insert(context, "INSERT INTO tag_types (name) VALUES ('Ambiance')")
	r["etiquette"] = insert(context, f"INSERT INTO tags (name, tag_type_id) VALUES ('calme', {r['type']})")


@given("un passage du sonore de référence dans l'airplay")
def play(context: Context) -> None:
	context.connection.execute(
		"INSERT INTO airplay (play_id, sound_id, title) VALUES (gen_random_uuid(), %s, 'Référence')",
		(context.references["sonore"],),
	)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse('le rôle "{role}" enregistre le début et la fin d\'un passage, puis une entrée de log'))
def full_play(context: Context, role: str) -> None:
	with in_as_long_as_that(context.connection, role, validate=True):
		c = context.connection
		c.execute(
			"INSERT INTO airplay (play_id, sound_id, title) "
			"VALUES ('7f0c1c2e-5d39-4a87-9a52-0c3c8c1f9a01', %s, 'Référence')",
			(context.references["sonore"],),
		)
		c.execute(
			"UPDATE airplay SET ended_at = clock_timestamp(), played_duration = '3 min', without_incident = true"
			" WHERE play_id = '7f0c1c2e-5d39-4a87-9a52-0c3c8c1f9a01'"
		)
		c.execute("INSERT INTO log (level, kind, message) VALUES ('info', 'passage', 'Référence')")


@when(parsers.parse('le rôle "{role}" supprime le sonore de référence'))
def delete(context: Context, role: str) -> None:
	with in_as_long_as_that(context.connection, role, validate=True):
		context.connection.execute("DELETE FROM sounds WHERE id = %s", (context.references["sonore"],))


@when(parsers.parse('je me connecte à la base de test avec le rôle "{role}"'), target_fixture="current_role")
def log_in(role: str) -> str:
	socket, sample_database = sample_database_parameters()
	with open_connection(socket, sample_database, Role(role)) as connection:
		line = connection.execute("SELECT current_user").fetchone()
		assert line is not None
		return str(line[0])


@when("j'annule toutes les migrations")
def cancel_right_migrations() -> None:
	# Les rôles appartiennent au serveur : l'annulation retire les droits, pas les rôles. empty_database réapplique
	# ensuite.
	cancel_migrations(url_yoyo(*sample_database_parameters()))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse('le rôle "{role}" a exactement ces droits :'))
def rights(context: Context, role: str, datatable: list[list[str]]) -> None:
	gaps = []
	for table, read, insert_, modify, delete_ in datatable[1:]:
		queries = {
			"lire": f"SELECT {_columns(context, table)} FROM {table} LIMIT 1",
			"inserer": INSERTIONS[table],
			"modifier": f"UPDATE {table} SET {CHANGES[table]} WHERE false",
			"supprimer": f"DELETE FROM {table} WHERE false",
		}
		expected_list = {"lire": read, "inserer": insert_, "modifier": modify, "supprimer": delete_}
		for operation, query in queries.items():
			obtained = "non"
			if allowed(context, role, query):
				obtained = "oui"
			if obtained != expected_list[operation]:
				gaps.append(f"{table}.{operation} : attendu {expected_list[operation]}, obtenu {obtained}")
	assert not gaps, f"droits de {role} :\n" + "\n".join(gaps)


@then("les vues se lisent par ces rôles seulement, et aucun n'y écrit :")
def view_rights(context: Context, datatable: list[list[str]]) -> None:
	"""https://github.com/dascritch/machincast/issues/780"""
	(_title, *roles), *lines = datatable
	views = context.connection.execute("SELECT viewname FROM pg_views WHERE schemaname = 'public'").fetchall()
	assert sorted(str(view) for (view,) in views) == sorted(line[0] for line in lines)
	gaps = []
	for view, *expected in lines:
		for role, wanted in zip(roles, expected, strict=True):
			if allowed(context, role, f"SELECT {_columns(context, view)} FROM {view} LIMIT 1") != (wanted == "oui"):
				gaps.append(f"{role} lit {view} : attendu {wanted}")
			writes = context.connection.execute(
				"SELECT has_table_privilege(%s, %s, 'INSERT, UPDATE, DELETE')", (role, view)
			).fetchone()
			if writes != (False,):
				gaps.append(f"{role} écrit dans {view}")
	assert gaps == []


@then(parsers.parse('le rôle "{role}" {verdict} modifier la colonne "{column}" des sonores'))
def column(context: Context, role: str, verdict: str, column: str) -> None:
	query = f"UPDATE sounds SET {column} = {column} WHERE false"
	assert allowed(context, role, query) is (verdict == "peut")


@then(parsers.parse('le rôle "{role}" {verdict} modifier la colonne "{column}" de l\'airplay'))
def airplay_column(context: Context, role: str, verdict: str, column: str) -> None:
	"""https://github.com/dascritch/machincast/issues/674 : la lecture ne remplit que la fin d'un passage."""
	query = f"UPDATE airplay SET {column} = {column} WHERE false"
	assert allowed(context, role, query) is (verdict == "peut")


@then(parsers.parse('le rôle "{role}" {verdict} lire la colonne "{column}" du log'))
def log_column(context: Context, role: str, verdict: str, column: str) -> None:
	assert allowed(context, role, f"SELECT {column} FROM log WHERE false") is (verdict == "peut")


@then(parsers.parse('le rôle "{role}" {verdict} lire la colonne "{column}" des feeds'))
def feed_column(context: Context, role: str, verdict: str, column: str) -> None:
	assert allowed(context, role, f"SELECT {column} FROM feeds WHERE false") is (verdict == "peut")


@then(parsers.parse('le rôle "{role}" {verdict} modifier la colonne "{column}" des sessions'))
def session_column(context: Context, role: str, verdict: str, column: str) -> None:
	query = f"UPDATE api_sessions SET {column} = {column} WHERE false"
	assert allowed(context, role, query) is (verdict == "peut")


@then(parsers.parse('le rôle "{role}" {verdict} retrouver le démarrage précédent d\'un binaire'))
def previous_start(context: Context, role: str, verdict: str) -> None:
	# La fonction se lit par son droit d'exécution : l'appel suffit, sans projection de ses colonnes.
	query = "SELECT 1 FROM machincast_previous_start('Machin_purge')"
	assert allowed(context, role, query) is (verdict == "peut")


@then("le passage, fini, et l'entrée de log sont en base")
def saved_play(context: Context) -> None:
	lines = context.connection.execute("SELECT ended_at IS NOT NULL, played_duration FROM airplay").fetchall()
	assert lines == [(True, timedelta(minutes=3))]
	log = context.connection.execute("SELECT kind FROM log").fetchall()
	assert log == [("passage",)]


@then("la ligne d'airplay existe toujours, sans référence au sonore")
def kept_airplay(context: Context) -> None:
	lines = context.connection.execute("SELECT sound_id, title FROM airplay").fetchall()
	assert lines == [(None, "Référence")]


@then(parsers.parse('la connexion agit en tant que "{role}"'))
def acts_in_as_long_as_that(current_role: str, role: str) -> None:
	assert current_role == role


@then("les rôles existent toujours")
def roles_exist(context: Context) -> None:
	role_names = []
	for role in Role:
		role_names.append(str(role))
	lines = context.connection.execute("SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)", (role_names,)).fetchall()
	assert len(lines) == len(Role)


@then("le compte courant peut endosser chacun des rôles, sans en hériter les droits")
def current_count(context: Context) -> None:
	role_list = []
	for role in Role:
		role_list.append(str(role))
	lines = context.connection.execute(
		"SELECT r.rolname, m.inherit_option, m.set_option FROM pg_auth_members m"
		" JOIN pg_roles r ON r.oid = m.roleid WHERE m.member = (SELECT oid FROM pg_roles WHERE rolname = current_user)"
		" AND r.rolname = ANY(%s)",
		(role_list,),
	).fetchall()
	count = context.connection.execute(
		"SELECT current_user, rolsuper FROM pg_roles WHERE rolname = current_user"
	).fetchone()
	assert count is not None
	name, superuser = count
	explanation = (
		f"le compte {name} n'a aucune autorisation sur les rôles de MachinCast : {authorisation_command(str(name))}"
	)
	if superuser:
		# Un superutilisateur endosse tous les rôles sans autorisation : les autres scénarios passent, celui-ci non.
		explanation = (
			f"le compte {name} est superutilisateur de PostgreSQL, et endosse les rôles sans autorisation ;"
			f" l'installation voulue ne lui donne aucun droit particulier sur le serveur (doc/fr/regles/tests.md,"
			f" Base de test). Lancer :"
			f" {authorisation_command(str(name))}, puis sudo -u postgres psql -c 'ALTER ROLE \"{name}\" NOSUPERUSER'"
		)
	assert lines != [], explanation
	# Aucune autorisation n'hérite des droits, et chaque rôle peut être endossé par au moins l'une d'elles.
	found = False
	for _, inheritance, _ in lines:
		if inheritance:
			found = True
			break
	assert not found, lines
	item_set = set()
	for role_name, _, assumable in lines:
		if assumable:
			item_set.add(str(role_name))
	role_set = set()
	for role in Role:
		role_set.add(str(role))
	assert item_set == role_set, lines


@then(parsers.parse("le rôle « {role} » peut lire les migrations appliquées, sans pouvoir les modifier"))
def migrations_read(context: Context, role: str) -> None:
	"""https://github.com/dascritch/machincast/issues/759."""
	assert allowed(context, role, "SELECT migration_id FROM _yoyo_migration LIMIT 1")
	assert not allowed(context, role, "DELETE FROM _yoyo_migration WHERE false")
	assert not allowed(context, role, "UPDATE _yoyo_migration SET migration_id = migration_id WHERE false")

"""Accès à la base de test pour les scénarios (https://github.com/dascritch/machincast/issues/5).

Les réglages viennent de tests/configuration-test.toml, ou du fichier désigné par la variable
d'environnement MACHINCAST_CONFIG_TEST. Toute connexion à la base de production est refusée.
"""

import os
from functools import cache
from pathlib import Path

import psycopg
import pytest
from psycopg import sql
from psycopg.rows import TupleRow
from yoyo import read_migrations

from machincast.blank_cards import BlankCards
from machincast.configuration import Configuration, load
from machincast.database import (
	MIGRATION_DIRECTORY,
	Role,
	apply_migrations,
	url_yoyo,
)

CONFIGURATION_TEST = Path(__file__).parent / "configuration-test.toml"


def sample_configuration_path() -> Path:
	"""Fichier de configuration des tests : celui que désigne MACHINCAST_CONFIG_TEST, sinon celui du dépôt."""
	return Path(os.environ.get("MACHINCAST_CONFIG_TEST", CONFIGURATION_TEST))


@cache
def configuration_test() -> Configuration:
	"""Configuration des tests ; son chargement refuse une base de test identique à la base de production."""
	return load(sample_configuration_path())


def blank_cards_of(path: Path | None) -> BlankCards | None:
	"""Les fiches vierges d'un fichier de configuration (https://github.com/dascritch/machincast/issues/667) ; None sans
	fichier."""
	if path is None:
		return None
	return load(path).blank_cards


SECRETS_KEY = "clé de test des secrets"
"""La clé parameters.key des scénarios : l'interface et la diffusion déchiffrent l'authentification des feeds
(https://github.com/dascritch/machincast/issues/804)."""


def sample_database_parameters() -> tuple[Path, str]:
	database = configuration_test().database
	return database.socket, database.test


def close_checked(connection: psycopg.Connection[TupleRow]) -> None:
	"""Ferme une connexion de l'interface, qui n'a laissé aucune transaction ouverte : chaque requête de l'interface
	passe dans un bloc de transaction, ou ce qu'elle écrit ensuite n'est validé qu'à sa fermeture
	(https://github.com/dascritch/machincast/issues/560). Une connexion coupée, par un scénario de base injoignable, ne
	dit plus rien (UNKNOWN)."""
	status = connection.info.transaction_status
	connection.close()
	left = (psycopg.pq.TransactionStatus.INTRANS, psycopg.pq.TransactionStatus.INERROR)
	assert status not in left, f"connexion de l'interface laissée en transaction : {status.name}"


def sample_connection() -> psycopg.Connection[tuple[object, ...]]:
	"""Connexion en autocommit à la base de test ; le scénario est ignoré si PostgreSQL est injoignable."""
	socket, name = sample_database_parameters()
	if name == configuration_test().database.production:
		pytest.exit(f"la base de test « {name} » est la base de production : tests arrêtés", returncode=3)
	try:
		connection = psycopg.connect(host=str(socket), dbname=name, autocommit=True)
	except psycopg.OperationalError as error:
		pytest.skip(f"base de test {name} injoignable par {socket} : {error}")
	return connection


def reset_database(connection: psycopg.Connection[tuple[object, ...]]) -> None:
	"""Recrée entièrement le schéma de la base de test puis y applique toutes les migrations."""
	connection.execute("DROP SCHEMA public CASCADE")
	# Recrée le schéma public comme dans une base neuve (PostgreSQL ≥ 15) : propriétaire de la base, lisible par tous.
	connection.execute("CREATE SCHEMA public AUTHORIZATION pg_database_owner")
	connection.execute("GRANT USAGE ON SCHEMA public TO PUBLIC")
	apply_migrations(url_yoyo(*sample_database_parameters()))


PURGE_ORDER: tuple[str, ...] = (
	"parameters",
	"api_browsers",
	"api_sessions",
	"api_users",
	"log",
	"airplay",
	"sequence_items",
	"event_items",
	"event_skips",
	"bank_sounds",
	"bank_directories",
	"sound_tags",
	"tags",
	"tag_types",
	"sounds",
	"feeds",
	"sequences",
	"events",
	"banks",
)
"""Les tables de machincast.database.TABLES, chacune vidée avant celles qu'elle désigne : un DELETE ne cascade pas."""


@cache
def migration_count() -> int:
	return len(read_migrations(str(MIGRATION_DIRECTORY)))


def purge_database(connection: psycopg.Connection[tuple[object, ...]]) -> None:
	"""Applique les migrations manquantes, puis vide toutes les tables et remet les identifiants à 1.

	Entre deux scénarios (https://github.com/dascritch/machincast/issues/280), yoyo ne repasse que si une migration
	manque, après un scénario qui en a annulé : compter celles qu'il a appliquées suffit sinon. Les tables, presque
	vides, se vident par DELETE : dix fois plus vite qu'un TRUNCATE, qui recrée leurs fichiers."""
	# Celles du cœur seulement, qui commencent par un chiffre : un plugin préfixe les siennes de son nom
	# (https://github.com/dascritch/machincast/issues/586).
	applied = connection.execute("SELECT count(*) FROM _yoyo_migration WHERE migration_id ~ '^[0-9]'").fetchone()
	if applied != (migration_count(),):
		apply_migrations(url_yoyo(*sample_database_parameters()))
	sequences = connection.execute(
		"SELECT sequencename FROM pg_sequences WHERE schemaname = 'public' ORDER BY 1"
	).fetchall()
	with connection.transaction():
		for table in PURGE_ORDER:
			connection.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(table)))
		for (sequence,) in sequences:
			connection.execute(sql.SQL("ALTER SEQUENCE {} RESTART").format(sql.Identifier(str(sequence))))


def authorisation_command(name: str) -> str:
	"""La commande qui autorise le compte à endosser les rôles, comme le fait install.sh."""
	role_list = []
	for role in Role:
		role_list.append(str(role))
	roles = ", ".join(role_list)
	return f"sudo -u postgres psql -c 'GRANT {roles} TO \"{name}\" WITH INHERIT FALSE, SET TRUE'"


def check_authorisations(connection: psycopg.Connection[tuple[object, ...]]) -> None:
	"""Ignore le scénario si le compte qui lance les tests ne peut pas endosser les rôles de MachinCast.

	Les tests ne créent jamais de compte PostgreSQL et n'attribuent jamais de rôle : le compte doit déjà y être
	autorisé, par install.sh ou par l'utilisateur postgres (https://github.com/dascritch/machincast/pull/72).
	"""
	roles = []
	for role in Role:
		roles.append(str(role))
	lines = connection.execute(
		"SELECT rolname FROM pg_roles WHERE rolname = ANY(%s) AND pg_has_role(current_user, oid, 'SET')", (roles,)
	).fetchall()
	line_set = set()
	for line in lines:
		line_set.add(str(line[0]))
	missing_list = sorted(set(roles) - line_set)
	if missing_list:
		count = connection.execute("SELECT current_user").fetchone()
		if count is not None:
			name = count[0]
		else:
			name = "?"
		pytest.skip(
			f"le compte {name} ne peut pas endosser {', '.join(missing_list)} : lancer ./install.sh, ou en tant que"
			f' postgres : GRANT {", ".join(roles)} TO "{name}" WITH INHERIT FALSE, SET TRUE'
		)

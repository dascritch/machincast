"""Export et réimportation de la base : Machin backup-db et Machin restore-db
(https://github.com/dascritch/machincast/issues/347), pour un plan de reprise d'activité.

	Machin backup-db [--backups REPERTOIRE | --external SUPPORT]
	Machin restore-db FICHIER

backup-db sauvegarde la base de production de la configuration, comme la première étape de Machin maintenance-db :
pg_dump de la version du serveur, en SQL texte (https://github.com/dascritch/machincast/issues/922), dans un fichier
daté du répertoire des sauvegardes (backup.directory, le répertoire personnel du compte par défaut ; --backups pour
un autre) : psql le rejoue, et un humain peut l'éditer avant de le réimporter. Avec --external, la sauvegarde, le
fichier de paramètres et le document de l'équipe vont dans un nouveau dossier d'un support externe
(machincast.external_backup, https://github.com/dascritch/machincast/issues/828).

restore-db réimporte une telle sauvegarde, sur ce poste ou sur un autre, dans une base de production vide, comme
install.sh vient de la créer ; une base qui n'est pas vide n'est jamais écrasée. Il vérifie d'abord le fichier : une
sauvegarde de MachinCast, qui a ses tables et le registre de ses migrations, d'une version qui n'est pas plus récente
que celle installée (aucune migration inconnue), qu'elle ait été éditée ou non. psql la rejoue en une seule
transaction : un échec laisse la base vide. Les objets reviennent au compte qui réimporte (--no-owner), avec les droits des rôles de MachinCast, que
le serveur doit déjà avoir. Puis les migrations qui manquent à une sauvegarde plus ancienne sont appliquées.

Codes de sortie : 0 si tout s'est bien passé, 1 sinon, 2 pour une configuration invalide.
"""

import argparse
import logging
import re
import subprocess
import tempfile
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path

import psycopg
from yoyo import read_migrations

from machincast import admin_queries, external_backup
from machincast.cli import launch
from machincast.configuration import Configuration
from machincast.database import MIGRATION_DIRECTORY
from machincast.i18n import _
from machincast.maintenance import BACKUP_DELAY, BackupFailure, back_up, server_version, tool, update_schema

BACKUP_EXECUTABLE = "Machin_backup-db"
BACKUP_DESCRIPTION = _("Backs up the MachinCast database into a dated file.")
RESTORE_EXECUTABLE = "Machin_restore-db"
RESTORE_DESCRIPTION = _("Restores a MachinCast backup into a new, empty database.")
FAILURE_CODE = 1
MIGRATIONS = "_yoyo_migration"
"""La table où yoyo note les migrations appliquées : une sauvegarde de MachinCast l'a, avec ses tables."""
TABLES = (MIGRATIONS, "sounds", "events")
"""Les tables qu'une sauvegarde de MachinCast contient forcément."""

CREATED_TABLE = re.compile(r"^CREATE TABLE public\.(\w+) ")
"""La ligne d'un script de pg_dump qui crée une table."""

# Nom explicite : lancé par son script, ce module garde le journal « machincast ».
log = logging.getLogger("machincast.backup")


class Refusal(Exception):
	"""La sauvegarde ne se réimporte pas : la base reste telle quelle."""


def backup_options(analyser: argparse.ArgumentParser) -> None:
	"""Où sauvegarder : un répertoire, ou un support externe."""
	places = analyser.add_mutually_exclusive_group()
	places.add_argument(
		"--backups",
		type=Path,
		metavar="REPERTOIRE",
		help=_("directory of the backup; by default backup.directory of the configuration"),
	)
	places.add_argument(
		"--external",
		type=Path,
		metavar="SUPPORT",
		help=_(
			"backs up the database, the parameters file and the “Your installation” document into a new directory of this"
			" USB key or external disk; never the sound files"
		),
	)


def run_backup(configuration: Configuration, options: argparse.Namespace) -> int:
	"""Sauvegarde la base de production ; le code de sortie, nul si elle est faite."""
	directory = Path((options.backups) or (configuration.backup.directory)).expanduser()
	try:
		if options.external is not None:
			external_backup.save(configuration, options.external)
		else:
			back_up(configuration, directory)
	except BackupFailure as error:
		log.error(_("backup impossible: {error}").format(error=error))
		return FAILURE_CODE
	return 0


def restore_options(analyser: argparse.ArgumentParser) -> None:
	analyser.add_argument("file", type=Path, metavar="FICHIER", help=_("backup made by Machin backup-db"))


def _program(name: str, configuration: Configuration) -> str:
	command = tool(name, server_version(configuration.database))
	if command is None:
		raise Refusal(_("{name} not found, install postgresql-client").format(name=name))
	return command


def _script(file: Path) -> Iterator[str]:
	"""Les lignes de la sauvegarde ; un fichier binaire s'y lit sans erreur, et n'a alors ni table ni migration."""
	with file.open(encoding="utf-8", errors="replace") as source:
		yield from source


def _tables(file: Path) -> set[str]:
	"""Les tables que le script crée."""
	found = set()
	for text in _script(file):
		created = CREATED_TABLE.match(text)
		if created is not None:
			found.add(created.group(1))
	return found


def recorded_migrations(file: Path) -> list[str]:
	"""Les migrations notées dans la sauvegarde, par leur identifiant ; lève Refusal pour un fichier qui n'est pas une
	sauvegarde de MachinCast."""
	tables = _tables(file)
	for table in TABLES:
		if table not in tables:
			raise Refusal(
				_("{file} is not a MachinCast backup: {reason}").format(
					file=file, reason=_("table {table} missing").format(table=table)
				)
			)
	return _copied_identifiers(_script(file))


def _copied_identifiers(script: Iterable[str]) -> list[str]:
	"""Les migration_id du COPY de la table des migrations, dans le script de la sauvegarde."""
	identifiers: list[str] = []
	column = -1
	for line in script:
		line = line.rstrip("\n")
		if line == "\\.":
			column = -1
		if (column >= 0) and (line != "\\."):
			identifiers.append(line.split("\t")[column])
		if line.startswith(f"COPY public.{MIGRATIONS} "):
			columns = line.split("(", 1)[1].split(")", 1)[0].split(", ")
			column = columns.index("migration_id")
	return identifiers


class Translation:
	"""Traduit, ligne à ligne, le script d'une sauvegarde d'avant un renommage de rôle : seules ses lignes de droits
	changent, jamais les données des COPY, même une valeur qui ressemblerait à un GRANT."""

	def __init__(self) -> None:
		self.copying = False

	def line(self, text: str) -> str:
		if self.copying:
			if text.rstrip("\n") == "\\.":
				self.copying = False
			return text
		if (text.startswith(admin_queries.COPY)) and (text.rstrip().endswith(admin_queries.COPY_FROM_STDIN)):
			self.copying = True
			return text
		if text.startswith(admin_queries.PRIVILEGES):
			for former, current in admin_queries.FORMER_ROLES.items():
				text = text.replace(former, current)
		return text


def _replay(psql: str, configuration: Configuration, file: Path) -> str | None:
	"""Le script de la sauvegarde, traduit (Translation), rejoué par psql en une seule transaction : un échec laisse la
	base vide. L'erreur, ou None."""
	database = configuration.database
	loading = [
		psql,
		"--no-psqlrc",
		"--quiet",
		"--single-transaction",
		"--set=ON_ERROR_STOP=1",
		f"--host={database.socket}",
		f"--dbname={database.production}",
		"--file=-",
	]
	with tempfile.TemporaryFile(mode="w+", encoding="utf-8") as errors:
		try:
			load = subprocess.Popen(loading, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=errors, text=True)
		except OSError as error:
			raise Refusal(str(error)) from error
		code = _feed(load, file)
		if code == 0:
			return None
		errors.seek(0)
		return (errors.read().strip()) or (_("psql ended with code {code}").format(code=code))


def _feed(load: "subprocess.Popen[str]", file: Path) -> int:
	"""Le script traduit, ligne à ligne, à psql ; son code de sortie."""
	assert load.stdin is not None
	translation = Translation()
	try:
		for text in _script(file):
			load.stdin.write(translation.line(text))
		load.stdin.close()
	except BrokenPipeError:
		# psql s'est arrêté sur une erreur, qu'il a écrite.
		pass
	try:
		return load.wait(timeout=BACKUP_DELAY)
	except subprocess.TimeoutExpired as error:
		load.kill()
		raise Refusal(str(error)) from error


def _known_migrations() -> set[str]:
	known = set()
	for migration in read_migrations(str(MIGRATION_DIRECTORY)):
		known.add(migration.id)
	return known


def _check_empty(configuration: Configuration) -> None:
	"""La base de production ne doit rien contenir : ni table, ni séquence, ni vue dans son schéma public."""
	database = configuration.database
	with psycopg.connect(host=str(database.socket), dbname=database.production) as connection:
		relations = admin_queries.public_relations(connection)
	if relations != 0:
		raise Refusal(
			_(
				"database {production} is not empty: a backup is only restored into a new database, as install.sh"
				" creates it"
			).format(production=database.production)
		)


def restore(configuration: Configuration, file: Path) -> None:
	"""Vérifie la sauvegarde et la base, réimporte, puis applique les migrations qui manquent ; lève Refusal,
	psycopg.Error."""
	database = configuration.database
	if not file.is_file():
		raise Refusal(_("{file} not found").format(file=file))
	unknown = sorted(set(recorded_migrations(file)) - _known_migrations())
	if unknown:
		raise Refusal(
			_(
				"{file} comes from a newer version of MachinCast (unknown migrations: {migrations}): update MachinCast"
				" first"
			).format(file=file, migrations=", ".join(unknown))
		)
	_check_empty(configuration)
	log.info(_("restoring {file} into database {production}").format(file=file, production=database.production))
	error = _replay(_program("psql", configuration), configuration, file)
	if error is not None:
		raise Refusal(
			_("restoring failed, database {production} left empty: {error}").format(
				production=database.production, error=error
			)
		)
	log.info(_("restoring done"))
	update_schema(configuration)


def run_restore(configuration: Configuration, options: argparse.Namespace) -> int:
	"""Réimporte la sauvegarde ; le code de sortie, nul si elle est réimportée et à jour."""
	try:
		restore(configuration, Path(options.file).expanduser().absolute())
	except Refusal as refusal:
		log.error(str(refusal))
		return FAILURE_CODE
	except psycopg.OperationalError as error:
		log.error(
			_("database unreachable ({production}): {error}").format(
				production=configuration.database.production, error=error
			)
		)
		return FAILURE_CODE
	except psycopg.Error as error:
		log.error(_("database error: {error}").format(error=error))
		return FAILURE_CODE
	return 0


def backup_main(arguments: Sequence[str] | None = None) -> int:
	return launch(BACKUP_EXECUTABLE, BACKUP_DESCRIPTION, arguments, run_backup, backup_options)


def restore_main(arguments: Sequence[str] | None = None) -> int:
	return launch(RESTORE_EXECUTABLE, RESTORE_DESCRIPTION, arguments, run_restore, restore_options)

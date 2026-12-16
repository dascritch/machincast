"""La reprise d'activité de Machin prepare (https://github.com/dascritch/machincast/issues/372).

Un installateur qui a suivi le plan de reprise d'activité (P.R.A.) a sauvegardé son machincast.toml, une sauvegarde de
la base et ses sonores. Sur une installation neuve, sans aucune donnée (fresh), l'assistant lui fait remettre le fichier
et la sauvegarde : run les installe, dit ce qui est repris (Recap) et ce qui manque sur le disque (Gap), sans toucher
un fichier sonore. Le [database] de l'installation reste celui du poste, que le fichier repris a pu écrire pour un
autre. start_over vide la base et la remet à neuf, pour un cas d'usage vierge, ou pour --reset.
"""

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import psycopg
import tomlkit

from machincast import backup, created_files
from machincast.configuration import Configuration, InvalidConfiguration, load
from machincast.database import Role, apply_migrations, open_connection, url_yoyo
from machincast.prepare import queries
from machincast.shared import parameters

log = logging.getLogger(__name__)


class RecoveryError(Exception):
	"""Ce que la reprise n'a pas pu faire, dit pour l'installateur."""


@dataclass(frozen=True)
class Gap:
	"""Un répertoire de banque qui manque, ou dont des sonores actifs manquent ; missing est le nombre de ceux-là."""

	bank: str
	directory: str
	missing: int
	absent: bool
	"""Le répertoire lui-même n'existe pas."""


@dataclass(frozen=True)
class Recap:
	"""Ce que la reprise a installé."""

	radio_name: str
	password_lost: bool
	"""La clé parameters.key du fichier ne déchiffre pas les secrets de la base : les mots de passe sont perdus."""
	events: tuple[str, ...]
	"""Les noms des événements récurrents."""
	banks: tuple[tuple[str, int], ...]
	"""Les banques, et leur nombre de sonores actifs et sains."""


@dataclass(frozen=True)
class Outcome:
	recap: Recap
	gaps: tuple[Gap, ...]
	configuration: Configuration
	"""Le fichier de configuration repris : ses plugins activés et ses sorties son."""


class Resumption(Protocol):
	"""Ce que l'assistant demande à la reprise ; Recovery en est l'implémentation, les tests en ont une autre."""

	def run(self, imported: Path, dump: Path) -> Outcome: ...

	def start_over(self) -> None: ...

	def relocate(self, old: str, new: str) -> tuple[Gap, ...]: ...


def install_parameters(target: Path, imported: Path) -> None:
	"""Le fichier repris remplace machincast.toml, avec le [database] de l'installation ; il doit être de MachinCast."""
	document = tomlkit.parse(imported.read_text(encoding="utf-8"))
	current = tomlkit.parse(target.read_text(encoding="utf-8"))
	if "database" in current:
		document["database"] = current["database"]
	created_files.write_text(target, tomlkit.dumps(document))


def password_lost(connection: psycopg.Connection[tuple[object, ...]], key: str | None) -> bool:
	"""Un secret de la base ne se déchiffre pas avec cette clé."""
	try:
		for scope in queries.secret_scopes(connection):
			parameters.read_scope(connection, scope, key)
	except parameters.WrongSecretKey:
		return True
	return False


def gaps(connection: psycopg.Connection[tuple[object, ...]]) -> tuple[Gap, ...]:
	"""Les répertoires des banques absents, ou sans certains des sonores actifs de la base."""
	found = []
	for bank, directory in queries.bank_directories(connection):
		locations = queries.active_locations(connection, directory)
		absent = not Path(directory).is_dir()
		missing = len([location for location in locations if (absent) or (not Path(location).is_file())])
		if (absent) or (missing > 0):
			found.append(Gap(bank, directory, missing, absent))
	return tuple(found)


class Recovery:
	"""La reprise sur la base de production de cette installation."""

	def __init__(self, configuration: Configuration) -> None:
		self.configuration = configuration

	def _connect(self) -> psycopg.Connection[tuple[object, ...]]:
		database = self.configuration.database
		return open_connection(database.socket, database.production, Role.INTERFACE)

	def fresh(self) -> bool:
		"""Une installation neuve : la base est jointe et sans donnée ; sinon, aucune reprise n'est proposée."""
		try:
			with self._connect() as connection:
				return queries.is_fresh(connection)
		except psycopg.Error:
			return False

	def offered(self) -> "Recovery | None":
		"""Cette reprise, si l'installation est neuve ; sinon aucune."""
		if self.fresh():
			return self
		return None

	def _wipe(self) -> None:
		"""Le schéma public se recrée comme dans une base neuve, sans table, par le compte propriétaire de la base."""
		database = self.configuration.database
		with psycopg.connect(host=str(database.socket), dbname=database.production, autocommit=True) as connection:
			connection.execute("DROP SCHEMA public CASCADE")
			connection.execute("CREATE SCHEMA public AUTHORIZATION pg_database_owner")
			connection.execute("GRANT USAGE ON SCHEMA public TO PUBLIC")

	def _migrate(self) -> None:
		database = self.configuration.database
		apply_migrations(url_yoyo(database.socket, database.production))

	def start_over(self) -> None:
		"""La base, vide de tout, revient à neuf : son schéma, sans donnée."""
		self._wipe()
		self._migrate()

	def run(self, imported: Path, dump: Path) -> Outcome:
		"""Installe le fichier et la sauvegarde, et dit ce qui est repris ; lève RecoveryError, la base remise à
		neuf."""
		try:
			parameters_file = load(imported)
		except InvalidConfiguration as error:
			raise RecoveryError(str(error)) from error
		self._wipe()
		try:
			backup.restore(self.configuration, dump)
		except (backup.Refusal, psycopg.Error) as error:
			self._migrate()
			raise RecoveryError(str(error)) from error
		install_parameters(self.configuration.path, imported)
		with self._connect() as connection:
			recap = Recap(
				parameters_file.metadata.public_text,
				password_lost(connection, parameters_file.parameters.key),
				tuple(queries.recurring_events(connection)),
				tuple(queries.banks_with_counts(connection)),
			)
			return Outcome(recap, gaps(connection), parameters_file)

	def relocate(self, old: str, new: str) -> tuple[Gap, ...]:
		"""Le répertoire d'une banque prend une autre place ; ce qui manque encore."""
		with self._connect() as connection:
			queries.relocate(connection, old, new)
			return gaps(connection)


def blank_parameters(path: Path) -> None:
	"""machincast.toml revient à neuf, avec le seul [database] du poste ; refusé s'il n'est pas dans la liste des fichiers
	de MachinCast (created_files.NotCreatedByMachinCast)."""
	document = tomlkit.document()
	current = tomlkit.parse(path.read_text(encoding="utf-8"))
	if "database" in current:
		document["database"] = current["database"]
	created_files.write_text(path, tomlkit.dumps(document))

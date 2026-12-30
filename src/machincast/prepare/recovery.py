"""La reprise d'activité de Machin prepare (https://github.com/dascritch/machincast/issues/372).

Un installateur qui a suivi le plan de reprise d'activité (P.R.A.) a sauvegardé son machincast.toml, une sauvegarde de
la base et ses sonores. Sur une installation neuve, sans aucune donnée (fresh), l'assistant lui fait remettre le fichier
et la sauvegarde : run les installe, dit ce qui manque sur le disque (Gap), sans toucher
un fichier sonore. Le [database] de l'installation reste celui du poste, que le fichier repris a pu écrire pour un
autre. start_over vide la base et la remet à neuf, pour un cas d'usage vierge, ou pour --reset.
"""

from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

import tomlkit

from machincast import created_files
from machincast.configuration import Configuration, InvalidConfiguration, load
from machincast.prepare.prepare_repository import PrepareRepository, RepositoryError


class RecoveryError(Exception):
	"""Ce que la reprise n'a pas pu faire, dit pour l'installateur."""


@dataclass(frozen=True)
class Gap:
	"""Un répertoire de banque dont des sonores actifs manquent sur le disque ; missing est le nombre de ceux-là."""

	bank: str
	directory: str
	missing: int


@dataclass(frozen=True)
class Outcome:
	gaps: tuple[Gap, ...]
	configuration: Configuration
	"""Le fichier de configuration repris : ses plugins activés et ses sorties son."""


class Resumption(Protocol):
	"""Ce que l'assistant demande à la reprise ; Recovery en est l'implémentation, les tests en ont une autre."""

	def run(self, imported: Path, dump: Path) -> Outcome: ...


class Rehearsal:
	"""La reprise à blanc du mode test : elle lit le fichier repris et ne touche ni la base ni machincast.toml."""

	def run(self, imported: Path, dump: Path) -> Outcome:
		try:
			return Outcome(gaps=(), configuration=load(imported))
		except InvalidConfiguration as error:
			raise RecoveryError(str(error)) from error


def install_parameters(target: Path, imported: Path) -> None:
	"""Le fichier repris remplace machincast.toml, avec le [database] de l'installation ; il doit être de MachinCast."""
	document = tomlkit.parse(imported.read_text(encoding="utf-8"))
	current = tomlkit.parse(target.read_text(encoding="utf-8"))
	if "database" in current:
		document["database"] = current["database"]
	created_files.write_text(target, tomlkit.dumps(document))


def gaps(repository: PrepareRepository) -> tuple[Gap, ...]:
	"""Les répertoires des banques dont des sonores actifs de la base manquent sur le disque."""
	missing = Counter(
		(active.bank, active.directory) for active in repository.active_files() if not Path(active.file).is_file()
	)
	return tuple(Gap(bank=bank, directory=directory, missing=count) for (bank, directory), count in missing.items())


class Recovery:
	"""La reprise sur la base de production de cette installation."""

	def __init__(self, configuration: Configuration, repository: PrepareRepository) -> None:
		self.configuration = configuration
		self.repository = repository

	def fresh(self) -> bool:
		"""Une installation neuve : la base est jointe et sans donnée ; sinon, aucune reprise n'est proposée."""
		return self.repository.is_fresh()

	def offered(self) -> "Recovery | None":
		"""Cette reprise, si l'installation est neuve ; sinon aucune."""
		if self.fresh():
			return self
		return None

	def start_over(self) -> None:
		"""La base, vide de tout, revient à neuf : son schéma, sans donnée."""
		self.repository.start_over()

	def run(self, imported: Path, dump: Path) -> Outcome:
		"""Installe le fichier et la sauvegarde, et dit ce qui est repris ; lève RecoveryError, la base remise à
		neuf."""
		try:
			parameters_file = load(imported)
			self.repository.restore(dump)
		except (InvalidConfiguration, RepositoryError) as error:
			raise RecoveryError(str(error)) from error
		install_parameters(self.configuration.path, imported)
		return Outcome(gaps=gaps(self.repository), configuration=parameters_file)


def blank_parameters(path: Path) -> None:
	"""machincast.toml revient à neuf, avec le seul [database] du poste ; refusé s'il n'est pas dans la liste des fichiers
	de MachinCast (created_files.NotCreatedByMachinCast)."""
	document = tomlkit.document()
	current = tomlkit.parse(path.read_text(encoding="utf-8"))
	if "database" in current:
		document["database"] = current["database"]
	created_files.write_text(path, tomlkit.dumps(document))

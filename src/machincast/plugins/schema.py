"""Le schéma SQL d'un plugin : ses migrations, ses droits (https://github.com/dascritch/machincast/issues/586).

Les migrations d'un plugin sont dans plugins/<nom>/migrations/, au format de celles du cœur (yoyo-migrations) :
<nom>.NNNN.<sujet>.sql et son annulation <nom>.NNNN.<sujet>.rollback.sql. Préfixés du nom du plugin, leurs
identifiants ne croisent jamais ceux du cœur, ni ceux d'un autre plugin, dans la table _yoyo_migration ; appliquer ou
annuler celles d'un plugin ne touche à aucune autre.

- Chaque table, vue, séquence ou type qu'il crée commence par prefix(nom) : « cartwall__buttons » pour le plugin
  « cartwall » (https://github.com/dascritch/machincast/issues/348) ; problems le vérifie.
- Une table d'un plugin ne désigne que les tables du cœur, jamais l'inverse : le cœur ignore ses plugins.
- Ses tables ne sont créées que par son install.sh (https://github.com/dascritch/machincast/issues/587), qui lance
  machincast.plugins.installation : la validation des paramètres du service qui l'activent, ou le install.sh du
  service, le lancent ; jamais Machin maintenance-db.
- Une fois ses migrations appliquées, seuls les rôles des binaires où il s'accroche ont des droits (machincast.plugins.ROLES).
  Un plugin qui quitte un binaire les retire à son rôle par un REVOKE, dans une nouvelle migration ; problems dit ceux
  qui restent, et install refuse alors le plugin.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass
from itertools import product
from pathlib import Path

from yoyo import get_backend, read_migrations

from machincast.i18n import _
from machincast.plugins import ROLES
from machincast.plugins.manifest import Manifest

DIRECTORY = "migrations"
ROLLBACK = ".rollback.sql"
INSTALL = "install.sh"
ORDER = re.compile(
	r"\b(GRANT|REVOKE)\b([^;]*?)(?:\bON\b([^;]*?))?\b(?:TO|FROM)\b\s+([^;]+);", re.IGNORECASE | re.DOTALL
)
"""Un GRANT ou un REVOKE : ses droits, ce sur quoi ils portent, sauf pour l'appartenance à un rôle, et ses rôles."""
PRIVILEGE = re.compile(r"([a-z_]+)[a-z_ ]*(?:\(([^)]*)\))?", re.IGNORECASE)
"""Un droit, « SELECT », « ALL PRIVILEGES » ou « UPDATE (deleted_at) », et ses colonnes."""
COMMENT = re.compile(r"--[^\n]*")
CREATED = re.compile(
	r"\bCREATE\s+(?:OR\s+REPLACE\s+)?(?:UNLOGGED\s+|TEMP(?:ORARY)?\s+|MATERIALIZED\s+)?(?:TABLE|VIEW|SEQUENCE|TYPE)\s+"
	r"(?:IF\s+NOT\s+EXISTS\s+)?(?:\"?public\"?\.)?\"?([A-Za-z_][A-Za-z0-9_]*)",
	re.IGNORECASE,
)
"""Ce qu'une migration crée, table, vue, séquence ou type : son nom, sans le schéma public."""


def directory(plugin: Path) -> Path:
	return plugin / DIRECTORY


def files(plugin: Path) -> list[Path]:
	"""Les migrations du plugin, sans leurs annulations, dans l'ordre."""
	found: list[Path] = []
	if not directory(plugin).is_dir():
		return found
	for path in sorted(directory(plugin).glob("*.sql")):
		if not path.name.endswith(ROLLBACK):
			found.append(path)
	return found


def identifiers(plugin: Path) -> list[str]:
	"""Les identifiants des migrations du plugin, ceux que yoyo note quand il les applique : leur nom, sans .sql."""
	found = []
	for path in files(plugin):
		found.append(path.name.removesuffix(".sql"))
	return found


def _roles(manifest: Manifest) -> set[str]:
	roles = set()
	for binary in manifest.binaries:
		roles.add(str(ROLES[binary]))
	return roles


@dataclass(frozen=True)
class Right:
	"""Un droit d'un rôle, sur une table, et sur une seule de ses colonnes si column la nomme."""

	role: str
	privilege: str
	table: str
	column: str

	def covers(self, other: "Right") -> bool:
		"""Retirer celui-ci retire l'autre : la table entière avec ses colonnes, ALL avec chaque droit."""
		return (
			(self.role == other.role)
			and (self.table == other.table)
			and (self.privilege in ("ALL", other.privilege))
			and (self.column in ("", other.column))
		)

	def __str__(self) -> str:
		text = self.privilege
		if self.column != "":
			text += f" ({self.column})"
		if self.table != "":
			text += f" ON {self.table}"
		return text


def _names(text: str) -> list[str]:
	"""Les noms d'une liste, sans guillemets, ni « TABLE », ni le schéma public."""
	names = []
	for name in text.replace('"', "").lower().split(","):
		names.append(" ".join(name.split()).removeprefix("table ").removeprefix("public."))
	return names


def _privileges(text: str) -> list[tuple[str, str]]:
	"""Chaque droit d'une liste, avec chacune de ses colonnes ; vide, toute la table."""
	found = []
	for name, columns in PRIVILEGE.findall(text):
		for column in _names(columns):
			found.append((name.upper(), column))
	return found


def _rights(text: str) -> Iterator[tuple[bool, Right]]:
	"""Chaque droit que donne (vrai) ou retire (faux) un script à un rôle de MachinCast, dans l'ordre."""
	for verb, privileges, tables, roles in ORDER.findall(COMMENT.sub("", text)):
		for role, table, (privilege, column) in product(_names(roles), _names(tables), _privileges(privileges)):
			if role.startswith("machincast_"):
				yield verb.lower() == "grant", Right(role.split()[0], privilege, table, column)


def kept_rights(plugin: Path) -> dict[Right, str]:
	"""Les droits en place une fois les migrations du plugin appliquées, et celle qui les donne : une migration peut retirer
	ceux d'une précédente, quand le plugin quitte un binaire (https://github.com/dascritch/machincast/issues/1124)."""
	kept: dict[Right, str] = {}
	for path in files(plugin):
		for given, right in _rights(path.read_text(encoding="utf-8")):
			if given:
				kept[right] = path.name
			else:
				kept = {known: name for known, name in kept.items() if not right.covers(known)}
	return kept


def _residual(plugin: Path, allowed: set[str]) -> list[str]:
	"""Ce que les migrations laissent au rôle d'un binaire où le plugin ne s'accroche pas, ou plus."""
	left: dict[tuple[str, str], list[str]] = {}
	for right, name in kept_rights(plugin).items():
		if right.role not in allowed:
			left.setdefault((name, right.role), []).append(str(right))
	found = []
	for (name, role), rights in left.items():
		found.append(
			_(
				"migration {file}: it leaves {role}, the role of a binary it does not hook into, rights that a later"
				" migration must revoke: {rights}"
			).format(file=name, role=role, rights=", ".join(rights))
		)
	return found


def prefix(name: str) -> str:
	"""Le début du nom de chaque table d'un plugin : son nom, un tiret devenu « _ », puis « __ »."""
	return name.replace("-", "_") + "__"


def problems(plugin: Path, manifest: Manifest) -> list[str]:
	"""Ce qui empêche d'appliquer les migrations du plugin : un nom de fichier sans son préfixe, une table sans le sien,
	une annulation qui manque, un droit laissé au rôle d'un binaire où il ne s'accroche pas, un install.sh qui manque."""
	found = []
	allowed = _roles(manifest)
	if (files(plugin) != []) and (not (plugin / INSTALL).is_file()):
		found.append(_("its migrations have no {script}, which creates its tables").format(script=INSTALL))
	for path in files(plugin):
		for created in CREATED.findall(path.read_text(encoding="utf-8")):
			if not created.lower().startswith(prefix(manifest.name)):
				found.append(
					_("migration {file}: the table “{table}” starts with “{prefix}”").format(
						file=path.name, table=created, prefix=prefix(manifest.name)
					)
				)
		if not path.name.startswith(f"{manifest.name}."):
			found.append(
				_("migration {file}: its name starts with “{name}.”").format(file=path.name, name=manifest.name)
			)
		rollback = path.with_name(path.name.removesuffix(".sql") + ROLLBACK)
		if not rollback.is_file():
			found.append(
				_("migration {file}: its cancellation {rollback} is missing").format(
					file=path.name, rollback=rollback.name
				)
			)
	return [*found, *_residual(plugin, allowed)]


def _migrations(plugin: Path) -> object:
	return read_migrations(str(directory(plugin)))


def pending(url: str, plugin: Path) -> list[str]:
	"""Les identifiants des migrations du plugin pas encore appliquées."""
	if files(plugin) == []:
		return []
	with get_backend(url) as backend:
		missing = backend.to_apply(_migrations(plugin))
	identifiers = []
	for migration in missing:
		identifiers.append(str(migration.id))
	return identifiers


def applied(url: str, plugin: Path) -> list[str]:
	"""Les identifiants des migrations du plugin appliquées."""
	if files(plugin) == []:
		return []
	with get_backend(url) as backend:
		present = backend.to_rollback(_migrations(plugin))
	identifiers = []
	for migration in present:
		identifiers.append(str(migration.id))
	return identifiers


def apply(url: str, plugin: Path) -> int:
	"""Applique les migrations du plugin qui manquent ; leur nombre."""
	if files(plugin) == []:
		return 0
	with get_backend(url) as backend, backend.lock():
		missing = backend.to_apply(_migrations(plugin))
		backend.apply_migrations(missing)
	return len(missing)


def cancel(url: str, plugin: Path) -> int:
	"""Annule les migrations du plugin, dans l'ordre inverse ; leur nombre. Celles du cœur et des autres plugins
	restent."""
	if files(plugin) == []:
		return 0
	with get_backend(url) as backend, backend.lock():
		present = backend.to_rollback(_migrations(plugin))
		backend.rollback_migrations(present)
	return len(present)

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
	r"\b(grant|revoke)\b([^;]*?)(?:\bon\b([^;]*?))?\b(?:to|from)\b([\w\s,]+?)(?:\b(?:cascade|restrict|with|granted)\b[^;]*)?;"
)
"""Un GRANT ou un REVOKE, en minuscules : ses droits, ce sur quoi ils portent, sauf pour l'appartenance à un rôle, et ses
rôles."""
PRIVILEGE = re.compile(r"[a-z_]+(?:\s+[a-z_]+)*(?:\s*\([^)]*\))?")
"""Un droit, « select », ou « update (jour, heure) », avec ses colonnes."""
ALL = re.compile(r"\ball(\s+privileges)?\b")
EVERY = "select, insert, update, delete, truncate, references, trigger, maintain"
"""Ce que « ALL PRIVILEGES » donne ou retire sur une table."""
IGNORED = re.compile(r"--[^\n]*|\"|\btable\b|\bpublic\.")
"""Ce qui ne change rien à un droit : un commentaire, des guillemets, « TABLE », le schéma public."""
COMMA = re.compile(r"\s*,\s*")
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


def _rights(text: str) -> Iterator[tuple[str, tuple[str, str, str]]]:
	"""Chaque « grant » ou « revoke » d'un script, dans l'ordre, et le droit qu'il donne ou retire : à quel rôle, sur quelle
	table, et lequel."""
	for verb, privileges, tables, roles in ORDER.findall(IGNORED.sub("", text.lower())):
		listed = PRIVILEGE.findall(ALL.sub(EVERY, privileges))
		for right in product(COMMA.split(roles.strip()), COMMA.split(tables.strip()), listed):
			yield verb, right


def kept_rights(plugin: Path) -> dict[tuple[str, str, str], str]:
	"""Les droits en place une fois les migrations du plugin appliquées, et celle qui les donne : une migration peut retirer
	ceux d'une précédente, quand le plugin quitte un binaire (https://github.com/dascritch/machincast/issues/1124). Un REVOKE
	reprend les colonnes de son GRANT."""
	kept: dict[tuple[str, str, str], str] = {}
	for path in files(plugin):
		for verb, right in _rights(path.read_text(encoding="utf-8")):
			kept.pop(right, None)
			if verb == "grant":
				kept[right] = path.name
	return kept


def _left_behind(plugin: Path, manifest: Manifest) -> list[str]:
	"""Les droits que les migrations laissent au rôle d'un binaire où le plugin ne s'accroche pas, ou plus."""
	foreign = {str(role) for binary, role in ROLES.items() if binary not in manifest.binaries}
	found = []
	for (role, table, right), name in kept_rights(plugin).items():
		if role in foreign:
			found.append(
				_(
					"migration {file}: it leaves {role}, the role of a binary it does not hook into, a right that a later"
					" migration must revoke: {right} ON {table}"
				).format(file=name, role=role, right=right.upper(), table=table)
			)
	return found


def prefix(name: str) -> str:
	"""Le début du nom de chaque table d'un plugin : son nom, un tiret devenu « _ », puis « __ »."""
	return name.replace("-", "_") + "__"


def problems(plugin: Path, manifest: Manifest) -> list[str]:
	"""Ce qui empêche d'appliquer les migrations du plugin : un nom de fichier sans son préfixe, une table sans le sien,
	une annulation qui manque, un droit laissé au rôle d'un binaire où il ne s'accroche pas, un install.sh qui manque."""
	found = []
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
	return [*found, *_left_behind(plugin, manifest)]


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

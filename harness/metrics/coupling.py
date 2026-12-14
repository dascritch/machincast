"""Couplage d'une classe : fan-out et CBO.

Fan-out : le nombre de types (classes) dont la classe dépend, en regardant ce qu'elle importe ou définit à côté d'elle.
CBO (Coupling Between Objects) : le fan-out plus le fan-in, c'est-à-dire tous les types couplés à la classe, dans un sens
ou dans l'autre. Une classe peut avoir peu de dépendances et être utilisée partout : le CBO la montre, pas le fan-out.

Limites assumées : on lit les noms, on ne résout pas les types (pas d'inférence). Un type n'est compté que si son nom
est en CapWords (la convention PEP 8) : les fonctions et les constantes importées ne comptent pas. La bibliothèque
standard et les bibliothèques tierces du projet sont exclues : c'est le socle, il ne dit rien du découpage du code.
Les annotations écrites en chaîne ("Product") ne sont pas lues.
"""

import ast
import sys
from collections.abc import Mapping
from dataclasses import dataclass

from harness.metrics.classes import top_level_classes
from harness.metrics.sources import SourceFile
from harness.scope import FOUNDATION_MODULES

type ImportTable = dict[str, str]

_MAX_REEXPORT_DEPTH = 5


@dataclass(frozen=True)
class Coupling:
	fan_out: int
	cbo: int
	dependencies: frozenset[str]


def measure(sources: list[SourceFile]) -> dict[str, Coupling]:
	"""Le couplage de chaque classe de premier niveau, par nom qualifié (`machincast.player.engine.Engine`)."""
	tables: dict[str, ImportTable] = {}
	for source in sources:
		tables[source.module] = _import_table(source)
	outgoing: dict[str, set[str]] = {}
	for source in sources:
		for cls in top_level_classes(source.tree):
			name = f"{source.module}.{cls.name}"
			found = _dependencies(source, cls, tables[source.module])
			resolved = _resolve_all(found, tables)
			resolved.discard(name)
			outgoing[name] = resolved
	couplings: dict[str, Coupling] = {}
	for name in outgoing:
		targets = set(outgoing[name])
		for other in outgoing:
			if name in outgoing[other]:
				targets.add(other)
		couplings[name] = Coupling(len(outgoing[name]), len(targets), frozenset(outgoing[name]))
	return couplings


def _import_table(source: SourceFile) -> ImportTable:
	"""Nom lié dans le module, vers le nom qualifié de ce qu'il désigne."""
	table: ImportTable = {}
	for node in ast.walk(source.tree):
		if isinstance(node, ast.Import):
			_add_import(node, table)
		if isinstance(node, ast.ImportFrom):
			_add_import_from(source, node, table)
	return table


def _add_import(node: ast.Import, table: ImportTable) -> None:
	for alias in node.names:
		if alias.asname is None:
			table[alias.name.split(".")[0]] = alias.name.split(".")[0]
		else:
			table[alias.asname] = alias.name


def _add_import_from(source: SourceFile, node: ast.ImportFrom, table: ImportTable) -> None:
	base = absolute_module(source, node)
	for alias in node.names:
		if alias.name != "*":
			if alias.asname is None:
				table[alias.name] = f"{base}.{alias.name}"
			else:
				table[alias.asname] = f"{base}.{alias.name}"


def absolute_module(source: SourceFile, node: ast.ImportFrom) -> str:
	if node.level == 0:
		return node.module or ""
	package = source.module.split(".")
	if not source.is_package:
		package = package[:-1]
	package = package[: len(package) - (node.level - 1)]
	module = node.module or ""
	return ".".join([*package, *module.split(".")])


def _is_type_name(name: str) -> bool:
	"""CapWords : une majuscule en tête, et pas une CONSTANTE."""
	return (name[:1].isupper()) and (not name.isupper())


def _is_foundation(qualified: str) -> bool:
	"""La bibliothèque standard et les bibliothèques tierces du projet : le socle, qui ne compte pas dans le couplage."""
	root = qualified.split(".")[0]
	return (root in sys.stdlib_module_names) or (root in FOUNDATION_MODULES)


def _dependencies(source: SourceFile, cls: ast.ClassDef, table: ImportTable) -> set[str]:
	local_classes = set()
	for other in top_level_classes(source.tree):
		if other.name != cls.name:
			local_classes.add(other.name)
	found: set[str] = set()
	for node in ast.walk(cls):
		if (isinstance(node, ast.Name)) and (isinstance(node.ctx, ast.Load)):
			_add_name(node, source, table, local_classes, found)
		if (isinstance(node, ast.Attribute)) and (isinstance(node.value, ast.Name)) and (node.value.id in table):
			found.add(f"{table[node.value.id]}.{node.attr}")
	dependencies: set[str] = set()
	for name in found:
		if _is_type_name(name.rsplit(".", 1)[-1]) and (not _is_foundation(name)):
			dependencies.add(name)
	return dependencies


def _add_name(node: ast.Name, source: SourceFile, table: ImportTable, local_classes: set[str], found: set[str]) -> None:
	if node.id in table:
		found.add(table[node.id])
	if node.id in local_classes:
		found.add(f"{source.module}.{node.id}")


def _resolve_all(names: set[str], tables: Mapping[str, ImportTable]) -> set[str]:
	resolved: set[str] = set()
	for name in names:
		resolved.add(_resolve(name, tables))
	return resolved


def _resolve(name: str, tables: Mapping[str, ImportTable], depth: int = 0) -> str:
	"""Suit les ré-exports : `machincast.player.Engine` (via `player/__init__.py`) devient `...player.engine.Engine`."""
	module, _, member = name.rpartition(".")
	target = tables.get(module, {}).get(member)
	if (target is None) or (target == name) or (depth >= _MAX_REEXPORT_DEPTH):
		return name
	return _resolve(target, tables, depth + 1)

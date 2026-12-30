"""Où le code s'écarte de nos règles d'architecture (doc/fr/regles/architecture.md), à la façon d'ArchUnit
(https://github.com/dascritch/machincast/issues/1160).

`python -m harness.architecture`

Le code se lit par ast, sans l'exécuter. Chaque règle vérifiable a un numéro, celui de la page, et une fonction qui
rend ses écarts. Une règle bloquante n'en a plus, et n'en accepte plus ; les autres avertissent, et leur liste est ce
qui reste à refactoriser : elles n'en acceptent pas plus que leur référence (harness/baseline.py,
https://github.com/dascritch/machincast/issues/906). tests/socle/test_architecture.py les joue toutes.

RULES lit chaque fichier seul ; IMPORT_RULES suit les imports de proche en proche, et demande grimp
(https://github.com/dascritch/machincast/issues/1199).
"""

import argparse
import ast
import functools
import itertools
import re
import sys
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

from harness import baseline
from harness.dependencies import Import, Imports, Told, loops, module_of, package_of, passing_by, repository, told
from harness.player_plugins import module_state, played_modules, player_internals, started_threads
from harness.source_code import CORE, ROOT, Gap, Source, calls, functions, imported, source_paths

BINARIES = ("player", "cast", "indexer", "webserver", "interface")
"""Les paquets qui sont chacun un programme : ils ne s'importent pas entre eux."""
SCREENS = ("interface", "prepare")
"""Les paquets qui ont des écrans, donc Qt."""

type Finder = Callable[[Source], Iterator[Gap]]
type WholeFinder = Callable[[Sequence[Source]], Iterator[Gap]]


@dataclass(frozen=True)
class Rule:
	"""Une règle de la page, par son numéro ; bloquante quand le code la suit partout."""

	key: str
	number: int
	text: str
	find: Finder | None = None
	blocking: bool = False
	find_all: WholeFinder | None = None

	def gaps(self, sources: Sequence[Source]) -> list[Gap]:
		if self.find_all is not None:
			return list(self.find_all(sources))
		found: list[Gap] = []
		find = self.find
		if find is not None:
			for source in sources:
				found.extend(find(source))
		return found


@dataclass(frozen=True)
class ImportRule:
	"""Une règle lue dans tous les imports à la fois : une chaîne d'imports est l'écart du module qui la commence."""

	key: str
	number: int
	text: str
	find: Callable[[Sequence[Import]], list[Told]]
	blocking: bool = False

	def gaps(self, sources: Sequence[Source]) -> list[Gap]:
		paths = {module_of(source.path): source.path for source in sources}
		return [Gap(paths[one.module], one.line, one.text) for one in self.find(repository())]


def _touches_base(name: str) -> bool:
	return (
		(name.split(".")[0] == "psycopg") or (name.startswith("machincast.database.")) or ("queries" in name.split("."))
	)


def base_imports(source: Source) -> Iterator[Gap]:
	"""Un écart par fichier : c'est lui qu'il faut découpler."""
	if (source.is_adapter) or (source.is_entry_point):
		return
	for line, name in imported(source.tree):
		if _touches_base(name):
			yield Gap(source.path, line, f"importe {name}")
			return


def connection_parameters(source: Source) -> Iterator[Gap]:
	if (source.is_adapter) or (source.is_entry_point):
		return
	for function in functions(source.tree):
		arguments = (*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs)
		if "connection" in [argument.arg for argument in arguments]:
			yield Gap(source.path, function.lineno, f"{function.name}() prend une connexion")


def _names_connection(node: ast.expr) -> bool:
	return ((isinstance(node, ast.Name)) and (node.id == "connection")) or (
		(isinstance(node, ast.Attribute)) and (node.attr == "connection")
	)


def optional_connections(source: Source) -> Iterator[Gap]:
	if source.is_adapter:
		return
	for node in ast.walk(source.tree):
		if (isinstance(node, ast.Compare)) and (_names_connection(node.left)):
			compared = node.comparators[0]
			if (isinstance(compared, ast.Constant)) and (compared.value is None):
				yield Gap(source.path, node.lineno, "teste si la connexion existe")


def raw_rows(source: Source) -> Iterator[Gap]:
	if not source.is_adapter:
		return
	for function in functions(source.tree):
		if (function.returns is not None) and ("TupleRow" in ast.unparse(function.returns)):
			yield Gap(source.path, function.lineno, f"{function.name}() rend des lignes brutes")


def global_registry(source: Source) -> Iterator[Gap]:
	if source.is_entry_point:
		return
	for call, name in calls(source.tree):
		if name == "plugins.active":
			yield Gap(source.path, call.lineno, "lit plugins.active()")


def registry_in_player(source: Source) -> Iterator[Gap]:
	if source.package == "player":
		yield from global_registry(source)


def plugin_states(source: Source) -> Iterator[Gap]:
	"""« "feed" in plugins.active().names() » ; une fonction se cherche dans « offered »."""
	for node in ast.walk(source.tree):
		if (isinstance(node, ast.Compare)) and (ast.unparse(node.comparators[0]).endswith("active().names()")):
			yield Gap(source.path, node.lineno, f"nomme le plugin {ast.unparse(node.left)}")


def connection_payloads(source: Source) -> Iterator[Gap]:
	if source.is_adapter:
		return
	for node in ast.walk(source.tree):
		if isinstance(node, ast.Dict):
			for key in node.keys:
				if (isinstance(key, ast.Constant)) and (key.value == "connection"):
					yield Gap(source.path, key.lineno, "donne la connexion à un plugin")


CONTRACTS = ("src/machincast/plugins/on_air.py", "src/machincast/plugins/cast.py")
"""Les types que Machin player, puis Machin cast, donnent aux plugins."""
MUTABLE = ("dict", "list", "set", "Callable", "Connection", "Repository", "contract")
"""Ce qu'aucun champ du contrat n'est : une collection modifiable, une fonction, un accès à la base, un message protobuf
(contract.State)."""


def _is_frozen(node: ast.ClassDef) -> bool:
	return "dataclass(frozen=True)" in [ast.unparse(decorator) for decorator in node.decorator_list]


def mutable_contract(source: Source) -> Iterator[Gap]:
	if source.path not in CONTRACTS:
		return
	for node in ast.walk(source.tree):
		if (isinstance(node, ast.ClassDef)) and (not _is_frozen(node)):
			yield Gap(source.path, node.lineno, f"{node.name} n'est pas figée")
		if isinstance(node, ast.AnnAssign):
			for name in re.findall(r"\w+", ast.unparse(node.annotation)):
				if name.endswith(MUTABLE):
					yield Gap(source.path, node.lineno, f"{ast.unparse(node.target)} contient {name}")


def loose_questions(source: Source) -> Iterator[Gap]:
	"""Un point demandé par Machin player donne un type du contrat, pas un dictionnaire."""
	if source.package != "player":
		return
	for call, name in calls(source.tree):
		if (name.endswith(".collect")) and (any(isinstance(argument, ast.Dict) for argument in call.args)):
			yield Gap(source.path, call.lineno, "demande un point avec un dictionnaire")


def qt_outside_screens(source: Source) -> Iterator[Gap]:
	if (not source.in_core) or (source.package in SCREENS):
		return
	for line, name in imported(source.tree):
		if name.split(".")[0] == "PySide6":
			yield Gap(source.path, line, f"importe {name}")


def _is_business_rule(module: str) -> bool:
	return (module.endswith(".rule")) or (module.endswith("_rules"))


def sound_in_rules(source: Source) -> Iterator[Gap]:
	if not _is_business_rule(module_of(source.path)):
		return
	for line, module in imported(source.tree):
		if module.split(".")[0] in ("gi", "PySide6"):
			yield Gap(source.path, line, f"importe {module}")


def _imported_binaries(source: Source) -> Iterator[tuple[int, str]]:
	for line, name in imported(source.tree):
		parts = name.split(".")
		if (len(parts) > 1) and (parts[0] == "machincast") and (parts[1] in BINARIES):
			yield line, ".".join(parts[:3])


def between_binaries(source: Source) -> Iterator[Gap]:
	"""Un écart par fichier et par module importé."""
	if source.package not in BINARIES:
		return
	seen = set()
	for line, name in _imported_binaries(source):
		if (name.split(".")[1] != source.package) and (name not in seen):
			seen.add(name)
			yield Gap(source.path, line, f"importe {name}")


def shared_on_binaries(source: Source) -> Iterator[Gap]:
	if source.package != "shared":
		return
	for line, name in _imported_binaries(source):
		yield Gap(source.path, line, f"importe {name}")


def _pieces(port: str, root: Path) -> dict[str, bool]:
	"""Les pièces d'un port : son adaptateur PostgreSQL et sa suite de contrat, dans le cœur ou dans son plugin."""
	stem = PurePosixPath(port).stem
	contracts = "tests/contrat"
	if not port.startswith(CORE):
		contracts = "/".join(PurePosixPath(port).parts[:2]) + "/tests/contrat"
	return {
		"adaptateur PostgreSQL": (root / port).with_name(f"{stem.removesuffix('_repository')}_postgres.py").is_file(),
		"suite de contrat": (root / contracts / f"test_{stem}.py").is_file(),
	}


def incomplete_ports(source: Source, root: Path = ROOT) -> Iterator[Gap]:
	if not source.path.endswith("_repository.py"):
		return
	for piece, present in _pieces(source.path, root).items():
		if not present:
			yield Gap(source.path, 1, f"port sans {piece}")


def module_loops(direct: Sequence[Import]) -> list[Told]:
	imports = Imports(direct)
	return [told(imports, chain) for chain in loops(imports)]


def package_loops(direct: Sequence[Import]) -> list[Told]:
	imports = Imports(direct, package_of)
	return [told(imports, chain) for chain in loops(imports)]


def _passing_by(direct: Sequence[Import], importers: Iterable[str], forbidden: Sequence[str]) -> list[Told]:
	"""Ce que ces modules ou ces paquets importent d'interdit par un autre module ; un import direct a déjà sa règle."""
	imports = Imports(direct)
	pairs = [pair for pair in itertools.product(sorted(importers), forbidden) if pair[0] != pair[1]]
	return [told(imports, chain) for chain in passing_by(imports, pairs)]


def qt_behind_a_module(direct: Sequence[Import]) -> list[Told]:
	packages = {package_of(one.importer) for one in direct if one.importer.startswith("machincast.")}
	return _passing_by(direct, packages.difference(f"machincast.{name}" for name in SCREENS), ["PySide6"])


def sound_behind_a_rule(direct: Sequence[Import]) -> list[Told]:
	return _passing_by(direct, {one.importer for one in direct if _is_business_rule(one.importer)}, ["gi", "PySide6"])


BINARY_PACKAGES = [f"machincast.{name}" for name in BINARIES]


def binaries_behind_a_module(direct: Sequence[Import]) -> list[Told]:
	return _passing_by(direct, BINARY_PACKAGES, BINARY_PACKAGES)


def binaries_behind_shared(direct: Sequence[Import]) -> list[Told]:
	return _passing_by(direct, ["machincast.shared"], BINARY_PACKAGES)


def in_played_plugins(find: Finder) -> Finder:
	"""La règle, pour les seuls modules de plugins que Machin player charge."""

	def finder(source: Source) -> Iterator[Gap]:
		if source.path in played_modules():
			yield from find(source)

	return finder


def _module_name(path: str) -> str:
	"""Le nom du module d'un fichier : « machincast.player.engine » pour le cœur, « machincast_essai.panel » pour un plugin."""
	parts = PurePosixPath(path).parts
	if parts[0] == "plugins":
		parts = parts[3:]
	if parts[0] == "src":
		parts = parts[1:]
	name = parts[-1].removesuffix(".py")
	if name == "__init__":
		parts = parts[:-1]
	if name != "__init__":
		parts = (*parts[:-1], name)
	return ".".join(parts)


def _is_type_checking(node: ast.If) -> bool:
	return (isinstance(node.test, ast.Name)) and (node.test.id == "TYPE_CHECKING")


def _at_load(tree: ast.Module) -> Iterator[ast.Import | ast.ImportFrom]:
	"""Les imports exécutés au chargement du module : hors « TYPE_CHECKING » et hors corps de fonctions."""
	pending: list[tuple[ast.AST, bool]] = [(tree, False)]
	while pending:
		node, deferred = pending.pop()
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda):
			deferred = True
		handled = False
		if (isinstance(node, ast.If)) and (_is_type_checking(node)):
			handled = True
			for statement in reversed(node.body):
				pending.append((statement, True))
			for statement in reversed(node.orelse):
				pending.append((statement, deferred))
		if (not handled) and (not deferred):
			if isinstance(node, ast.Import | ast.ImportFrom):
				yield node
			for child in reversed(list(ast.iter_child_nodes(node))):
				pending.append((child, deferred))


def _from_names(node: ast.ImportFrom, package: list[str]) -> Iterator[str]:
	"""Les noms d'un « from », résolus depuis le paquet du module : les imports relatifs compris."""
	parts: list[str] = []
	if (node.level == 0) and (node.module is not None):
		parts = node.module.split(".")
	if node.level > 0:
		anchor = len(package) - (node.level - 1)
		if anchor < 0:
			anchor = 0
		parts = package[:anchor]
		if node.module is not None:
			parts = [*parts, *node.module.split(".")]
	for alias in node.names:
		yield ".".join([*parts, alias.name])


def _imported_names(node: ast.Import | ast.ImportFrom, package: list[str]) -> Iterator[str]:
	"""Les noms importés par un import, en entier."""
	if isinstance(node, ast.Import):
		for alias in node.names:
			yield alias.name
	if isinstance(node, ast.ImportFrom):
		yield from _from_names(node, package)


def _known_module(name: str, modules: Mapping[str, Source]) -> str | None:
	"""Le plus long préfixe d'un nom importé qui soit un module connu ; None pour un module extérieur au graphe."""
	parts = name.split(".")
	for end in range(len(parts), 0, -1):
		candidate = ".".join(parts[:end])
		if candidate in modules:
			return candidate
	return None


def _dependencies(sources: Sequence[Source]) -> tuple[dict[str, Source], dict[str, dict[str, int]]]:
	"""Les modules lus, et ce que chacun importe au chargement : module importé, ligne de l'import."""
	modules = {_module_name(source.path): source for source in sources}
	graph: dict[str, dict[str, int]] = {}
	for name, source in modules.items():
		package = name.split(".")
		if PurePosixPath(source.path).name != "__init__.py":
			package = package[:-1]
		edges: dict[str, int] = {}
		for node in _at_load(source.tree):
			for imported_name in _imported_names(node, package):
				target = _known_module(imported_name, modules)
				if (target is not None) and (target != name) and (target not in edges):
					edges[target] = node.lineno
		graph[name] = edges
	return modules, graph


def _next_unseen(following: Iterator[str], seen: set[str]) -> str | None:
	"""Le prochain module non visité d'un parcours, ou None à sa fin."""
	for candidate in following:
		if candidate not in seen:
			return candidate
	return None


def _visit(graph: Mapping[str, Mapping[str, int]], module: str, seen: set[str], order: list[str]) -> None:
	"""Un parcours en profondeur : « seen » gagne chaque module atteint, « order » chaque module terminé."""
	seen.add(module)
	stack: list[tuple[str, Iterator[str]]] = [(module, iter(sorted(graph[module])))]
	while stack:
		current, following = stack[-1]
		arrived = _next_unseen(following, seen)
		if arrived is None:
			order.append(current)
			stack.pop()
		if arrived is not None:
			seen.add(arrived)
			stack.append((arrived, iter(sorted(graph[arrived]))))


def _finished(graph: Mapping[str, Mapping[str, int]]) -> list[str]:
	"""Les modules dans l'ordre où un parcours en profondeur les termine."""
	seen: set[str] = set()
	order: list[str] = []
	for module in sorted(graph):
		if module not in seen:
			_visit(graph, module, seen, order)
	return order


def _group(incoming: Mapping[str, list[str]], module: str, seen: set[str]) -> list[str]:
	"""Les modules qu'un parcours à rebours atteint depuis « module » : un groupe du graphe."""
	group: list[str] = []
	stack = [module]
	seen.add(module)
	while stack:
		current = stack.pop()
		group.append(current)
		for previous in incoming[current]:
			if previous not in seen:
				seen.add(previous)
				stack.append(previous)
	return group


def _groups(graph: Mapping[str, Mapping[str, int]]) -> list[list[str]]:
	"""Les groupes de modules qui s'importent en cercle : plus d'un module chacun."""
	incoming: dict[str, list[str]] = {module: [] for module in graph}
	for module, targets in graph.items():
		for target in targets:
			incoming[target].append(module)
	seen: set[str] = set()
	groups: list[list[str]] = []
	for module in reversed(_finished(graph)):
		if module not in seen:
			group = _group(incoming, module, seen)
			if len(group) > 1:
				groups.append(group)
	return groups


def _paths_back(
	graph: Mapping[str, Mapping[str, int]], members: set[str], start: str, path: list[str]
) -> Iterator[list[str]]:
	"""Les chemins de « start » à son point de départ, sans repasser par un module déjà dans le chemin."""
	for target in sorted(graph[path[-1]]):
		if target == start:
			yield [*path, start]
		if (target in members) and (target not in path) and (target > start):
			yield from _paths_back(graph, members, start, [*path, target])


def _cycles(graph: Mapping[str, Mapping[str, int]], group: list[str]) -> list[list[str]]:
	"""Chaque cycle du groupe une fois, en partant de son plus petit module."""
	members = set(group)
	cycles: list[list[str]] = []
	for start in sorted(members):
		cycles.extend(_paths_back(graph, members, start, [start]))
	cycles.sort()
	return cycles


def cyclic_dependencies(sources: Sequence[Source]) -> Iterator[Gap]:
	"""Un écart par cycle d'imports au chargement, à la ligne du premier import du cycle."""
	modules, graph = _dependencies(sources)
	for group in _groups(graph):
		for cycle in _cycles(graph, group):
			first = cycle[0]
			yield Gap(modules[first].path, graph[first][cycle[1]], "cycle d'imports : " + " -> ".join(cycle))


RULES = (
	Rule("base", 1, "seuls les adaptateurs et les points d'entrée touchent la base", base_imports),
	Rule("connexion", 2, "le code métier reçoit un port, jamais une connexion", connection_parameters),
	Rule("connexion-optionnelle", 3, "aucune connexion optionnelle", optional_connections),
	Rule("port-incomplet", 4, "un port a son adaptateur et sa suite de contrat", incomplete_ports, blocking=True),
	Rule("lignes-brutes", 5, "un adaptateur rend des valeurs typées", raw_rows),
	Rule("registre-global", 9, "plugins.active() ne se lit que dans les points d'entrée", global_registry),
	Rule(
		"registre-du-lecteur",
		9,
		"Machin player reçoit les points des plugins de son point d'entrée",
		registry_in_player,
		blocking=True,
	),
	Rule("nom-de-plugin", 10, "le cœur teste une fonction offerte, jamais un plugin", plugin_states, blocking=True),
	Rule("qt", 12, "Qt ne s'importe que dans les écrans", qt_outside_screens, blocking=True),
	Rule("regle-metier", 12, "une règle métier n'importe ni Qt ni GStreamer", sound_in_rules, blocking=True),
	Rule("binaires", 13, "les binaires ne s'importent pas entre eux", between_binaries),
	Rule("shared", 14, "shared/ ne dépend d'aucun binaire", shared_on_binaries, blocking=True),
	Rule("charge", 15, "un point d'extension ne donne pas la connexion", connection_payloads, blocking=True),
	Rule(
		"contrat-fige",
		17,
		"Machin player et Machin cast donnent aux plugins des types figés",
		mutable_contract,
		blocking=True,
	),
	Rule(
		"etat-de-module",
		17,
		"un plugin de Machin player ne garde rien dans ses modules",
		in_played_plugins(module_state),
		blocking=True,
	),
	Rule(
		"interne-du-lecteur",
		17,
		"un plugin de Machin player n'importe pas machincast.player",
		in_played_plugins(player_internals),
		blocking=True,
	),
	Rule(
		"fil-de-plugin",
		17,
		"un plugin de Machin player ne lance ni fil ni processus",
		in_played_plugins(started_threads),
		blocking=True,
	),
	Rule(
		"question-figee",
		17,
		"un point demandé par Machin player donne un type du contrat",
		loose_questions,
		blocking=True,
	),
	Rule(
		"cycles",
		18,
		"les modules ne s'importent pas en cercle au chargement",
		blocking=True,
		find_all=cyclic_dependencies,
	),
)

IMPORT_RULES = (
	ImportRule("qt-indirect", 12, "aucun autre paquet que les écrans n'atteint Qt par un module", qt_behind_a_module),
	ImportRule(
		"regle-metier-indirecte",
		12,
		"une règle métier n'atteint ni Qt ni GStreamer par un module",
		sound_behind_a_rule,
		blocking=True,
	),
	ImportRule("binaires-indirect", 13, "un binaire n'en atteint pas un autre par un module", binaries_behind_a_module),
	ImportRule(
		"shared-indirect", 14, "shared/ n'atteint aucun binaire par un module", binaries_behind_shared, blocking=True
	),
	ImportRule("boucle", 19, "aucune dépendance en boucle entre modules", module_loops),
	ImportRule("boucle-de-paquets", 19, "aucune dépendance en boucle entre paquets", package_loops),
)

EVERY_RULE: tuple[Rule | ImportRule, ...] = (*RULES, *IMPORT_RULES)


@functools.cache
def sources(root: Path = ROOT) -> tuple[Source, ...]:
	"""Le code du cœur et des plugins, sans leurs tests ni le code généré."""
	return tuple(
		Source.from_text(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8"))
		for path in source_paths(root)
	)


def summary(rule: Rule | ImportRule, gaps: Sequence[Gap]) -> str:
	"""Une ligne par règle : son numéro, combien d'écarts, et dans combien de fichiers."""
	files = {gap.path for gap in gaps}
	return f"règle {rule.number}, {rule.text} : {len(gaps)} écarts, dans {len(files)} fichiers"


def comparison(rule: Rule | ImportRule, gaps: Sequence[Gap], known: baseline.Counts) -> str:
	"""Ce qui sépare la règle de sa référence : les écarts parmi lesquels chercher les nouveaux, ou la référence à baisser."""
	difference = baseline.difference(gaps, known)
	if difference == 0:
		return ""
	if difference < 0:
		return f"règle {rule.number}, {rule.text} : {-difference} de moins que la référence, à baisser par {baseline.UPDATE}\n"
	shown = "".join(f"\t{gap}\n" for gap in baseline.suspects(gaps, known))
	return f"règle {rule.number}, {rule.text} : {difference} de plus que la référence, à chercher parmi :\n{shown}"


def update_baseline() -> None:
	found = {}
	for rule in EVERY_RULE:
		if not rule.blocking:
			found[rule.key] = baseline.counted(rule.gaps(sources()))
	baseline.write(found)


def hotspots(count: int) -> str:
	from harness.hotspots import ranked, revisions, table

	gaps = [gap for rule in RULES for gap in rule.gaps(sources())]
	return table(ranked(gaps, revisions(), sources()), count)


def main(arguments: Sequence[str] | None = None) -> int:
	parser = argparse.ArgumentParser(prog="python -m harness.architecture", description=__doc__.splitlines()[0])
	parser.add_argument("--rule", choices=[rule.key for rule in EVERY_RULE], help="une seule règle, par son nom")
	parser.add_argument("--summary", action="store_true", help="une ligne par règle, sans la liste des écarts")
	parser.add_argument(
		"--hotspots",
		type=int,
		nargs="?",
		const=10,
		metavar="NOMBRE",
		help="les fichiers à découpler en premier, par écarts × révisions : 10, ou le nombre demandé",
	)
	parser.add_argument(
		"--update-baseline",
		action="store_true",
		help="écrit les écarts d'aujourd'hui dans la référence, et rien d'autre",
	)
	options = parser.parse_args(arguments)
	if options.hotspots is not None:
		sys.stdout.write(hotspots(options.hotspots))
		return 0
	if options.update_baseline:
		update_baseline()
		return 0
	known = baseline.read()
	compared, added = "", 0
	for rule in EVERY_RULE:
		if options.rule in (None, rule.key):
			gaps = rule.gaps(sources())
			sys.stdout.write(f"{summary(rule, gaps)} ({rule.key})\n")
			if not options.summary:
				sys.stdout.writelines(f"\t{gap}\n" for gap in gaps)
			reference = known.get(rule.key, {})
			compared += comparison(rule, gaps, reference)
			added += max(0, baseline.difference(gaps, reference))
	sys.stdout.write(f"{compared}Écarts de plus que la référence : {added}\n")
	return min(added, 1)


if __name__ == "__main__":
	sys.exit(main())

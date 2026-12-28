"""Où le code s'écarte de nos règles d'architecture (doc/fr/regles/architecture.md), à la façon d'ArchUnit
(https://github.com/dascritch/machincast/issues/1160).

`python -m harness.architecture`

Le code se lit par ast, sans l'exécuter. Chaque règle vérifiable a un numéro, celui de la page, et une fonction qui
rend ses écarts. Une règle bloquante n'en a plus, et n'en accepte plus ; les autres avertissent, et leur liste est ce
qui reste à refactoriser. tests/socle/test_architecture.py les joue toutes.
"""

import argparse
import ast
import functools
import re
import sys
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
CORE = "src/machincast/"
BINARIES = ("player", "indexer", "webserver", "interface")
"""Les paquets qui sont chacun un programme : ils ne s'importent pas entre eux."""
SCREENS = ("interface", "prepare")
"""Les paquets qui ont des écrans, donc Qt."""
GENERATED = ("interface/ui/", "shared/protocol/", "/queries/__pycache__/")


@dataclass(frozen=True)
class Source:
	"""Un fichier Python, son chemin dans le dépôt et son arbre."""

	path: str
	tree: ast.Module

	@classmethod
	def from_text(cls, path: str, text: str) -> "Source":
		return cls(path, ast.parse(text))

	@property
	def in_core(self) -> bool:
		return self.path.startswith(CORE)

	@property
	def package(self) -> str:
		"""Le premier paquet sous machincast : « player », « shared »… ; vide pour un module à la racine ou un plugin."""
		if not self.in_core:
			return ""
		inside = PurePosixPath(self.path.removeprefix(CORE)).parts
		if len(inside) == 1:
			return ""
		return inside[0]

	@property
	def is_adapter(self) -> bool:
		"""Le seul code qui touche la base, avec les points d'entrée."""
		parts = PurePosixPath(self.path).parts
		return (parts[-1] in ("queries.py", "admin_queries.py", "database.py")) or (
			("queries" in parts) or (parts[-1].endswith("_postgres.py"))
		)

	@property
	def is_entry_point(self) -> bool:
		return self.path.endswith("/__main__.py")


@dataclass(frozen=True)
class Gap:
	"""Un écart : où, et quoi."""

	path: str
	line: int
	text: str

	def __str__(self) -> str:
		return f"{self.path}:{self.line} : {self.text}"


type Finder = Callable[[Source], Iterator[Gap]]


@dataclass(frozen=True)
class Rule:
	"""Une règle de la page, par son numéro ; bloquante quand le code la suit partout."""

	key: str
	number: int
	text: str
	find: Finder
	blocking: bool = False

	def gaps(self, sources: Sequence[Source]) -> list[Gap]:
		found: list[Gap] = []
		for source in sources:
			found.extend(self.find(source))
		return found


def imported(tree: ast.Module) -> Iterator[tuple[int, str]]:
	"""Chaque nom importé, en entier : « machincast.player.queries » pour « from machincast.player import queries »."""
	for node in ast.walk(tree):
		if isinstance(node, ast.Import):
			for alias in node.names:
				yield node.lineno, alias.name
		if isinstance(node, ast.ImportFrom):
			for alias in node.names:
				yield node.lineno, f"{node.module}.{alias.name}"


def _functions(tree: ast.Module) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
	for node in ast.walk(tree):
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
			yield node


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
	for function in _functions(source.tree):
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
	for function in _functions(source.tree):
		if (function.returns is not None) and ("TupleRow" in ast.unparse(function.returns)):
			yield Gap(source.path, function.lineno, f"{function.name}() rend des lignes brutes")


def _calls(tree: ast.Module) -> Iterator[tuple[ast.Call, str]]:
	"""Chaque appel, et ce qu'il appelle : « plugins.active »."""
	for node in ast.walk(tree):
		if isinstance(node, ast.Call):
			yield node, ast.unparse(node.func)


def global_registry(source: Source) -> Iterator[Gap]:
	if source.is_entry_point:
		return
	for call, name in _calls(source.tree):
		if name == "plugins.active":
			yield Gap(source.path, call.lineno, "lit plugins.active()")


def registry_in_player(source: Source) -> Iterator[Gap]:
	if source.package == "player":
		yield from global_registry(source)


def plugin_states(source: Source) -> Iterator[Gap]:
	for call, name in _calls(source.tree):
		if (name.endswith(".enabled")) and (call.args != []) and (isinstance(call.args[0], ast.Constant)):
			yield Gap(source.path, call.lineno, f"nomme le plugin {call.args[0].value!r}")


def connection_payloads(source: Source) -> Iterator[Gap]:
	if source.is_adapter:
		return
	for node in ast.walk(source.tree):
		if isinstance(node, ast.Dict):
			for key in node.keys:
				if (isinstance(key, ast.Constant)) and (key.value == "connection"):
					yield Gap(source.path, key.lineno, "donne la connexion à un plugin")


CONTRACT = "src/machincast/plugins/on_air.py"
"""Les types que Machin player donne aux plugins."""
MUTABLE = ("dict", "list", "set", "Callable", "Connection", "Repository")
"""Ce qu'aucun champ du contrat n'est : une collection modifiable, une fonction, un accès à la base."""


def _is_frozen(node: ast.ClassDef) -> bool:
	return "dataclass(frozen=True)" in [ast.unparse(decorator) for decorator in node.decorator_list]


def mutable_contract(source: Source) -> Iterator[Gap]:
	if source.path != CONTRACT:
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
	for call, name in _calls(source.tree):
		if (name.endswith(".collect")) and (any(isinstance(argument, ast.Dict) for argument in call.args)):
			yield Gap(source.path, call.lineno, "demande un point avec un dictionnaire")


def qt_outside_screens(source: Source) -> Iterator[Gap]:
	if (not source.in_core) or (source.package in SCREENS):
		return
	for line, name in imported(source.tree):
		if name.split(".")[0] == "PySide6":
			yield Gap(source.path, line, f"importe {name}")


def sound_in_rules(source: Source) -> Iterator[Gap]:
	name = PurePosixPath(source.path).name
	if (name != "rule.py") and (not name.endswith("_rules.py")):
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
	Rule("nom-de-plugin", 10, "le cœur ne nomme pas un plugin pour savoir s'il est activé", plugin_states),
	Rule("qt", 12, "Qt ne s'importe que dans les écrans", qt_outside_screens, blocking=True),
	Rule("regle-metier", 12, "une règle métier n'importe ni Qt ni GStreamer", sound_in_rules, blocking=True),
	Rule("binaires", 13, "les binaires ne s'importent pas entre eux", between_binaries),
	Rule("shared", 14, "shared/ ne dépend d'aucun binaire", shared_on_binaries, blocking=True),
	Rule("charge", 15, "un point d'extension ne donne pas la connexion", connection_payloads, blocking=True),
	Rule("contrat-fige", 17, "Machin player donne aux plugins des types figés", mutable_contract, blocking=True),
	Rule(
		"question-figee",
		17,
		"un point demandé par Machin player donne un type du contrat",
		loose_questions,
		blocking=True,
	),
)


@functools.cache
def sources(root: Path = ROOT) -> tuple[Source, ...]:
	"""Le code du cœur et des plugins, sans leurs tests ni le code généré."""
	found = []
	for pattern in ("src/machincast/**/*.py", "plugins/*/src/**/*.py"):
		for path in sorted(root.glob(pattern)):
			name = path.relative_to(root).as_posix()
			if not any(part in name for part in GENERATED):
				found.append(Source.from_text(name, path.read_text(encoding="utf-8")))
	return tuple(found)


def summary(rule: Rule, gaps: Sequence[Gap]) -> str:
	"""Une ligne par règle : son numéro, combien d'écarts, et dans combien de fichiers."""
	files = {gap.path for gap in gaps}
	return f"règle {rule.number}, {rule.text} : {len(gaps)} écarts, dans {len(files)} fichiers"


def main(arguments: Sequence[str] | None = None) -> int:
	parser = argparse.ArgumentParser(prog="python -m harness.architecture", description=__doc__.splitlines()[0])
	parser.add_argument("--rule", choices=[rule.key for rule in RULES], help="une seule règle, par son nom")
	parser.add_argument("--summary", action="store_true", help="une ligne par règle, sans la liste des écarts")
	options = parser.parse_args(arguments)
	refused = 0
	for rule in RULES:
		if options.rule in (None, rule.key):
			gaps = rule.gaps(sources())
			sys.stdout.write(f"{summary(rule, gaps)} ({rule.key})\n")
			if not options.summary:
				sys.stdout.writelines(f"\t{gap}\n" for gap in gaps)
			if rule.blocking:
				refused += len(gaps)
	return min(refused, 1)


if __name__ == "__main__":
	sys.exit(main())

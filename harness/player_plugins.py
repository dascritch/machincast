"""Ce que font les plugins que Machin player charge dans son processus (https://github.com/dascritch/machincast/issues/1155).

Trois règles : ils n'importent pas le lecteur, ne gardent rien dans leurs modules, et ne lancent ni fil ni processus. Un
plugin sert aussi à d'autres binaires : seuls comptent les modules que Machin player charge, suivis depuis register, sans
les branches d'un autre binaire.
"""

import ast
import functools
import json
import re
from collections.abc import Iterator, Sequence
from pathlib import Path

from harness.source_code import ROOT, Gap, Source, calls, functions, imported

PLAYER = "Machin_player"
STARTERS = re.compile(
	r"(threading\.)?(Thread|Timer)|(futures\.)?(Thread|Process)PoolExecutor|QThread\w*"
	r"|subprocess\.\w+|multiprocessing\.\w+|os\.fork"
)
"""Ce qui lance un fil ou un processus."""
CHANGING = frozenset(
	("add", "append", "clear", "discard", "extend", "insert", "pop", "popitem", "remove", "setdefault", "update")
)
"""Les méthodes qui changent une collection."""


def _named_binary(test: ast.expr) -> str:
	"""« Machin_interface » dans « plugin.context.executable == "Machin_interface" », sinon rien."""
	for node in ast.walk(test):
		if (isinstance(node, ast.Constant)) and (str(node.value).startswith("Machin_")):
			return str(node.value)
	return ""


def _played_branch(statement: ast.If) -> tuple[list[ast.stmt], bool]:
	"""Ce que Machin player exécute d'un « if », et si la fonction s'arrête là."""
	binary = _named_binary(statement.test)
	if binary == "":
		return [*statement.body, *statement.orelse], False
	other = any(isinstance(node, ast.NotEq) for node in ast.walk(statement.test))
	if (binary == PLAYER) == other:
		return statement.orelse, False
	return statement.body, isinstance(statement.body[-1], ast.Return)


class _Played:
	"""Les instructions que Machin player exécute en chargeant un module : celles de register comprises, et des fonctions
	du module qu'il nomme, sans les branches d'un autre binaire."""

	def __init__(self, tree: ast.Module) -> None:
		self.functions = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
		self.statements: list[ast.stmt] = []
		self._follow(tree.body)
		self._call("register")

	def _call(self, name: str) -> None:
		function = self.functions.pop(name, None)
		if function is not None:
			self._follow(function.body)

	def _follow(self, body: Sequence[ast.stmt]) -> None:
		for statement in body:
			if isinstance(statement, ast.If):
				branch, stops = _played_branch(statement)
				self._follow(branch)
				if stops:
					return
			if not isinstance(statement, (ast.If, ast.FunctionDef, ast.ClassDef)):
				self.statements.append(statement)
				for node in ast.walk(statement):
					if isinstance(node, ast.Name):
						self._call(node.id)


def _loads(tree: ast.Module) -> Iterator[str]:
	"""Les modules qu'importe ce module, chargé dans Machin player."""
	for statement in _Played(tree).statements:
		for _, name in imported(statement):
			yield from (name, name.rpartition(".")[0])


def _followed(first: Path) -> set[Path]:
	"""Ce module, et ceux du plugin qu'il charge, de proche en proche."""
	found: set[Path] = set()
	waiting = [first]
	while waiting:
		path = waiting.pop()
		if path not in found:
			found.add(path)
			for name in _loads(ast.parse(path.read_text(encoding="utf-8"))):
				waiting.extend(first.parent.parent.glob(f"{name.replace('.', '/')}.py"))
	return found


@functools.cache
def played_modules(root: Path = ROOT) -> frozenset[str]:
	"""Les modules des plugins que Machin player charge, par leur chemin dans le dépôt."""
	found: set[str] = set()
	for manifest in root.glob("plugins/*/manifest.json"):
		if PLAYER in json.loads(manifest.read_text(encoding="utf-8")).get("binaries", []):
			for first in manifest.parent.glob("src/*/__init__.py"):
				found.update(path.relative_to(root).as_posix() for path in _followed(first))
	return frozenset(found)


def player_internals(source: Source) -> Iterator[Gap]:
	"""Les types du contrat sont hors de machincast.player : machincast.plugins.on_air, machincast.shared.protocol."""
	for line, name in imported(source.tree):
		if name.startswith("machincast.player"):
			yield Gap(source.path, line, f"importe {name}")


def started_threads(source: Source) -> Iterator[Gap]:
	for call, name in calls(source.tree):
		if STARTERS.fullmatch(name):
			yield Gap(source.path, call.lineno, f"lance {name}")
	for node in ast.walk(source.tree):
		if (isinstance(node, ast.ClassDef)) and (any(STARTERS.fullmatch(ast.unparse(base)) for base in node.bases)):
			yield Gap(source.path, node.lineno, f"{node.name} est un fil")


def _variables(tree: ast.Module) -> frozenset[str]:
	"""Les variables du module."""
	names: list[str] = []
	for statement in tree.body:
		if isinstance(statement, ast.Assign):
			names.extend(ast.unparse(target) for target in statement.targets)
		if isinstance(statement, ast.AnnAssign):
			names.append(ast.unparse(statement.target))
	return frozenset(names)


def _changed(node: ast.AST) -> str | None:
	"""Ce qu'une expression change en place : « VUS » dans « VUS[3] = … » et « VUS.append(…) »."""
	if (isinstance(node, ast.Subscript)) and (isinstance(node.ctx, (ast.Store, ast.Del))):
		return ast.unparse(node.value)
	if (isinstance(node, ast.Call)) and (isinstance(node.func, ast.Attribute)) and (node.func.attr in CHANGING):
		return ast.unparse(node.func.value)
	return None


def module_state(source: Source) -> Iterator[Gap]:
	variables = _variables(source.tree)
	for function in functions(source.tree):
		for node in ast.walk(function):
			if isinstance(node, ast.Global):
				yield Gap(source.path, node.lineno, f"{function.name}() déclare global {', '.join(node.names)}")
			if _changed(node) in variables:
				yield Gap(source.path, function.lineno, f"{function.name}() change {_changed(node)}")

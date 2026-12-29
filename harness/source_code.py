"""Le code du dépôt, lu par ast, sans l'exécuter : les fichiers, ce qu'ils importent, appellent et déclarent.

Le socle des règles d'architecture (harness/architecture.py, harness/player_plugins.py,
https://github.com/dascritch/machincast/issues/1160).
"""

import ast
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
CORE = "src/machincast/"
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


def imported(tree: ast.AST) -> Iterator[tuple[int, str]]:
	"""Chaque nom importé, en entier : « machincast.player.queries » pour « from machincast.player import queries »."""
	for node in ast.walk(tree):
		if isinstance(node, ast.Import):
			for alias in node.names:
				yield node.lineno, alias.name
		if isinstance(node, ast.ImportFrom):
			for alias in node.names:
				yield node.lineno, f"{node.module}.{alias.name}"


def functions(tree: ast.Module) -> Iterator[ast.FunctionDef | ast.AsyncFunctionDef]:
	for node in ast.walk(tree):
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
			yield node


def source_paths(root: Path = ROOT) -> Iterator[Path]:
	"""Les fichiers Python du cœur et des plugins, sans les tests ni le code généré."""
	for pattern in ("src/machincast/**/*.py", "plugins/*/src/**/*.py"):
		for path in sorted(root.glob(pattern)):
			name = path.relative_to(root).as_posix()
			if not any(part in name for part in GENERATED):
				yield path


def calls(tree: ast.Module) -> Iterator[tuple[ast.Call, str]]:
	"""Chaque appel, et ce qu'il appelle : « plugins.active »."""
	for node in ast.walk(tree):
		if isinstance(node, ast.Call):
			yield node, ast.unparse(node.func)

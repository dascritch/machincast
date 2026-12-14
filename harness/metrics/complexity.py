"""Complexités cyclomatique (radon) et cognitive (cognitive-complexity).

Ces deux bibliothèques n'ont pas d'annotations : on les isole ici, derrière des fonctions typées.
"""

import ast
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, cast

from cognitive_complexity.api import get_cognitive_complexity
from radon.complexity import cc_visit

from harness.metrics.classes import Function, functions_of
from harness.metrics.sources import SourceFile

_cognitive = cast("Callable[[Function], int]", get_cognitive_complexity)
_cyclomatic_blocks = cast("Callable[[str], list[Any]]", cc_visit)


@dataclass(frozen=True)
class FunctionComplexity:
	"""Une fonction ou méthode : sa complexité cyclomatique (radon) et sa complexité cognitive."""

	name: str
	cyclomatic: int
	cognitive: int


def measure(source: SourceFile) -> list[FunctionComplexity]:
	"""Toutes les fonctions et méthodes du fichier, nommées avec leur classe (`Product.is_expired`).

	Une fonction au corps vide (`...`, `pass`, une docstring seule) compte 0 : c'est une signature, sans chemin à
	tester. C'est le cas des méthodes d'un port (`Protocol`).
	"""
	cyclomatic = _cyclomatic_by_name(source.text)
	measured = []
	for name, function in _named_functions(source.tree):
		value = cyclomatic.get(name, 1)
		if _is_empty(function):
			value = 0
		measured.append(FunctionComplexity(name, value, _cognitive(function)))
	return measured


def _is_empty(function: Function) -> bool:
	for statement in function.body:
		if not _is_placeholder(statement):
			return False
	return True


def _is_placeholder(statement: ast.stmt) -> bool:
	"""`pass`, `...` ou une chaîne seule (la docstring)."""
	if isinstance(statement, ast.Pass):
		return True
	if not isinstance(statement, ast.Expr):
		return False
	if not isinstance(statement.value, ast.Constant):
		return False
	return (statement.value.value is Ellipsis) or (isinstance(statement.value.value, str))


def _cyclomatic_by_name(text: str) -> dict[str, int]:
	"""radon rend des blocs `Class` et des blocs `Function` (méthodes comprises) : on ne garde que les seconds."""
	by_name: dict[str, int] = {}
	for block in _cyclomatic_blocks(text):
		if hasattr(block, "is_method"):
			if block.is_method:
				name = f"{block.classname}.{block.name}"
			else:
				name = str(block.name)
			by_name[name] = int(block.complexity)
	return by_name


def _named_functions(tree: ast.Module) -> list[tuple[str, Function]]:
	in_class: dict[int, str] = {}
	for cls in tree.body:
		if isinstance(cls, ast.ClassDef):
			for method in functions_of(cls.body):
				in_class[id(method)] = cls.name
	named = []
	for function in functions_of(tree.body):
		if id(function) in in_class:
			named.append((f"{in_class[id(function)]}.{function.name}", function))
		else:
			named.append((function.name, function))
	return named

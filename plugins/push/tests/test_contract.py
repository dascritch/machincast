"""Le contrat de « push » avec les plugins qui ajoutent un mode d'envoi (https://github.com/dascritch/machincast/issues/1138)."""

import ast
import importlib
import inspect
import subprocess
import sys
import textwrap
from collections.abc import Iterator
from pathlib import Path

from pytest_bdd import parsers, scenarios, then

SOURCES = (Path(__file__).resolve().parents[1] / "src", Path(__file__).resolve().parents[3] / "src")

scenarios(str(Path(__file__).parent / "features" / "contract.feature"))


def _function(node: ast.FunctionDef) -> str:
	shape = f"({ast.unparse(node.args)})"
	if node.returns is not None:
		shape += f" -> {ast.unparse(node.returns)}"
	return shape


def _members(name: str, node: ast.ClassDef) -> Iterator[tuple[str, str]]:
	"""Ce qu'une classe a de public : ses valeurs, ses signaux et ses méthodes, avec celle qui la construit."""
	yield name, f"class({', '.join(ast.unparse(base) for base in node.bases)})"
	for member in node.body:
		if (isinstance(member, ast.FunctionDef)) and ((member.name == "__init__") or (not member.name.startswith("_"))):
			yield f"{name}.{member.name}", _function(member)
		if isinstance(member, ast.AnnAssign):
			given = ast.unparse(member).removeprefix(f"{ast.unparse(member.target)}: ")
			yield f"{name}.{ast.unparse(member.target)}", given
		if isinstance(member, ast.Assign):
			yield f"{name}.{ast.unparse(member.targets[0])}", ast.unparse(member.value)


def _promised(name: str, value: object) -> list[tuple[str, str]]:
	if not callable(value):
		return [(name, repr(value))]
	(node,) = ast.parse(textwrap.dedent(inspect.getsource(value))).body
	if isinstance(node, ast.FunctionDef):
		return [(name, _function(node))]
	assert isinstance(node, ast.ClassDef)
	return list(_members(name, node))


def shape(module: str) -> list[tuple[str, str]]:
	"""Chaque nom que ce module promet, et sa forme, lue dans le code."""
	api = importlib.import_module(module)
	found: list[tuple[str, str]] = []
	for name in api.__all__:
		found.extend(_promised(name, getattr(api, name)))
	return found


@then(parsers.parse("le contrat « {module} » est :"))
def contract(module: str, datatable: list[list[str]]) -> None:
	assert shape(module) == [(name, form) for name, form in datatable[1:]]


@then(parsers.parse("importer « {module} » ne charge pas « {other} »"))
def light(module: str, other: str) -> None:
	code = f"import sys, {module}; sys.exit({other!r} in sys.modules)"
	path = ":".join(str(source) for source in SOURCES)
	done = subprocess.run([sys.executable, "-c", code], env={"PYTHONPATH": path}, check=False)
	assert done.returncode == 0

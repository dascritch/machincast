"""Ce que les mesures de cohésion et de couplage lisent dans une classe."""

import ast
from collections.abc import Iterator

type Function = ast.FunctionDef | ast.AsyncFunctionDef

# Ces méthodes ne disent rien de la cohésion : le constructeur initialise tout, par construction.
_EXCLUDED_NAMES = frozenset({"__init__", "__new__"})
_EXCLUDED_DECORATORS = frozenset({"staticmethod", "classmethod"})


def top_level_classes(tree: ast.Module) -> list[ast.ClassDef]:
	"""Les classes déclarées au premier niveau du module."""
	classes = []
	for node in tree.body:
		if isinstance(node, ast.ClassDef):
			classes.append(node)
	return classes


def functions_of(body: list[ast.stmt]) -> Iterator[Function]:
	"""Les fonctions de module et les méthodes de classe (pas les fonctions imbriquées : elles comptent dans leur parent)."""
	for node in body:
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
			yield node
		if isinstance(node, ast.ClassDef):
			yield from functions_of(node.body)


def instance_methods(cls: ast.ClassDef) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
	"""Les méthodes d'instance, hors constructeur : celles dont on mesure la cohésion."""
	methods = []
	for method in _methods(cls):
		if _is_measured(method):
			methods.append(method)
	return methods


def attributes_by_method(cls: ast.ClassDef) -> list[frozenset[str]]:
	"""Pour chaque méthode d'instance, les attributs de `self` qu'elle lit ou écrit (hors méthodes de la classe)."""
	method_names = set()
	for method in _methods(cls):
		method_names.add(method.name)
	attributes = []
	for method in instance_methods(cls):
		attributes.append(_self_attributes(method) - method_names)
	return attributes


def _methods(cls: ast.ClassDef) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
	methods = []
	for node in cls.body:
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
			methods.append(node)
	return methods


def _is_measured(method: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
	decorators = set()
	for decorator in method.decorator_list:
		if isinstance(decorator, ast.Name):
			decorators.add(decorator.id)
	if method.name in _EXCLUDED_NAMES:
		return False
	return not (decorators & _EXCLUDED_DECORATORS)


def _self_attributes(method: ast.FunctionDef | ast.AsyncFunctionDef) -> frozenset[str]:
	arguments = [*method.args.posonlyargs, *method.args.args]
	if not arguments:
		return frozenset()
	receiver = arguments[0].arg
	attributes: set[str] = set()
	for node in ast.walk(method):
		if (isinstance(node, ast.Attribute)) and (isinstance(node.value, ast.Name)) and (node.value.id == receiver):
			attributes.add(node.attr)
	return frozenset(attributes)

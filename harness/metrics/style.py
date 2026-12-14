"""Les signaux de style : états mutables, affectations, boucles, lambdas. Ils décrivent, ils ne jugent pas."""

import ast
from dataclasses import dataclass

from harness.metrics.classes import Function, functions_of, top_level_classes
from harness.metrics.sources import SourceFile


@dataclass(frozen=True)
class Style:
	mutable_attributes: int
	assignments: int
	loops: int
	lambdas: int


def measure(sources: list[SourceFile]) -> Style:
	mutable_attributes = 0
	assignments = 0
	loops = 0
	lambdas = 0
	for source in sources:
		for cls in top_level_classes(source.tree):
			mutable_attributes += count_mutable_attributes(cls)
		for node in ast.walk(source.tree):
			if _is_assignment(node):
				assignments += 1
			if isinstance(node, ast.For | ast.AsyncFor | ast.While):
				loops += 1
			if isinstance(node, ast.Lambda):
				lambdas += 1
	return Style(mutable_attributes, assignments, loops, lambdas)


def _is_assignment(node: ast.AST) -> bool:
	return isinstance(node, ast.Assign | ast.AugAssign | ast.AnnAssign | ast.NamedExpr)


def count_mutable_attributes(cls: ast.ClassDef) -> int:
	"""Attributs qu'on peut réassigner après la construction.

	Classe `@dataclass(frozen=True)` : aucun. Dataclass ordinaire : tous ses champs.
	Sinon : les `self.x = ...` écrits ailleurs que dans `__init__`.
	"""
	decorators = []
	for decorator in cls.decorator_list:
		if _is_dataclass(decorator):
			decorators.append(decorator)
	if decorators:
		for decorator in decorators:
			if _is_frozen(decorator):
				return 0
		return len(_fields(cls))
	return len(_reassigned_outside_init(cls))


def _is_dataclass(decorator: ast.expr) -> bool:
	if isinstance(decorator, ast.Call):
		target = decorator.func
	else:
		target = decorator
	if isinstance(target, ast.Name):
		return target.id == "dataclass"
	if isinstance(target, ast.Attribute):
		return target.attr == "dataclass"
	return False


def _is_frozen(decorator: ast.expr) -> bool:
	if not isinstance(decorator, ast.Call):
		return False
	for keyword in decorator.keywords:
		if (keyword.arg == "frozen") and (isinstance(keyword.value, ast.Constant)) and (keyword.value.value is True):
			return True
	return False


def _fields(cls: ast.ClassDef) -> list[str]:
	fields = []
	for node in cls.body:
		if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
			fields.append(node.target.id)
	return fields


def _reassigned_outside_init(cls: ast.ClassDef) -> set[str]:
	methods: list[Function] = []
	for method in functions_of(cls.body):
		if (method.name != "__init__") and method.args.args:
			methods.append(method)
	reassigned: set[str] = set()
	for method in methods:
		receiver = method.args.args[0].arg
		for node in ast.walk(method):
			for target in _targets(node):
				if (
					(isinstance(target, ast.Attribute))
					and (isinstance(target.value, ast.Name))
					and (target.value.id == receiver)
				):
					reassigned.add(target.attr)
	return reassigned


def _targets(node: ast.AST) -> list[ast.expr]:
	if isinstance(node, ast.Assign):
		return node.targets
	if isinstance(node, ast.AugAssign | ast.AnnAssign):
		return [node.target]
	return []

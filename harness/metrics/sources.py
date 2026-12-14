"""Lecture des fichiers Python du périmètre mesuré."""

import ast
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class SourceFile:
	"""Un fichier source, déjà analysé : son nom de module pointé et son arbre syntaxique."""

	module: str
	is_package: bool
	text: str
	tree: ast.Module

	@classmethod
	def from_text(cls, module: str, text: str, *, is_package: bool = False) -> "SourceFile":
		return cls(module, is_package, text, ast.parse(text))


def collect(roots: Sequence[Path], src_root: Path, excluded: Sequence[Path] = ()) -> list[SourceFile]:
	"""Tous les `.py` sous `roots`, hors tests et dossiers exclus, dans l'ordre alphabétique.

	`src_root` sert à retrouver le nom du module, par exemple `machincast.player.engine`.
	"""
	paths = _python_files(roots, excluded)
	sources = []
	for path in sorted(paths):
		sources.append(_read(path, src_root))
	return sources


def _python_files(roots: Sequence[Path], excluded: Sequence[Path]) -> set[Path]:
	paths: set[Path] = set()
	for root in roots:
		for path in root.rglob("*.py"):
			if (not _is_test(path)) and (not _is_excluded(path, excluded)):
				paths.add(path)
	return paths


def _is_test(path: Path) -> bool:
	"""Les tests ne font pas partie du code mesuré, même si un dossier mesuré en contient."""
	if (path.name.startswith("test_")) or (path.name.endswith("_test.py")) or (path.name == "conftest.py"):
		return True
	return "tests" in path.parts


def _is_excluded(path: Path, excluded: Sequence[Path]) -> bool:
	for directory in excluded:
		if path.is_relative_to(directory):
			return True
	return False


def _read(path: Path, src_root: Path) -> SourceFile:
	parts = list(path.relative_to(src_root).with_suffix("").parts)
	is_package = parts[-1] == "__init__"
	if is_package:
		parts.pop()
	module = ".".join(parts)
	return SourceFile.from_text(module, path.read_text(encoding="utf-8"), is_package=is_package)

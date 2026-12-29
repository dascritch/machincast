"""Qui dépend de qui, de proche en proche : les dépendances en boucle, et celles qui passent par un autre module
(https://github.com/dascritch/machincast/issues/1199).

grimp lit les imports sans exécuter le code, ceux des fonctions compris ; ceux qui ne servent qu'au typage, sous
« if TYPE_CHECKING », ne comptent pas. import-linter, bâti sur lui, dit les imports à retirer d'une boucle, pas son
chemin. grimp ne s'importe que dans les fonctions qui s'en servent : harness/hook.py se passe de dépendance.
"""

import functools
import itertools
import sys
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import NamedTuple

from harness.source_code import ROOT, source_paths

type Chain = tuple[str, ...]
"""Des modules, ou des paquets, dont chacun importe le suivant."""


class Import(NamedTuple):
	"""Un import du code : le module qui importe, la ligne, le module importé."""

	importer: str
	line: int
	imported: str


class Told(NamedTuple):
	"""Une chaîne d'imports, telle qu'on la montre : où elle commence, et chaque module avec la ligne de son import."""

	module: str
	line: int
	text: str


def module_of(path: str) -> str:
	"""« machincast.player.engine », pour « src/machincast/player/engine.py »."""
	inside = path.rpartition("src/")[2].removesuffix(".py").removesuffix("/__init__")
	return inside.replace("/", ".")


def package_of(module: str) -> str:
	"""« machincast.player » ; un module posé à la racine de machincast est son propre paquet, un plugin aussi."""
	parts = module.split(".")
	if parts[0] == "machincast":
		return ".".join(parts[:2])
	return parts[0]


class Imports:
	"""Le graphe des imports, entre modules, ou entre paquets quand node est package_of."""

	def __init__(self, direct: Iterable[Import], node: Callable[[str], str] = str) -> None:
		import grimp

		self.graph = grimp.ImportGraph()
		self.first: dict[tuple[str, str], Import] = {}
		"""Le premier import de chaque lien du graphe."""
		for one in sorted(direct):
			link = (node(one.importer), node(one.imported))
			if (link[0] != link[1]) and (link not in self.first):
				self.first[link] = one
				self.graph.add_import(importer=link[0], imported=link[1])
				for name in link:
					self.graph.add_module(package_of(name))


def loops(imports: Imports) -> list[Chain]:
	"""Pour chaque import pris dans une boucle, la plus courte ; chacune une seule fois, du même module à lui-même."""
	found = set()
	for importer, imported in imports.first:
		back = imports.graph.find_shortest_chain(importer=imported, imported=importer)
		if back is not None:
			start = back.index(min(back))
			found.add((*back[start:], *back[: start + 1]))
	return sorted(found)


def passing_by(imports: Imports, forbidden: Iterable[tuple[str, str]]) -> list[Chain]:
	"""Les dépendances interdites, d'un paquet à un autre, qui passent par au moins un autre module."""
	found = []
	for importer, imported in forbidden:
		if {importer, imported} <= imports.graph.modules:
			chains = imports.graph.find_shortest_chains(importer=importer, imported=imported, as_packages=True)
			found.extend(sorted(chain for chain in chains if len(chain) > 2))
	return found


def told(imports: Imports, chain: Chain) -> Told:
	"""« interface.window:80 → installation:77 → indexer.indexer »."""
	steps = [imports.first[link] for link in itertools.pairwise(chain)]
	names = [f"{step.importer.removeprefix('machincast.')}:{step.line}" for step in steps]
	names.append(steps[-1].imported.removeprefix("machincast."))
	return Told(steps[0].importer, steps[0].line, " → ".join(names))


@functools.cache
def repository(root: Path = ROOT) -> tuple[Import, ...]:
	"""Chaque import écrit dans le code du cœur et des plugins, bibliothèques tierces comprises."""
	import grimp

	paths = list(source_paths(root))
	modules = {module_of(path.relative_to(root).as_posix()) for path in paths}
	folders = [root / "src", *sorted(root.glob("plugins/*/src"))]
	names = [path.parent.name for folder in folders for path in folder.glob("*/__init__.py")]
	before = list(sys.path)
	sys.path[:0] = [str(folder) for folder in folders]
	try:
		graph = grimp.build_graph(
			*names, include_external_packages=True, exclude_type_checking_imports=True, cache_dir=None
		)
	finally:
		sys.path[:] = before
	found = []
	for one in graph.find_matching_direct_imports(import_expression="** -> **"):
		if one["importer"] in modules:
			for detail in graph.get_import_details(**one):
				found.append(Import(detail["importer"], detail["line_number"], detail["imported"]))
	return tuple(found)

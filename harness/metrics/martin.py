"""Les métriques de Robert Martin par couche : Ca, Ce, I, A et D.

Une couche est un sous-paquet de `machincast/` (`player`, `indexer`, `interface`, `shared`). Les modules posés
directement dans `machincast/` n'ont pas de couche : ce sont des outils partagés, pas une brique d'architecture.
Les liens sont les imports d'un module vers un module d'une autre couche du projet, avec leur sens.
Un import dans un bloc `if TYPE_CHECKING:` compte : une annotation est déjà une dépendance.

L'unité comptée est le module, là où Martin compte les classes : un sous-paquet sans classe resterait muet.

- Ca (couplage afférent) : les modules d'autres couches qui importent la couche. Ils cassent quand elle change.
- Ce (couplage efférent) : les modules de la couche qui importent une autre couche. Elle casse quand l'autre change.
- I (instabilité) = Ce / (Ca + Ce), de 0 (stable : on dépend d'elle, elle ne dépend de rien) à 1 (instable).
- A (abstraction) : la part des classes abstraites de la couche (`Protocol`, `ABC`, une `@abstractmethod`).
- D (distance à la séquence principale) = |A + I - 1|. À 0, la couche est soit stable et abstraite, soit instable et
  concrète. Près de 1, elle est stable et concrète (dure à changer) ou instable et abstraite (abstraite pour rien).

Ca ne voit que les modules mesurés : une couche hors du périmètre n'apporte pas de lien afférent. Ce voit tous les
imports d'un module mesuré vers le projet, même vers une couche hors du périmètre.
"""

import ast
from collections import defaultdict
from dataclasses import dataclass

from harness.metrics.classes import top_level_classes
from harness.metrics.coupling import absolute_module
from harness.metrics.sources import SourceFile
from harness.scope import PACKAGE

_ABSTRACT_BASES = frozenset({"Protocol", "ABC"})


@dataclass(frozen=True)
class LayerMetrics:
	"""Une couche. `instability` et `distance` sont indéfinies (None) quand la couche n'a aucun lien."""

	name: str
	modules: int
	classes: int
	abstract_classes: int
	afferent: int
	efferent: int
	instability: float | None
	abstractness: float
	distance: float | None
	depends_on: tuple[str, ...]


def measure(sources: list[SourceFile]) -> tuple[LayerMetrics, ...]:
	"""Une ligne par couche présente dans les sources, dans l'ordre alphabétique."""
	layers = layer_names(sources)
	targets: dict[str, frozenset[str]] = {}
	for source in sources:
		targets[source.module] = _layers_imported(source, layers)
	by_layer: dict[str, list[SourceFile]] = defaultdict(list)
	for source in sources:
		layer = layer_of(source.module, layers)
		if layer is not None:
			by_layer[layer].append(source)
	measured = []
	for name in sorted(by_layer):
		measured.append(_layer(name, by_layer[name], sources, targets, layers))
	return tuple(measured)


def layer_names(sources: list[SourceFile]) -> frozenset[str]:
	"""Les sous-paquets de `machincast/` : un module de profondeur trois, ou un paquet de profondeur deux."""
	names: set[str] = set()
	for source in sources:
		parts = source.module.split(".")
		if (parts[0] == PACKAGE) and (len(parts) >= 3):
			names.add(parts[1])
		if (parts[0] == PACKAGE) and (len(parts) == 2) and source.is_package:
			names.add(parts[1])
	return frozenset(names)


def layer_of(module: str, layers: frozenset[str]) -> str | None:
	"""`machincast.player.engine` est dans `player` ; un module racine ou le reste du monde n'ont pas de couche."""
	parts = module.split(".")
	if (parts[0] != PACKAGE) or (len(parts) < 2):
		return None
	if parts[1] in layers:
		return parts[1]
	return None


def mean_distance(layers: tuple[LayerMetrics, ...]) -> float:
	"""La métrique Uncle Bob : le D moyen des couches, pondéré par leur nombre de modules.

	De 0 (chaque couche est stable et abstraite, ou instable et concrète) à 1. La pondération donne plus de poids à
	une grosse couche mal placée qu'à un module isolé. Une couche sans lien (D indéfini) n'entre pas dans la moyenne,
	et la moyenne vaut 0 quand aucune couche n'a de lien.
	"""
	modules = 0
	total = 0.0
	for layer in layers:
		if layer.distance is not None:
			modules += layer.modules
			total += layer.distance * layer.modules
	if not modules:
		return 0.0
	return round(total / modules, 2)


def stability_violations(layers: tuple[LayerMetrics, ...]) -> tuple[tuple[str, str], ...]:
	"""Les liens qui vont vers plus instable que soi : X dépend de Y alors que I(Y) > I(X).

	C'est le principe des dépendances stables. Une couche dépend de plus stable qu'elle, sinon un changement dans une
	couche instable casse une couche dont beaucoup dépendent. Un lien compte une fois par paire de couches. Un lien
	vers une couche hors du périmètre n'est pas jugé : son I est inconnu.
	"""
	instability: dict[str, float | None] = {}
	for layer in layers:
		instability[layer.name] = layer.instability
	violations = []
	for layer in layers:
		source_i = layer.instability
		if source_i is not None:
			for target in layer.depends_on:
				target_i = instability.get(target)
				if (target_i is not None) and (target_i > source_i):
					violations.append((layer.name, target))
	return tuple(violations)


def _layer(
	name: str,
	members: list[SourceFile],
	sources: list[SourceFile],
	targets: dict[str, frozenset[str]],
	layers: frozenset[str],
) -> LayerMetrics:
	efferent = []
	for member in members:
		if targets[member.module] - {name}:
			efferent.append(member)
	afferent = []
	for source in sources:
		source_layer = layer_of(source.module, layers)
		if (source_layer != name) and (source_layer is not None) and (name in targets[source.module]):
			afferent.append(source)
	classes = []
	for member in members:
		classes.extend(top_level_classes(member.tree))
	abstract = 0
	for cls in classes:
		if is_abstract(cls):
			abstract += 1
	if classes:
		abstractness = abstract / len(classes)
	else:
		abstractness = 0.0
	links = len(afferent) + len(efferent)
	if links:
		instability = len(efferent) / links
	else:
		instability = None
	distance = None
	if instability is not None:
		distance = round(abs(abstractness + instability - 1), 2)
	depends_on: set[str] = set()
	for member in members:
		depends_on.update(targets[member.module])
	depends_on.discard(name)
	return LayerMetrics(
		name=name,
		modules=len(members),
		classes=len(classes),
		abstract_classes=abstract,
		afferent=len(afferent),
		efferent=len(efferent),
		instability=_rounded(instability),
		abstractness=round(abstractness, 2),
		distance=distance,
		depends_on=tuple(sorted(depends_on)),
	)


def _layers_imported(source: SourceFile, layers: frozenset[str]) -> frozenset[str]:
	"""Les couches du projet que le module importe (la sienne comprise, retirée plus tard)."""
	imported: set[str] = set()
	for node in ast.walk(source.tree):
		if isinstance(node, ast.Import | ast.ImportFrom):
			for target in _targets(source, node):
				layer = layer_of(target, layers)
				if layer is not None:
					imported.add(layer)
	return frozenset(imported)


def _targets(source: SourceFile, node: ast.Import | ast.ImportFrom) -> list[str]:
	if isinstance(node, ast.Import):
		targets = []
		for alias in node.names:
			targets.append(alias.name)
		return targets
	base = absolute_module(source, node)
	if base == PACKAGE:
		targets = []
		for alias in node.names:
			targets.append(f"{base}.{alias.name}")
		return targets
	return [base]


def is_abstract(cls: ast.ClassDef) -> bool:
	"""Un port (`Protocol`), une `ABC`, ou une classe qui déclare une `@abstractmethod`."""
	bases = set()
	for base in cls.bases:
		bases.add(_name(base))
	for keyword in cls.keywords:
		bases.add(_name(keyword.value))
	if (bases & _ABSTRACT_BASES) or ("ABCMeta" in bases):
		return True
	for node in cls.body:
		if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
			for decorator in node.decorator_list:
				if _name(decorator) == "abstractmethod":
					return True
	return False


def _name(node: ast.expr) -> str:
	"""`Protocol`, `typing.Protocol` et `Protocol[T]` se lisent tous `Protocol`."""
	if isinstance(node, ast.Subscript):
		return _name(node.value)
	if isinstance(node, ast.Attribute):
		return node.attr
	if isinstance(node, ast.Name):
		return node.id
	return ""


def _rounded(value: float | None) -> float | None:
	if value is None:
		return None
	return round(value, 2)

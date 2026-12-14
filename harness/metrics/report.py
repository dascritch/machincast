"""Le rapport de mesures : une ligne par classe, et les agrégats que le commentaire de PR compare d'une PR à l'autre."""

import ast
import json
from dataclasses import asdict, dataclass

from harness.metrics import cohesion, complexity, coupling, martin, style, tokens
from harness.metrics.classes import top_level_classes
from harness.metrics.sources import SourceFile


@dataclass(frozen=True)
class ClassMetrics:
	name: str
	wmc: int
	cognitive: int
	tcc: float | None
	lcom: float | None
	fan_out: int
	cbo: int
	dependencies: tuple[str, ...]


@dataclass(frozen=True)
class Metrics:
	"""Les agrégats. Le `min_tcc` vaut 1 et le `max_lcom` 0 quand aucune classe n'a de cohésion mesurable.

	`uncle_bob` résume le couplage entre couches : le D de Robert Martin, moyen et pondéré (voir `martin.mean_distance`).
	`stability_violations` compte les liens entre couches qui vont vers plus instable (voir `martin.stability_violations`).
	"""

	classes: int
	cyclomatic: int
	max_cyclomatic: int
	max_wmc: int
	cognitive: int
	min_tcc: float
	max_lcom: float
	max_fan_out: int
	max_cbo: int
	uncle_bob: float
	stability_violations: int
	tokens: int
	mutable_attributes: int
	assignments: int
	loops: int
	lambdas: int
	per_class: tuple[ClassMetrics, ...]
	layers: tuple[martin.LayerMetrics, ...] = ()

	def to_json(self) -> str:
		return json.dumps(asdict(self), indent=2, ensure_ascii=False)


def measure(sources: list[SourceFile]) -> Metrics:
	couplings = coupling.measure(sources)
	functions: dict[str, list[complexity.FunctionComplexity]] = {}
	for source in sources:
		functions[source.module] = complexity.measure(source)
	per_class = []
	for source in sources:
		for cls in top_level_classes(source.tree):
			per_class.append(_class_metrics(source, cls, functions[source.module], couplings))
	every_function = []
	for measured in functions.values():
		every_function.extend(measured)
	tccs = []
	lcoms = []
	for class_metrics in per_class:
		if class_metrics.tcc is not None:
			tccs.append(class_metrics.tcc)
		if class_metrics.lcom is not None:
			lcoms.append(class_metrics.lcom)
	styled = style.measure(sources)
	layers = martin.measure(sources)
	token_count = 0
	for source in sources:
		token_count += tokens.count(tokens.effective_code(source.tree))
	return Metrics(
		classes=len(per_class),
		cyclomatic=sum_cyclomatic(every_function),
		max_cyclomatic=max_cyclomatic(every_function),
		max_wmc=_max_wmc(per_class),
		cognitive=sum_cognitive(every_function),
		min_tcc=_min(tccs, 1.0),
		max_lcom=_max(lcoms, 0.0),
		max_fan_out=_max_fan_out(per_class),
		max_cbo=_max_cbo(per_class),
		uncle_bob=martin.mean_distance(layers),
		stability_violations=len(martin.stability_violations(layers)),
		tokens=token_count,
		mutable_attributes=styled.mutable_attributes,
		assignments=styled.assignments,
		loops=styled.loops,
		lambdas=styled.lambdas,
		per_class=tuple(per_class),
		layers=layers,
	)


def _class_metrics(
	source: SourceFile,
	cls: ast.ClassDef,
	functions: list[complexity.FunctionComplexity],
	couplings: dict[str, coupling.Coupling],
) -> ClassMetrics:
	prefix = f"{cls.name}."
	own = []
	for function in functions:
		if function.name.startswith(prefix):
			own.append(function)
	link = couplings[f"{source.module}.{cls.name}"]
	return ClassMetrics(
		name=f"{source.module}.{cls.name}",
		wmc=sum_cyclomatic(own),
		cognitive=sum_cognitive(own),
		tcc=_rounded(cohesion.tcc(cls)),
		lcom=_rounded(cohesion.lcom(cls)),
		fan_out=link.fan_out,
		cbo=link.cbo,
		dependencies=tuple(sorted(link.dependencies)),
	)


def sum_cyclomatic(functions: list[complexity.FunctionComplexity]) -> int:
	total = 0
	for function in functions:
		total += function.cyclomatic
	return total


def sum_cognitive(functions: list[complexity.FunctionComplexity]) -> int:
	total = 0
	for function in functions:
		total += function.cognitive
	return total


def max_cyclomatic(functions: list[complexity.FunctionComplexity]) -> int:
	worst = 0
	for function in functions:
		if function.cyclomatic > worst:
			worst = function.cyclomatic
	return worst


def _max_wmc(classes: list[ClassMetrics]) -> int:
	worst = 0
	for class_metrics in classes:
		if class_metrics.wmc > worst:
			worst = class_metrics.wmc
	return worst


def _max_fan_out(classes: list[ClassMetrics]) -> int:
	worst = 0
	for class_metrics in classes:
		if class_metrics.fan_out > worst:
			worst = class_metrics.fan_out
	return worst


def _max_cbo(classes: list[ClassMetrics]) -> int:
	worst = 0
	for class_metrics in classes:
		if class_metrics.cbo > worst:
			worst = class_metrics.cbo
	return worst


def _min(values: list[float], default: float) -> float:
	if not values:
		return default
	smallest = values[0]
	for value in values:
		if value < smallest:
			smallest = value
	return smallest


def _max(values: list[float], default: float) -> float:
	if not values:
		return default
	largest = values[0]
	for value in values:
		if value > largest:
			largest = value
	return largest


def _rounded(value: float | None) -> float | None:
	if value is None:
		return None
	return round(value, 2)

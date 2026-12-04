"""Le commentaire de métriques d'une PR, comparé à sa branche de base.

`python -m harness.metrics_comment --base-ref origin/preprod --output metrics.md`

La CI le publie en commentaire de PR. Les métriques guident la relecture : elles ne bloquent rien et ne notent pas.
"""

import argparse
import difflib
import io
import subprocess
import tarfile
import tempfile
from collections.abc import Callable, Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from harness.metrics import tokens
from harness.metrics.martin import LayerMetrics
from harness.metrics.report import ClassMetrics, Metrics, measure
from harness.metrics.sources import SourceFile, collect
from harness.scope import description, excluded_paths

MARKER = "<!-- machincast-metrics -->"
TOP_CLASSES = 5
DEFAULT_ROOTS = ("src/machincast",)


@dataclass(frozen=True)
class Row:
	"""Une ligne du tableau. `better` dit dans quel sens aller : -1 pour « moins c'est mieux », +1 pour l'inverse."""

	label: str
	read: Callable[[Metrics], float]
	better: int


ROWS = (
	Row("Tokens (code efficace, o200k_base)", lambda m: m.tokens, -1),
	Row("Complexité cyclomatique (total)", lambda m: m.cyclomatic, -1),
	Row("Complexité cyclomatique (max par fonction)", lambda m: m.max_cyclomatic, -1),
	Row("WMC (pire classe)", lambda m: m.max_wmc, -1),
	Row("Complexité cognitive (total)", lambda m: m.cognitive, -1),
	Row("TCC (pire classe, 1 = cohésive)", lambda m: m.min_tcc, +1),
	Row("LCOM* (pire classe, 0 = cohésive)", lambda m: m.max_lcom, -1),
	Row("Fan-out (pire classe)", lambda m: m.max_fan_out, -1),
	Row("CBO (pire classe)", lambda m: m.max_cbo, -1),
	Row("Métrique Uncle Bob (D moyen des couches, 0 = le mieux)", lambda m: m.uncle_bob, -1),
	Row("Violations du sens des dépendances (vers plus instable)", lambda m: m.stability_violations, -1),
	Row("Attributs mutables", lambda m: m.mutable_attributes, -1),
	Row("Affectations", lambda m: m.assignments, -1),
	Row("Boucles", lambda m: m.loops, -1),
	Row("Lambdas (thermomètre, sans jugement)", lambda m: m.lambdas, 0),
)


def render(head: Metrics, base: Metrics | None, base_label: str, changed_tokens: int | None = None) -> str:
	"""Le commentaire complet : le tableau des mesures, les pires classes et les couches."""
	lines = [
		MARKER,
		"## 📏 Métriques de code",
		"",
		"Des repères pour guider la relecture : la variation compte plus que la valeur absolue.",
		"",
		"### Mesures",
		"",
	]
	if base is None:
		lines.append("| Mesure | PR |")
		lines.append("|---|---:|")
		for row in ROWS:
			lines.append(f"| {row.label} | {_fmt(row.read(head))} |")
	else:
		lines.append(f"| Mesure | {base_label} | PR | Variation | |")
		lines.append("|---|---:|---:|---:|:--:|")
		for row in ROWS:
			lines.append(_row(row, head, base))
		if changed_tokens is not None:
			lines.append(f"| Tokens modifiés par la PR | | {changed_tokens} | | |")
	lines.append("")
	lines.extend(_worst_classes(head))
	lines.append("")
	lines.extend(_layers(head, base))
	lines.append("")
	if base is None:
		lines.append("<sub>Pas de base comparable : seules les valeurs de la PR sont affichées.</sub>")
	else:
		lines.append(f"<sub>Périmètre : {description()}. ✅ s'améliore, ⚠️ se dégrade, · inchangé.</sub>")
	return "\n".join(lines) + "\n"


def _row(row: Row, head: Metrics, base: Metrics) -> str:
	now = row.read(head)
	before = row.read(base)
	change = now - before
	return f"| {row.label} | {_fmt(before)} | {_fmt(now)} | {_delta(change)} | {_verdict(change, row.better)} |"


def _fmt(value: float) -> str:
	return f"{value:g}"


def _delta(change: float) -> str:
	if change == 0:
		return ""
	return f"{change:+.2f}".rstrip("0").rstrip(".")


def _verdict(change: float, better: int) -> str:
	if (change == 0) or (better == 0):
		return "·"
	if change * better > 0:
		return "✅"
	return "⚠️"


def _class_rank(class_metrics: ClassMetrics) -> tuple[int, int, str]:
	return (-class_metrics.cbo, -class_metrics.wmc, class_metrics.name)


def _worst_classes(head: Metrics) -> list[str]:
	"""Là où regarder en premier : les classes les plus couplées, puis les plus complexes."""
	ranked = sorted(head.per_class, key=_class_rank)
	top = ranked[:TOP_CLASSES]
	if not top:
		return ["_Aucune classe mesurée._"]
	lines = [
		"### Où regarder en premier",
		"",
		"| Classe | CBO | Fan-out | WMC | Cognitive | TCC | LCOM* |",
		"|---|---:|---:|---:|---:|---:|---:|",
	]
	for class_metrics in top:
		lines.append(_class_row(class_metrics))
	return lines


def _class_row(class_metrics: ClassMetrics) -> str:
	return (
		f"| `{class_metrics.name}` | {class_metrics.cbo} | {class_metrics.fan_out} | "
		f"{class_metrics.wmc} | {class_metrics.cognitive} | "
		f"{_shown(class_metrics.tcc)} | {_shown(class_metrics.lcom)} |"
	)


def _layers(head: Metrics, base: Metrics | None) -> list[str]:
	"""Les métriques de Martin par couche, base → PR."""
	if not head.layers:
		return ["_Aucune couche mesurée._"]
	before: dict[str, LayerMetrics] = {}
	if base is not None:
		for layer in base.layers:
			before[layer.name] = layer
	lines = [
		"### Les couches",
		"",
		"Robert Martin : I instabilité, A abstraction, D distance à la séquence principale, 0 est le mieux.",
		"",
		"| Couche | Ca | Ce | I | A | D | Dépend de |",
		"|---|---:|---:|---:|---:|---:|---|",
	]
	for layer in head.layers:
		lines.append(_layer_row(layer, before.get(layer.name)))
	return lines


_LAYER_COLUMNS = ("afferent", "efferent", "instability", "abstractness", "distance")


def _layer_row(now: LayerMetrics, then: LayerMetrics | None) -> str:
	cells = []
	for column in _LAYER_COLUMNS:
		cells.append(_change(then, now, column))
	if now.depends_on:
		names = []
		for name in now.depends_on:
			names.append(f"`{name}`")
		depends = ", ".join(names)
	else:
		depends = "—"
	return f"| `{now.name}` | {' | '.join(cells)} | {depends} |"


def _change(then: LayerMetrics | None, now: LayerMetrics, column: str) -> str:
	"""La valeur de la PR, précédée de celle de la base quand la couche y existait et que la valeur a changé."""
	after: float | None = getattr(now, column)
	if then is None:
		return _shown(after)
	before: float | None = getattr(then, column)
	if before == after:
		return _shown(after)
	return f"{_shown(before)} → {_shown(after)}"


def _shown(value: float | None) -> str:
	if value is None:
		return "n/a"
	return _fmt(value)


def _collect_tree(src_root: Path, roots: list[str]) -> list[SourceFile]:
	collected = []
	for root in roots:
		collected.append(src_root / root)
	return collect(collected, src_root, excluded_paths(src_root))


def measure_tree(src_root: Path, roots: list[str]) -> Metrics:
	return measure(_collect_tree(src_root, roots))


def changed_tokens(base_src: Path, head_src: Path, roots: list[str]) -> int:
	"""Les tokens du code efficace ajouté ou retiré dans le périmètre (ni commentaires, ni docstrings, ni mise en forme)."""
	before = _effective_lines(base_src, roots)
	after = _effective_lines(head_src, roots)
	modules = set(before)
	modules.update(after)
	changed = []
	for module in sorted(modules):
		diff = difflib.unified_diff(before.get(module, []), after.get(module, []), n=0, lineterm="")
		for line in diff:
			if (line[:1] in "+-") and (not line.startswith(("+++", "---"))):
				changed.append(line[1:])
	return tokens.count("\n".join(changed))


def _effective_lines(src_root: Path, roots: list[str]) -> dict[str, list[str]]:
	lines: dict[str, list[str]] = {}
	for source in _collect_tree(src_root, roots):
		lines[source.module] = tokens.effective_code(source.tree).splitlines()
	return lines


@contextmanager
def checkout(ref: str) -> Generator[Path | None]:
	"""Le dossier `src` tel qu'il est à `ref` (sans toucher à l'arbre de travail) ; `None` s'il n'y existe pas."""
	archive = _archive(ref, "src")
	if archive is None:
		yield None
		return
	with tempfile.TemporaryDirectory() as tmp:
		with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
			tar.extractall(tmp, filter="data")
		yield Path(tmp) / "src"


def _archive(ref: str, folder: str) -> bytes | None:
	result = subprocess.run(["git", "archive", ref, folder], check=False, capture_output=True, timeout=60)
	if result.returncode == 0:
		return result.stdout
	return None


def _relative_roots(roots: list[str]) -> list[str]:
	relative = []
	for root in roots:
		relative.append(root.removeprefix("src/"))
	return relative


def main() -> None:
	parser = argparse.ArgumentParser(
		prog="harness.metrics_comment", description="Métriques d'une PR, comparées à sa branche de base."
	)
	parser.add_argument("--base-ref", help="référence git de comparaison (ex. origin/preprod)")
	parser.add_argument("--base-label", help="nom affiché de la base (défaut : la référence)")
	parser.add_argument("--output", help="écrit le commentaire dans ce fichier (sinon, sur la sortie)")
	parser.add_argument("roots", nargs="*", default=list(DEFAULT_ROOTS))
	args = parser.parse_args()
	roots = _relative_roots(args.roots)
	head = measure_tree(Path("src"), roots)
	base = None
	changed = None
	if args.base_ref:
		with checkout(args.base_ref) as base_src:
			if base_src is not None:
				base = measure_tree(base_src, roots)
				changed = changed_tokens(base_src, Path("src"), roots)
	label = ""
	if args.base_label is not None:
		label = args.base_label
	elif args.base_ref is not None:
		label = args.base_ref.removeprefix("origin/")
	card = render(head, base, label, changed)
	if args.output:
		Path(args.output).write_text(card, encoding="utf-8")
	else:
		print(card)


if __name__ == "__main__":
	main()

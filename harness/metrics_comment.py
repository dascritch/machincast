"""Le commentaire de métriques d'une PR, comparé à sa branche de base.

`python -m harness.metrics_comment --base-ref origin/preprod --output metriques.md`

La CI le publie en commentaire de PR, ou dans le résumé du job pour une PR venue d'un fork. Les métriques guident la relecture : elles ne bloquent rien et ne notent pas.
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
	"""Une ligne du tableau.

	`better` dit dans quel sens aller : -1 pour « moins c'est mieux », +1 pour l'inverse, 0 sans jugement.
	`normal` est la valeur attendue, affichée telle quelle ; `limit` la borne qui sépare le hors-norme (None quand la
	mesure ne se juge pas dans l'absolu). Une valeur hors norme s'affiche en gras, comme dans une analyse sanguine.
	"""

	label: str
	read: Callable[[Metrics], float]
	better: int
	normal: str = "—"
	limit: float | None = None


ROWS = (
	Row("Volume de code lu (tokens, sans commentaires)", lambda m: m.tokens, -1),
	Row("Chemins à tester, total (complexité cyclomatique)", lambda m: m.cyclomatic, -1),
	Row("Chemins à tester, pire fonction", lambda m: m.max_cyclomatic, -1, normal="≤ 10", limit=10),
	Row("Poids des méthodes, pire classe (WMC)", lambda m: m.max_wmc, -1, normal="≤ 50", limit=50),
	Row("Difficulté de lecture, total (complexité cognitive)", lambda m: m.cognitive, -1),
	Row("Cohésion, pire classe (TCC)", lambda m: m.min_tcc, +1, normal="≥ 0.5", limit=0.5),
	Row("Manque de cohésion, pire classe (LCOM*)", lambda m: m.max_lcom, -1, normal="≤ 0.5", limit=0.5),
	Row("Dépendances sortantes, pire classe (fan-out)", lambda m: m.max_fan_out, -1, normal="≤ 7", limit=7),
	Row("Couplage total, pire classe (CBO)", lambda m: m.max_cbo, -1, normal="≤ 14", limit=14),
	Row("Éloignement de l'architecture idéale (D de Martin)", lambda m: m.uncle_bob, -1, normal="≤ 0.3", limit=0.3),
	Row("Liens vers une couche plus instable", lambda m: m.stability_violations, -1, normal="0", limit=0),
	Row("État modifiable après construction", lambda m: m.mutable_attributes, -1),
	Row("Affectations (=, +=…)", lambda m: m.assignments, -1),
	Row("Boucles for et while", lambda m: m.loops, -1),
	Row("Fonctions anonymes (lambda)", lambda m: m.lambdas, 0),
)


def render(head: Metrics, base: Metrics | None, base_label: str, changed_tokens: int | None = None) -> str:
	"""Le commentaire complet : le tableau des mesures, sa légende, les pires classes et les couches."""
	lines = [
		MARKER,
		"## 📏 Métriques de code",
		"",
		"Des repères pour guider la relecture : la variation compte plus que la valeur absolue.",
		"Les valeurs attendues sont des seuils de la littérature, pas des vérités : une valeur en **gras** est hors norme, elle ne bloque rien.",
		"",
		"### Mesures",
		"",
	]
	if base is None:
		lines.append("| Mesure | Attendu | PR |")
		lines.append("|---|---:|---:|")
		for row in ROWS:
			lines.append(f"| {row.label} | {row.normal} | {_value(row, row.read(head))} |")
	else:
		lines.append(f"| Mesure | Attendu | {base_label} | PR | Variation | |")
		lines.append("|---|---:|---:|---:|---:|:--:|")
		for row in ROWS:
			lines.append(_row(row, head, base))
		if changed_tokens is not None:
			lines.append(f"| Tokens modifiés par la PR | — | | {changed_tokens} | | |")
	lines.append("")
	lines.extend(_legend())
	lines.append("")
	lines.extend(_worst_classes(head))
	lines.append("")
	lines.extend(_layers(head, base))
	lines.append("")
	if base is None:
		lines.append("<sub>Pas de base comparable : seules les valeurs de la PR sont affichées.</sub>")
	else:
		lines.append(
			f"<sub>Périmètre : {description()}. ✅ s'améliore, ⚠️ se dégrade, · inchangé. "
			"**Gras** : hors de la valeur attendue.</sub>"
		)
	return "\n".join(lines) + "\n"


def _row(row: Row, head: Metrics, base: Metrics) -> str:
	now = row.read(head)
	before = row.read(base)
	change = now - before
	return (
		f"| {row.label} | {row.normal} | {_value(row, before)} | {_value(row, now)} | "
		f"{_delta(change)} | {_verdict(change, row.better)} |"
	)


def _value(row: Row, value: float) -> str:
	text = _fmt(value)
	if _is_abnormal(row, value):
		return f"**{text}**"
	return text


def _is_abnormal(row: Row, value: float) -> bool:
	if row.limit is None:
		return False
	if row.better > 0:
		return value < row.limit
	return value > row.limit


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


def _legend() -> list[str]:
	"""La légende dépliable : chaque mesure en une phrase, avec sa valeur attendue."""
	return [
		"<details>",
		"<summary>Comprendre chaque mesure et sa valeur attendue</summary>",
		"",
		"| Mesure | Ce qu'elle dit | Valeur attendue |",
		"|---|---|---|",
		"| Volume de code lu | Les tokens que coûte la lecture du code, sans commentaires ni docstrings | Aucune : seul le sens de la variation compte |",
		"| Chemins à tester | Le nombre de cas de test pour couvrir une fonction | ≤ 10 par fonction (McCabe) |",
		"| Poids des méthodes (WMC) | La somme des complexités des méthodes d'une classe | ≤ 50 par classe |",
		"| Difficulté de lecture | La complexité cognitive, qui punit l'imbrication plus que le nombre de branches | Aucune : elle suit la cyclomatique |",
		"| Cohésion (TCC) | La part des paires de méthodes qui partagent au moins un attribut | ≥ 0.5 (Bieman et Kang) |",
		"| Manque de cohésion (LCOM*) | La même chose à l'envers : 1 signifie plusieurs classes collées | ≤ 0.5 (Henderson-Sellers) |",
		"| Dépendances sortantes (fan-out) | Le nombre de types dont une classe dépend | ≤ 7 |",
		"| Couplage total (CBO) | Les types dont la classe dépend, plus ceux qui dépendent d'elle | ≤ 14 (Chidamber et Kemerer) |",
		"| D de Martin | L'éloignement d'une couche de la séquence principale : stable et abstraite, ou instable et concrète | ≤ 0.3 (Robert Martin) |",
		"| Liens vers une couche plus instable | Une couche qui dépend de plus instable qu'elle | 0 |",
		"| État modifiable | Les attributs réassignables après la construction | Aucune : un thermomètre |",
		"| Affectations, boucles, lambdas | Des signaux de style, sans jugement | Aucune : des thermomètres |",
		"",
		"Une valeur hors norme s'affiche en **gras**. Ces seuils sont des repères de la littérature, pas des règles : un chiffre hors norme ne bloque rien.",
		"</details>",
	]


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
	cbo = _mark(str(class_metrics.cbo), abnormal=class_metrics.cbo > 14)
	fan_out = _mark(str(class_metrics.fan_out), abnormal=class_metrics.fan_out > 7)
	wmc = _mark(str(class_metrics.wmc), abnormal=class_metrics.wmc > 50)
	tcc = _shown(class_metrics.tcc)
	if class_metrics.tcc is not None:
		tcc = _mark(tcc, abnormal=class_metrics.tcc < 0.5)
	lcom = _shown(class_metrics.lcom)
	if class_metrics.lcom is not None:
		lcom = _mark(lcom, abnormal=class_metrics.lcom > 0.5)
	return f"| `{class_metrics.name}` | {cbo} | {fan_out} | {wmc} | {class_metrics.cognitive} | {tcc} | {lcom} |"


def _mark(text: str, *, abnormal: bool) -> str:
	if abnormal:
		return f"**{text}**"
	return text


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
		"Robert Martin : I instabilité, A abstraction, D distance à la séquence principale, 0 est le mieux. "
		"Attendu : D ≤ 0.3 par couche.",
		"",
		"| Couche | Ca | Ce | I | A | D | Dépend de |",
		"|---|---:|---:|---:|---:|---:|---|",
	]
	for layer in head.layers:
		lines.append(_layer_row(layer, before.get(layer.name)))
	return lines


_LAYER_COLUMNS = ("afferent", "efferent", "instability", "abstractness", "distance")
_DISTANCE_LIMIT = 0.3


def _layer_row(now: LayerMetrics, then: LayerMetrics | None) -> str:
	cells = []
	for column in _LAYER_COLUMNS:
		cell = _change(then, now, column)
		if (column == "distance") and (now.distance is not None) and (now.distance > _DISTANCE_LIMIT):
			cell = f"**{cell}**"
		cells.append(cell)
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

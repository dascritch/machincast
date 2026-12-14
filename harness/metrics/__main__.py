"""`python -m harness.metrics [--json rapport.json] [dossiers...]`."""

import argparse
from pathlib import Path

from harness.metrics.report import Metrics, measure
from harness.metrics.sources import collect
from harness.scope import excluded_paths

DEFAULT_ROOTS = ("src/machincast",)


def render(metrics: Metrics) -> str:
	rows = [
		("Tokens (o200k_base)", metrics.tokens),
		("Classes", metrics.classes),
		("Complexité cyclomatique (total / max par fonction)", f"{metrics.cyclomatic} / {metrics.max_cyclomatic}"),
		("WMC max", metrics.max_wmc),
		("Complexité cognitive (total)", metrics.cognitive),
		("TCC min", metrics.min_tcc),
		("LCOM* max", metrics.max_lcom),
		("Fan-out max", metrics.max_fan_out),
		("CBO max", metrics.max_cbo),
		("Métrique Uncle Bob (D moyen des couches)", metrics.uncle_bob),
		("Violations du sens des dépendances", metrics.stability_violations),
		("Attributs mutables", metrics.mutable_attributes),
		("Affectations", metrics.assignments),
		("Boucles", metrics.loops),
		("Lambdas", metrics.lambdas),
	]
	lines = []
	for label, value in rows:
		lines.append(f"{label:<52} {value}")
	lines.append("")
	lines.extend(render_layers(metrics))
	return "\n".join(lines)


def render_layers(metrics: Metrics) -> list[str]:
	"""Les métriques de Martin, une ligne par couche."""
	lines = [f"{'Couche':<16} {'Ca':>3} {'Ce':>3} {'I':>5} {'A':>5} {'D':>5}  Dépend de"]
	for layer in metrics.layers:
		lines.append(
			f"{layer.name:<16} {layer.afferent:>3} {layer.efferent:>3} {_opt(layer.instability):>5} "
			f"{layer.abstractness:>5g} {_opt(layer.distance):>5}  {', '.join(layer.depends_on) or '—'}"
		)
	return lines


def _opt(value: float | None) -> str:
	if value is None:
		return "n/a"
	return f"{value:g}"


def main() -> None:
	parser = argparse.ArgumentParser(prog="harness.metrics", description="Mesures du code de MachinCast.")
	parser.add_argument("roots", nargs="*", default=list(DEFAULT_ROOTS), help="dossiers à mesurer")
	parser.add_argument("--src-root", default="src", help="racine des imports (défaut : src)")
	parser.add_argument("--json", dest="json_path", help="écrit le rapport détaillé dans ce fichier")
	args = parser.parse_args()
	src_root = Path(args.src_root)
	roots = []
	for root in args.roots:
		roots.append(Path(root))
	metrics = measure(collect(roots, src_root, excluded_paths(src_root)))
	print(render(metrics))
	if args.json_path:
		Path(args.json_path).write_text(metrics.to_json() + "\n", encoding="utf-8")


if __name__ == "__main__":
	main()

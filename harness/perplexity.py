"""La perplexité du code, mesurée par un modèle de langage local (https://github.com/dascritch/machincast/issues/1274).

La perplexité est l'exponentielle de la perte moyenne par token : elle dit combien le code est prévisible pour le
modèle. Un score bas signifie un code très idiomatique ou répétitif, un score haut un code qui surprend le modèle.
Ce n'est pas une note de qualité : un code correct et inventif surprend plus qu'un boilerplate médiocre. L'outil
sert à repérer des zones à relire et à suivre une évolution à modèle constant ; deux modèles ne se comparent pas.

Le modèle (`torch` et `transformers`) est une dépendance lourde, installée à part, jamais exigée par le dépôt :

	pip install torch transformers
	python -m harness.perplexity src/machincast/player --format md

Les tests injectent une doublure du scoreur : la suite ne télécharge jamais de modèle.
"""

import argparse
import ast
import csv
import io
import json
import math
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from enum import Enum, auto
from importlib import import_module
from pathlib import Path
from typing import Any

# Un scoreur donne, pour un texte, son nombre de tokens et la somme de leurs logarithmes de probabilité.
Scorer = Callable[[str], tuple[int, float]]

# Sous une vingtaine de tokens, la perplexité est du bruit de style : deux ou trois tokens surprenants font la moyenne.
MIN_TOKENS = 24

DEFAULT_MODEL = "Qwen/Qwen2.5-Coder-0.5B"


@dataclass
class Segment:
	"""Une zone d'un fichier : le module entier, une classe, une fonction ou une méthode."""

	name: str
	line: int
	lines: int
	text: str
	tokens: int = 0
	perplexity: float | None = None


@dataclass
class FileReport:
	path: str
	segments: list[Segment]


def perplexity(total_logprob: float, tokens: int) -> float:
	return math.exp(-total_logprob / tokens)


def windows(length: int, size: int, stride: int) -> Iterator[tuple[int, int]]:
	"""Les fenêtres `[début, fin)` qui couvrent un texte de `length` tokens, chacune de `size` au plus."""
	start = 0
	while start < length:
		end = min(start + size, length)
		yield (start, end)
		if end >= length:
			return
		start += stride


def segments(source: str) -> list[Segment]:
	"""Le découpage d'un fichier Python : le module entier, puis chaque classe, fonction et méthode."""
	tree = ast.parse(source)
	lines = source.splitlines()
	found = [Segment(name="<module>", line=1, lines=len(lines), text=source)]
	_collect(list(tree.body), "", lines, found)
	return found


def _collect(nodes: list[ast.AST], prefix: str, lines: list[str], found: list[Segment]) -> None:
	"""Ramasse les segments d'une liste de nœuds, qualifiés par leurs parents : `Engine.play` pour une méthode."""
	for node in nodes:
		if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
			qualified = node.name
			if prefix:
				qualified = f"{prefix}.{node.name}"
			end = node.end_lineno or node.lineno
			text = "\n".join(lines[node.lineno - 1 : end])
			found.append(Segment(name=qualified, line=node.lineno, lines=end - node.lineno + 1, text=text))
			_collect(list(node.body), qualified, lines, found)
		else:
			_collect(list(ast.iter_child_nodes(node)), prefix, lines, found)


def score_source(path: str, source: str, scorer: Scorer) -> FileReport:
	"""La perplexité de chaque segment assez long d'un fichier ; les zones d'un token ou deux ne sont pas scorées."""
	scored: list[Segment] = []
	for segment in segments(source):
		tokens, total_logprob = scorer(segment.text)
		segment.tokens = tokens
		if tokens >= MIN_TOKENS:
			segment.perplexity = perplexity(total_logprob, tokens)
		scored.append(segment)
	return FileReport(path=path, segments=scored)


def render_json(reports: list[FileReport]) -> str:
	data = []
	for report in reports:
		data.append(
			{
				"path": report.path,
				"segments": [
					{
						"name": segment.name,
						"line": segment.line,
						"lines": segment.lines,
						"tokens": segment.tokens,
						"perplexity": segment.perplexity,
					}
					for segment in report.segments
				],
			}
		)
	return json.dumps(data, indent=2, ensure_ascii=False)


def render_csv(reports: list[FileReport]) -> str:
	output = io.StringIO()
	writer = csv.writer(output)
	writer.writerow(["fichier", "segment", "ligne", "lignes", "tokens", "perplexité"])
	for report in reports:
		for segment in report.segments:
			writer.writerow(
				[report.path, segment.name, segment.line, segment.lines, segment.tokens, segment.perplexity or ""]
			)
	return output.getvalue()


def render_markdown(reports: list[FileReport]) -> str:
	"""Deux tableaux triés par perplexité décroissante : les fichiers d'abord, puis le détail par fonction.

	La perplexité est déjà un ratio par token — l'exponentielle de la perte moyenne par token — ; la colonne
	`tokens` donne la taille sur laquelle la moyenne porte, pour la pondérer de tête.
	"""
	lines = [
		"<!-- perplexity-du-code -->",
		"# Perplexité du code",
		"",
		"Un score bas signifie un code très prévisible pour le modèle ; un score haut un code qui le surprend.",
		"Ce n'est pas une note de qualité : les scores se comparent à modèle constant, jamais d'un modèle à l'autre.",
		"La perplexité est un ratio par token : la colonne tokens dit sur quelle taille la moyenne porte.",
		"",
		"## Fichiers",
		"",
		"| perplexité | tokens | fichier |",
		"| --- | --- | --- |",
	]
	modules = []
	for report in reports:
		for segment in report.segments:
			if segment.name == "<module>" and segment.perplexity is not None:
				modules.append((report.path, segment))
	modules.sort(key=lambda row: -(row[1].perplexity or 0.0))
	for path, segment in modules:
		lines.append(f"| {segment.perplexity:.1f} | {segment.tokens} | `{path}` |")
	lines += [
		"",
		"## Fonctions",
		"",
		"| perplexité | tokens | fichier | segment | ligne |",
		"| --- | --- | --- | --- | --- |",
	]
	rows = []
	for report in reports:
		for segment in report.segments:
			if segment.name != "<module>" and segment.perplexity is not None:
				rows.append((report.path, segment))
	rows.sort(key=lambda row: -(row[1].perplexity or 0.0))
	for path, segment in rows:
		lines.append(f"| {segment.perplexity:.1f} | {segment.tokens} | `{path}` | `{segment.name}` | {segment.line} |")
	return "\n".join(lines) + "\n"


@dataclass
class ReportRow:
	"""Une ligne d'un rapport déjà calculé : le croiser avec la complexité ne demande pas le modèle."""

	path: str
	segment: str
	line: int
	tokens: int
	perplexity: float


@dataclass
class Complexities:
	"""Les complexités cyclomatiques d'un fichier : par fonction, par classe (WMC) et en tout."""

	functions: dict[str, int]
	wmc: dict[str, int]
	total: int


def parse_rows(markdown: str) -> list[ReportRow]:
	"""Les lignes d'un rapport de perplexité, ancien format comme nouveau : la forme des lignes est la même."""
	rows = []
	for line in markdown.splitlines():
		cells = [cell.strip() for cell in line.split("|")]
		cells = [cell for cell in cells if cell]
		if len(cells) == 3 and cells[2].startswith("`"):
			row = _row(cells, 0)
			if row is not None:
				rows.append(row)
		if len(cells) == 5 and cells[2].startswith("`"):
			row = _row(cells, 1)
			if row is not None:
				rows.append(row)
	return rows


def _row(cells: list[str], with_segment: int) -> ReportRow | None:
	try:
		perplexity_value = float(cells[0])
		tokens = int(cells[1])
	except ValueError:
		return None
	path = cells[2].strip("`")
	if with_segment:
		segment = cells[3].strip("`")
		line = int(cells[4])
	else:
		segment = "<module>"
		line = 1
	return ReportRow(path=path, segment=segment, line=line, tokens=tokens, perplexity=perplexity_value)


def complexities_of(path: str, source: str) -> Complexities:
	"""La complexité cyclomatique de chaque fonction, le WMC de chaque classe et le total du fichier.

	Réutilise la mesure de référence du harnais (radon), isolée derrière des fonctions typées.
	"""
	from harness.metrics.complexity import measure
	from harness.metrics.sources import SourceFile

	measured = measure(SourceFile.from_text(path, source))
	functions: dict[str, int] = {}
	wmc: dict[str, int] = {}
	total = 0
	for function in measured:
		functions[function.name] = function.cyclomatic
		total += function.cyclomatic
		if "." in function.name:
			class_name = function.name.rsplit(".", 1)[0]
			wmc[class_name] = wmc.get(class_name, 0) + function.cyclomatic
	return Complexities(functions=functions, wmc=wmc, total=total)


def render_crossed(rows: list[ReportRow], by_path: dict[str, Complexities]) -> str:
	"""Le rapport croisé : la perplexité en face de la complexité cyclomatique, trié par perplexité décroissante.

	La colonne centrale se lit selon la ligne : la cyclomatique d'une fonction, le WMC d'une classe, le total
	d'un module. Une ligne sans complexité lisible (fichier absent, segment non trouvé) laisse la case vide.
	"""
	lines = [
		"# Perplexité × complexité",
		"",
		"La perplexité croisée avec la complexité cyclomatique (radon) : une fonction surprenante et complexe se relit en premier.",
		"La colonne centrale est la cyclomatique d'une fonction, le WMC d'une classe, le total cyclomatique d'un module.",
		"",
		"| perplexité | tokens | CC / WMC | fichier | segment | ligne |",
		"| --- | --- | --- | --- | --- | --- |",
	]
	sorted_rows = sorted(rows, key=lambda row: -row.perplexity)
	for row in sorted_rows:
		complexity = _complexity_of_row(row, by_path.get(row.path))
		lines.append(
			f"| {row.perplexity:.1f} | {row.tokens} | {complexity} | `{row.path}` | `{row.segment}` | {row.line} |"
		)
	return "\n".join(lines) + "\n"


def _complexity_of_row(row: ReportRow, complexities: Complexities | None) -> str:
	if complexities is None:
		return ""
	if row.segment == "<module>":
		return str(complexities.total)
	if row.segment in complexities.functions:
		return str(complexities.functions[row.segment])
	if row.segment in complexities.wmc:
		return str(complexities.wmc[row.segment])
	return ""


def hugging_face_scorer(model_name: str, *, window_size: int = 1024) -> Scorer:
	"""Le scoreur d'un modèle HuggingFace local, téléchargé au premier appel.

	Les fenêtres sont indépendantes : une fenêtre ne reçoit pas le contexte de la précédente, ce qui surestime la
	perplexité des fichiers longs. L'écart est le même pour tous les fichiers, à modèle constant.
	"""
	torch = import_module("torch")
	transformers = import_module("transformers")
	device = _device(torch)
	tokenizer = transformers.AutoTokenizer.from_pretrained(model_name)
	model = transformers.AutoModelForCausalLM.from_pretrained(model_name, dtype=torch.float32).to(device)
	model.eval()

	def score(text: str) -> tuple[int, float]:
		ids = tokenizer.encode(text)
		if len(ids) == 0:
			return (0, 0.0)
		total_tokens = 0
		total_logprob = 0.0
		with torch.no_grad():
			for start, end in windows(len(ids), window_size, window_size):
				logprob, tokens = _score_window(torch, model, ids[start:end], device)
				total_logprob += logprob
				total_tokens += tokens
		return (total_tokens, total_logprob)

	return score


def _device(torch: Any) -> Any:
	if torch.cuda.is_available():
		return torch.device("cuda")
	if torch.backends.mps.is_available():
		return torch.device("mps")
	return torch.device("cpu")


def _score_window(torch: Any, model: Any, ids: list[int], device: Any) -> tuple[float, int]:
	"""La perte d'une fenêtre : le modèle décale lui-même les étiquettes, chaque token est prédit par les précédents."""
	if len(ids) < 2:
		return (0.0, 0)
	input_ids = torch.tensor([ids], device=device)
	outputs = model(input_ids=input_ids, labels=input_ids)
	loss = float(outputs.loss)
	# La perte du modèle est moyennée sur len(ids) - 1 prédictions ; le premier token n'est jamais prédit.
	predictions = len(ids) - 1
	return (-loss * predictions, predictions)


def _python_files(paths: list[str]) -> Iterator[Path]:
	for raw in paths:
		path = Path(raw)
		if path.is_file():
			yield path
		if path.is_dir():
			yield from sorted(path.rglob("*.py"))


MARKER = "<!-- perplexity-du-code -->"


class PublishResult(Enum):
	"""L'issue d'une publication : rien sans PR ouverte, un commentaire créé ou mis à jour sinon."""

	NO_PR = auto()
	POSTED = auto()
	UPDATED = auto()


def gh_run(args: list[str]) -> str:
	"""Lance gh et donne sa sortie standard, avec un délai : une API lente ne bloque pas l'outil."""
	completed = subprocess.run(["gh", *args], capture_output=True, text=True, check=True, timeout=60)
	return completed.stdout


def find_pr(run: Callable[[list[str]], str], repo: str, branch: str) -> int | None:
	"""Le numéro de la PR ouverte pour la branche, rien sans elle."""
	output = run(["pr", "list", "--repo", repo, "--head", branch, "--state", "open", "--json", "number"])
	found = json.loads(output)
	if not found:
		return None
	return int(found[0]["number"])


def publish(run: Callable[[list[str]], str], repo: str, branch: str, body: str) -> PublishResult:
	"""Publie le rapport en commentaire de la PR de la branche, en mettant à jour le commentaire existant."""
	pr = find_pr(run, repo, branch)
	if pr is None:
		return PublishResult.NO_PR
	comments = json.loads(run(["api", f"repos/{repo}/issues/{pr}/comments"]))
	for comment in comments:
		if MARKER in str(comment.get("body", "")):
			run(["api", "--method", "PATCH", f"repos/{repo}/issues/comments/{comment['id']}", "-f", f"body={body}"])
			return PublishResult.UPDATED
	run(["api", "--method", "POST", f"repos/{repo}/issues/{pr}/comments", "-f", f"body={body}"])
	return PublishResult.POSTED


# GitHub refuse un commentaire de plus de 65536 caractères : le rapport complet reste dans perplexity.md.
MAX_COMMENT = 65000


def fit_comment(markdown: str, limit: int = MAX_COMMENT) -> str:
	"""Le rapport, tronqué aux lignes du tableau qui entrent dans la limite d'un commentaire GitHub."""
	if len(markdown) <= limit:
		return markdown
	lines = markdown.splitlines()
	kept: list[str] = []
	index = 0
	for line in lines:
		kept.append(line)
		index += 1
		if line.startswith("| ---"):
			break
	total = len("\n".join(kept)) + 1
	rows = lines[index:]
	dropped = 0
	for row in rows:
		if total + len(row) + 200 > limit:
			dropped += 1
		else:
			kept.append(row)
			total += len(row) + 1
	kept.append("")
	kept.append(
		f"*Rapport tronqué : {dropped} lignes de plus dans `perplexity.md`, à la racine de la copie de travail.*"
	)
	return "\n".join(kept) + "\n"


def current_branch() -> str:
	completed = subprocess.run(
		["git", "branch", "--show-current"], capture_output=True, text=True, check=True, timeout=10
	)
	return completed.stdout.strip()


def upstream_remote() -> str:
	"""Le dépôt amont au sens des règles du projet : `upstream` s'il existe, `origin` sinon."""
	completed = subprocess.run(
		["git", "remote", "get-url", "upstream"], capture_output=True, text=True, check=False, timeout=10
	)
	url = completed.stdout.strip()
	if not url:
		completed = subprocess.run(
			["git", "remote", "get-url", "origin"], capture_output=True, text=True, check=True, timeout=10
		)
		url = completed.stdout.strip()
	return url.removesuffix(".git").split("github.com/", 1)[-1].split("github.com:", 1)[-1]


def main() -> int:
	parser = argparse.ArgumentParser(
		description="La perplexité du code Python, mesurée par un modèle de langage local."
	)
	parser.add_argument("paths", nargs="*", help="fichiers ou répertoires Python")
	parser.add_argument("--model", default=DEFAULT_MODEL, help="modèle HuggingFace local ou à télécharger")
	parser.add_argument("--format", choices=["md", "csv", "json"], default="md", help="format du rapport")
	parser.add_argument("--output", help="fichier du rapport ; la sortie standard sans lui")
	parser.add_argument(
		"--publish",
		action="store_true",
		help="publie le rapport Markdown en commentaire de la PR de la branche courante",
	)
	parser.add_argument(
		"--republish",
		action="store_true",
		help="republie le dernier rapport, perplexity.md, sans refaire les calculs",
	)
	parser.add_argument(
		"--addComplexity",
		action="store_true",
		help="croise perplexity.md avec la complexité cyclomatique dans perplexity+complexity.md, sans refaire les calculs",
	)
	args = parser.parse_args()

	if args.republish:
		_republish_report()
		return 0
	if args.addComplexity:
		_add_complexity()
		return 0
	if not args.paths:
		parser.error("donner au moins un chemin, ou --republish")

	scorer = hugging_face_scorer(args.model)
	reports = []
	for path in _python_files(args.paths):
		try:
			source = path.read_text(encoding="utf-8")
		except UnicodeDecodeError:
			source = ""
		if source:
			reports.append(score_source(str(path), source, scorer))

	if args.format == "json":
		rendered = render_json(reports) + "\n"
	if args.format == "csv":
		rendered = render_csv(reports)
	if args.format == "md":
		rendered = render_markdown(reports)

	if args.publish:
		_publish_report(rendered)
		return 0
	if args.output:
		Path(args.output).write_text(rendered, encoding="utf-8")
	else:
		sys.stdout.write(rendered)
	return 0


def _publish_report(rendered: str) -> None:
	"""Écrit `perplexity.md` à la racine de la copie de travail, ignoré par git, et le publie si une PR est ouverte."""
	report_path = Path("perplexity.md")
	report_path.write_text(rendered, encoding="utf-8")
	_publish_text(fit_comment(rendered), report_path)


def _add_complexity() -> None:
	"""Croise le dernier rapport avec la complexité cyclomatique, sans le modèle : radon suffit, et il est rapide."""
	report_path = Path("perplexity.md")
	if not report_path.exists():
		print("Pas de rapport local : lancer d'abord la mesure avec --publish.")
		raise SystemExit(1)
	rows = parse_rows(report_path.read_text(encoding="utf-8"))
	by_path: dict[str, Complexities] = {}
	for row in rows:
		if row.path not in by_path:
			source_path = Path(row.path)
			if source_path.exists():
				by_path[row.path] = complexities_of(row.path, source_path.read_text(encoding="utf-8"))
	crossed_path = Path("perplexity+complexity.md")
	crossed_path.write_text(render_crossed(rows, by_path), encoding="utf-8")
	print(f"Rapport croisé dans {crossed_path.resolve()}")


def _republish_report() -> None:
	"""Republie le dernier rapport sans refaire les calculs : le modèle n'est ni chargé ni téléchargé."""
	report_path = Path("perplexity.md")
	if not report_path.exists():
		print("Pas de rapport local : lancer d'abord la mesure avec --publish.")
		raise SystemExit(1)
	_publish_text(fit_comment(report_path.read_text(encoding="utf-8")), report_path)


def _publish_text(body: str, report_path: Path) -> None:
	"""La publication elle-même ; un échec de l'API laisse le rapport local et le dit."""
	try:
		result = publish(gh_run, upstream_remote(), current_branch(), body)
	except (subprocess.CalledProcessError, subprocess.TimeoutExpired) as error:
		print(f"La publication a échoué ({error}) : le rapport reste dans {report_path.resolve()}")
		return
	if result == PublishResult.NO_PR:
		print(f"Pas de PR ouverte pour la branche courante : le rapport reste dans {report_path.resolve()}")
	else:
		print(
			f"Rapport publié en commentaire de la PR ({result.name.lower()}) ; copie locale dans {report_path.resolve()}"
		)


if __name__ == "__main__":
	raise SystemExit(main())

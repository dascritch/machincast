"""Le commentaire de qualité d'une PR : ruff sur tout le dépôt, mypy sur `src/`, et les règles d'architecture, comparées
à leur référence (https://github.com/dascritch/machincast/issues/906).

`python -m harness.quality --output qualite.md`

Un problème trouvé fait sortir le module en erreur, et le job de qualité échoue.
"""

import argparse
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

MARKER = "<!-- machincast-qualite -->"
MAX_LINES = 120

_PATTERNS = {
	"ruff-check": r"Found (\d+) error",
	"ruff-format": r"(\d+) files? would be reformatted",
	"mypy": r"Found (\d+) error",
	"architecture": r"Écarts de plus que la référence : (\d+)",
}


@dataclass(frozen=True)
class Report:
	"""Un outil passé sur le code : sa commande, sa sortie, et le nombre de problèmes trouvés."""

	name: str
	command: tuple[str, ...]
	output: str
	problems: int
	returncode: int


def run(name: str, command: tuple[str, ...], kind: str) -> Report:
	"""Lance un outil, sans lever : son échec est un résultat, pas une exception."""
	try:
		result = subprocess.run(list(command), check=False, capture_output=True, text=True, timeout=600)
	except FileNotFoundError:
		return Report(name, command, f"{command[0]} introuvable", 1, 127)
	output = (result.stdout + result.stderr).strip()
	return Report(name, command, output, _problems(kind, output, result.returncode), result.returncode)


def _problems(kind: str, output: str, returncode: int) -> int:
	found = re.search(_PATTERNS[kind], output)
	if found is not None:
		return int(found.group(1))
	if returncode == 0:
		return 0
	return 1


def has_problems(reports: list[Report]) -> bool:
	return any(report.problems for report in reports)


def render(reports: list[Report]) -> str:
	lines = [
		MARKER,
		"## 🔍 Qualité du code",
		"",
		"Ruff sur tout le dépôt, mypy sur `src/`, et les règles d'architecture : aucune n'a plus d'écarts que sa référence.",
		"Un problème dans l'un de ces contrôles fait échouer le job de qualité.",
		"",
		"| Contrôle | Problèmes |",
		"|---|---:|",
	]
	for report in reports:
		lines.append(f"| {report.name} | {report.problems} |")
	lines.append("")
	for report in reports:
		lines.extend(_details(report))
		lines.append("")
	return "\n".join(lines).rstrip() + "\n"


def _details(report: Report) -> list[str]:
	command = " ".join(report.command)
	return [
		f"<details><summary>{report.name} — <code>{command}</code></summary>",
		"",
		"~~~text",
		_truncated(report.output),
		"~~~",
		"</details>",
	]


def _truncated(output: str) -> str:
	lines = output.splitlines()
	if len(lines) <= MAX_LINES:
		return output
	kept = lines[:MAX_LINES]
	kept.append(f"… {len(lines) - MAX_LINES} lignes de plus.")
	return "\n".join(kept)


REPORTS = (
	("Ruff", ("ruff", "check", ".", "--output-format=concise"), "ruff-check"),
	("Ruff format", ("ruff", "format", "--check", "."), "ruff-format"),
	("Mypy", ("mypy", "--strict", "src/"), "mypy"),
	("Architecture", ("python", "-m", "harness.architecture", "--summary"), "architecture"),
)


def main() -> None:
	parser = argparse.ArgumentParser(
		prog="harness.quality", description="Qualité du code d'une PR : ruff, mypy et architecture."
	)
	parser.add_argument("--output", help="écrit le commentaire dans ce fichier (sinon, sur la sortie)")
	args = parser.parse_args()
	reports = []
	for name, command, kind in REPORTS:
		reports.append(run(name, command, kind))
	card = render(reports)
	if args.output:
		Path(args.output).write_text(card, encoding="utf-8")
	else:
		print(card)
	if has_problems(reports):
		raise SystemExit(1)


if __name__ == "__main__":
	main()

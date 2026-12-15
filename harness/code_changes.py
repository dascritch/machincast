"""La PR modifie-t-elle du code ? Les jobs de la CI qui vérifient le code n'en dépendent qu'à cette condition.

`python -m harness.code_changes --base <sha> --head <sha> [--github-output <fichier>]`

Écrit `code=true` ou `code=false`, sur la sortie et, avec `--github-output`, dans le fichier des sorties du job
(`$GITHUB_OUTPUT`). Un fichier de documentation est une page ou une image de documentation : tout `doc/`, et hors de
`src/` ou du `src/` d'un plugin, le Markdown et les images. Le Markdown de `src/` (nouveautés, modèles) sert au code.
Tout autre fichier est du code : source, tests, configuration, CI, traductions.
"""

import argparse
import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

DOCUMENTATION_DIRECTORY = "doc"
DOCUMENTATION_SUFFIXES = frozenset({".md", ".png", ".svg", ".jpg", ".jpeg", ".gif", ".webp", ".mmd"})
DOCUMENTATION_FILES = frozenset({"LICENSE"})
SOURCE_DIRECTORY = "src"


def is_documentation(path: str) -> bool:
	"""Le fichier est une page ou une image de documentation, hors des sources."""
	parts = PurePosixPath(path).parts
	if parts[0] == DOCUMENTATION_DIRECTORY:
		return True
	if SOURCE_DIRECTORY in parts:
		return False
	if path in DOCUMENTATION_FILES:
		return True
	return PurePosixPath(path).suffix.lower() in DOCUMENTATION_SUFFIXES


def touches_code(paths: Iterable[str]) -> bool:
	"""Au moins un fichier modifié est du code. Aucun fichier modifié compte comme du code, par prudence."""
	found = False
	for path in paths:
		found = True
		if not is_documentation(path):
			return True
	return not found


def changed_paths(base: str, head: str) -> list[str]:
	"""Les fichiers modifiés entre la base de la PR et sa tête, depuis leur ancêtre commun."""
	result = subprocess.run(
		["git", "diff", "--name-only", f"{base}...{head}"], check=True, capture_output=True, text=True
	)
	return [line for line in result.stdout.splitlines() if line != ""]


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--base", required=True, help="commit de la branche de base")
	parser.add_argument("--head", required=True, help="commit de tête de la PR")
	parser.add_argument("--github-output", type=Path, help="fichier des sorties du job, $GITHUB_OUTPUT")
	arguments = parser.parse_args()
	line = f"code={str(touches_code(changed_paths(arguments.base, arguments.head))).lower()}"
	print(line)
	if arguments.github_output is not None:
		with arguments.github_output.open("a", encoding="utf-8") as output:
			output.write(line + "\n")


if __name__ == "__main__":
	main()

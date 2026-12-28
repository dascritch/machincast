"""Ce que Claude Code lance après chaque fichier modifié (https://github.com/dascritch/machincast/issues/1155).

Réglé dans .claude/settings.json. L'agent reçoit aussitôt le fichier, la ligne et la règle enfreinte, sans attendre la CI :
seules jouent les règles d'architecture suivies partout, sur le seul fichier modifié, s'il est de Machin player ou des plugins.
Les cycles d'imports lisent tous les modules : un cycle traverse plusieurs fichiers.
Sans dépendance : le python3 du poste suffit.
"""

import json
import sys
from pathlib import Path

from harness import architecture
from harness.source_code import ROOT, Source

WATCHED = ("src/machincast/player/", "src/machincast/plugins/", "plugins/")
"""Là où un plugin rencontre le cœur audio."""
REFUSED = 2
"""Le code de sortie dont Claude Code rend le texte à l'agent."""


def is_watched(path: str) -> bool:
	return (path.startswith(WATCHED)) and (path.endswith(".py")) and ("/tests/" not in path)


def broken_rules(source: Source, root: Path = ROOT) -> list[str]:
	said: list[str] = []
	for rule in architecture.RULES:
		if rule.blocking:
			gaps = rule.gaps([source])
			if rule.find_all is not None:
				gaps = rule.gaps(architecture.sources(root))
			for gap in gaps:
				said.append(f"{gap} (règle {rule.number}, {rule.text})")
	return said


def main(event: str, root: Path = ROOT) -> int:
	"""event : ce que Claude Code écrit sur l'entrée standard."""
	file = Path(json.loads(event)["tool_input"]["file_path"])
	if (not file.is_relative_to(root)) or (not is_watched(file.relative_to(root).as_posix())):
		return 0
	broken = broken_rules(Source.from_text(file.relative_to(root).as_posix(), file.read_text(encoding="utf-8")), root)
	if broken == []:
		return 0
	sys.stderr.write("Règles d'architecture enfreintes, doc/fr/regles/architecture.md :\n")
	sys.stderr.writelines(f"{line}\n" for line in broken)
	return REFUSED


if __name__ == "__main__":
	sys.exit(main(sys.stdin.read()))

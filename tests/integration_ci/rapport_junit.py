"""Résumé Markdown d'un rapport JUnit XML, pour la page du run CI (https://github.com/dascritch/machincast/issues/772).

Usage : python3 tests/integration_ci/rapport_junit.py <fichier.xml> >> "$GITHUB_STEP_SUMMARY"
Le rapport complet reste joint au run, en artefact ; ce résumé donne le bilan et les cas en échec, sans relancer
les tests.
"""

import sys
import xml.etree.ElementTree as ElementTree


def resume(path: str) -> str:
	root = ElementTree.parse(path).getroot()
	suites = [root]
	if root.tag != "testsuite":
		suites = list(root.iter("testsuite"))
	total = failed = skipped = 0
	lignes: list[str] = []
	for suite in suites:
		for case in suite.iter("testcase"):
			total += 1
			name = f"{case.get('classname', '')}::{case.get('name', '')}"
			problem = case.find("failure")
			if problem is None:
				problem = case.find("error")
			if problem is not None:
				failed += 1
				message = ((problem.get("message")) or ("")).replace("|", "\\|").replace("\n", " ")
				lignes.append(f"| ❌ échec | `{name}` | {message[:200]} |")
			else:
				if case.find("skipped") is not None:
					skipped += 1
					lignes.append(f"| ⏭️ ignoré | `{name}` | |")
				else:
					lignes.append(f"| ✅ réussi | `{name}` | |")
	passed = total - failed - skipped
	bilan = f"**{total} cas** : {passed} réussis, {failed} en échec, {skipped} ignorés"
	entete = "| Résultat | Cas | Détail |\n| --- | --- | --- |"
	return f"### Rapport de tests\n\n{bilan}\n\n{entete}\n" + "\n".join(lignes) + "\n"


if __name__ == "__main__":
	sys.stdout.write(resume(sys.argv[1]))

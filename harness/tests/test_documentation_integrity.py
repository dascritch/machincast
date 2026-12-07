"""Vérification de l'intégrité de la documentation pour le harnais."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC_FR = ROOT / "doc" / "fr"
LINK = re.compile(r"\]\(([^)#\s]+)(?:#[^)]*)?\)")


def test_every_guide_page_is_linked_in_its_readme() -> None:
	"""Chaque page d'un guide figure dans le sommaire README.md de son répertoire."""
	for folder in ("utilisateur", "administration", "developpement"):
		directory = DOC_FR / folder
		readme = directory / "README.md"
		assert readme.exists(), f"{readme} introuvable"
		linked = set(LINK.findall(readme.read_text(encoding="utf-8")))
		missing = [
			page.name
			for page in sorted(directory.glob("*.md"))
			if page.name != "README.md" and page.name not in linked
		]
		assert not missing, f"Dans doc/fr/{folder}, pages manquantes dans README.md : {missing}"

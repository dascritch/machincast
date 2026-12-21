"""Les liens de la documentation qui sortent de doc/ renvoient au dépôt sur GitHub, dans la version publiée
(https://github.com/dascritch/machincast/issues/969).

Le site est construit par MkDocs à partir de doc/ : un lien vers un fichier du dépôt (INSTALL.md, un plugin, le code…) n'y
mène nulle part. Ce module, déclaré dans `hooks` de mkdocs.yml, les réécrit vers GitHub avant la construction.
"""

import os
import posixpath
import re
from collections.abc import Callable
from pathlib import Path

REPOSITORY = "https://github.com/dascritch/machincast"
LINK = re.compile(r"\]\((?!(?:[a-z][a-z0-9+.-]*:|#|/))([^)\s#]+)(#[^)\s]*)?\)")
"""Le lien relatif d'un lien Markdown, sans ancre, puis son ancre ; ni adresse absolue, ni ancre seule."""
DOCUMENTATION = "doc"
ROOT = Path(__file__).resolve().parent.parent


def rewrite_links(markdown: str, page: str, ref: str, is_directory: Callable[[str], bool]) -> str:
	"""Réécrit les liens relatifs de la page, un chemin de doc/ comme `fr/regles/tests.md`, qui sortent de doc/."""
	folder = posixpath.dirname(page)

	def rewrite(link: re.Match[str]) -> str:
		resolved = posixpath.normpath(posixpath.join(DOCUMENTATION, folder, link.group(1)))
		if resolved.startswith(DOCUMENTATION + "/"):
			return link.group(0)
		kind = "tree" if is_directory(resolved) else "blob"
		return f"]({REPOSITORY}/{kind}/{ref}/{resolved}{link.group(2) or ''})"

	return LINK.sub(rewrite, markdown)


def on_page_markdown(markdown: str, page: object, **_: object) -> str:
	"""Point d'entrée de MkDocs ; la version est dans PAGES_REF (`main` par défaut, un tag à la publication)."""
	source = str(getattr(getattr(page, "file", None), "src_uri", ""))
	ref = os.environ.get("PAGES_REF", "main")
	return rewrite_links(markdown, source, ref, lambda path: (ROOT / path).is_dir())

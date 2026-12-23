"""Les liens de la documentation qui sortent de doc/ renvoient au dépôt sur GitHub, dans la version publiée
(https://github.com/dascritch/machincast/issues/969).

Le site est construit par Zensical (https://github.com/dascritch/machincast/issues/977) : un lien vers un fichier du dépôt
(INSTALL.md, un plugin, le code…) n'y mène nulle part. « python -m harness.site_links », lancé avant « zensical build »,
prépare dans _doc/ une copie de doc/ où ces liens mènent à GitHub, à la version de PAGES_REF (`main` par défaut, un tag à
la publication), et dans _zensical.toml la configuration du site avec son menu.
"""

import json
import os
import posixpath
import re
import shutil
from collections.abc import Callable
from pathlib import Path

REPOSITORY = "https://github.com/dascritch/machincast"
LINK = re.compile(r"\]\((?!(?:[a-z][a-z0-9+.-]*:|#|/))([^)\s#]+)(#[^)\s]*)?\)")
"""Le lien relatif d'un lien Markdown, sans ancre, puis son ancre ; ni adresse absolue, ni ancre seule."""
IMAGE = re.compile(r'(?<=<img src=")\.\./[^"]+')
"""L'adresse relative d'une image posée en HTML, pour sa taille."""
DOCUMENTATION = "doc"
PREPARED = "_doc"
CONFIGURATION = "_zensical.toml"
DRESSING = Path("pages") / "assets"
"""La feuille de style et les images du site, qui ne sont pas de la documentation."""
LANGUAGES = {"en": "English", "fr": "Français"}
GUIDES = ("utilisateur", "administration", "developpement", "regles")
"""Les répertoires de chaque langue, dans l'ordre du menu : l'antenne d'abord."""
LABELS = {
	"en/regles": "Development rules",
	"en/spec": "Specification",
	"en/utilisateur/aide": "Help on each tab",
	"fr/regles": "Règles de développement",
	"fr/spec": "Spécification",
	"fr/utilisateur/aide": "Aide de chaque onglet",
}
"""Le nom des répertoires sans README.md ; les autres prennent son titre."""
type Navigation = list[str | dict[str, Navigation]]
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

	def rewrite_image(source: re.Match[str]) -> str:
		resolved = posixpath.normpath(posixpath.join(DOCUMENTATION, folder, source.group()))
		if resolved.startswith(DOCUMENTATION + "/"):
			return source.group()
		return f"{REPOSITORY}/raw/{ref}/{resolved}"

	return IMAGE.sub(rewrite_image, LINK.sub(rewrite, markdown))


def _title(page: Path, default: str) -> str:
	"""Le titre de la page, sa première ligne « # … »."""
	if page.is_file():
		for line in page.read_text(encoding="utf-8").splitlines():
			if line.startswith("# "):
				return line.removeprefix("# ").strip()
	return default


def _section(documentation: Path, folder: Path, contents: Path) -> dict[str, Navigation]:
	"""Le sommaire d'un répertoire, puis ses pages et ses sous-répertoires dans l'ordre où il les cite ; ceux qu'il ne
	cite pas viennent à la fin."""
	name = folder.relative_to(documentation).as_posix()
	summary = contents.read_text(encoding="utf-8") if contents.is_file() else ""

	def rank(entry: Path) -> tuple[int, bool, str]:
		position = summary.find(f"]({entry.relative_to(contents.parent).as_posix()}")
		return (position if position >= 0 else len(summary), entry.is_dir(), entry.name)

	entries: Navigation = [contents.relative_to(documentation).as_posix()] if contents.is_file() else []
	for entry in sorted(folder.iterdir(), key=rank):
		if entry.is_dir() and any(entry.rglob("*.md")):
			entries.append(_section(documentation, entry, entry / "README.md"))
		if entry.suffix == ".md" and entry != contents:
			entries.append(entry.relative_to(documentation).as_posix())
	return {LABELS.get(name, _title(contents, folder.name)): entries}


def _guides(documentation: Path, folder: Path) -> Navigation:
	"""Les guides d'une langue, puis ses pages seules ; celle qui a un répertoire à son nom, spec.md, en est le sommaire
	(https://github.com/dascritch/machincast/issues/987)."""
	entries: Navigation = []
	for guide in GUIDES:
		if (folder / guide).is_dir():
			entries.append(_section(documentation, folder / guide, folder / guide / "README.md"))
	for page in sorted(folder.glob("*.md")):
		if (folder / page.stem).is_dir():
			entries.append(_section(documentation, folder / page.stem, page))
		else:
			entries.append(page.relative_to(documentation).as_posix())
	return entries


def navigation(documentation: Path) -> Navigation:
	"""Le menu du site, déduit des pages : une version publiée après coup a le sien."""
	menu: Navigation = ["index.md"]
	for language, label in LANGUAGES.items():
		folder = documentation / language
		if folder.is_dir():
			menu.append({label: _guides(documentation, folder)})
	return menu


def _toml(value: object) -> str:
	"""Le menu en TOML : des textes, des listes et des tables en ligne."""
	if isinstance(value, dict):
		return "{ " + ", ".join(f"{_toml(key)} = {_toml(entry)}" for key, entry in value.items()) + " }"
	if isinstance(value, list):
		return "[" + ", ".join(_toml(entry) for entry in value) + "]"
	return json.dumps(value, ensure_ascii=False)


def prepare(root: Path, ref: str) -> None:
	"""Copie doc/ et l'habillage du site dans _doc/, les liens qui sortent de doc/ réécrits, et zensical.toml, avec le
	menu, dans _zensical.toml : c'est ce que construit Zensical."""
	target = root / PREPARED
	shutil.rmtree(target, ignore_errors=True)
	shutil.copytree(root / DOCUMENTATION, target)
	shutil.copytree(root / DRESSING, target / DRESSING.name)
	for page in sorted(target.rglob("*.md")):
		markdown = page.read_text(encoding="utf-8")
		source = page.relative_to(target).as_posix()
		page.write_text(rewrite_links(markdown, source, ref, lambda path: (root / path).is_dir()), encoding="utf-8")
	configuration = (root / "zensical.toml").read_text(encoding="utf-8")
	menu = f"[project]\nnav = {_toml(navigation(target))}\n"
	(root / CONFIGURATION).write_text(configuration.replace("[project]\n", menu, 1), encoding="utf-8")


if __name__ == "__main__":
	prepare(ROOT, os.environ.get("PAGES_REF", "main"))

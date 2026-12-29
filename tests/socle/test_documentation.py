"""Étapes des scénarios de la documentation d'installation (https://github.com/dascritch/machincast/issues/71)."""

import json
import re
import shlex
import subprocess
import sys
import tarfile
import tomllib
from datetime import timedelta
from pathlib import Path
from typing import Any

import psycopg
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import catalog
from machincast.interface import version
from tests.markdown import broken_anchors, broken_links, prose_lines, sentence_ends

scenarios("documentation.feature")

ROOT = Path(__file__).resolve().parents[2]
INSTALLS = {"INSTALL.md": ROOT / "INSTALL.md", "INSTALL.fr.md": ROOT / "INSTALL.fr.md"}
"""INSTALL.md, en anglais, et sa source française (https://github.com/dascritch/machincast/issues/355)."""
SCRIPT = ROOT / "install.sh"
AGENTS = ROOT / "AGENTS.md"
"""Les consignes des agents de code, que CLAUDE.md importe."""

GRANT = re.compile(
	r"GRANT machincast_player, machincast_cast, machincast_indexer, machincast_interface, machincast_webserver TO .+? WITH INHERIT FALSE, SET TRUE"
)
# Options de createuser qui donneraient au compte des droits sur le serveur.
PARTICULAR_RIGHTS = {"-d", "--createdb", "-r", "--createrole", "-s", "--superuser"}
WRAPPERS = {"Machin", "bin/Machin", "/usr/local/bin/Machin", "/opt/machincast/bin/Machin"}


def text(path: Path) -> str:
	return path.read_text(encoding="utf-8")


def commands(path: Path) -> list[list[str]]:
	"""Commandes des blocs de code bash d'un fichier Markdown, lignes de continuation jointes, découpées en mots."""
	blocks = re.findall(r"^```(?:bash|sh)\n(.*?)^```", text(path), flags=re.MULTILINE | re.DOTALL)
	result = []
	for block in blocks:

		def add_commands(line) -> None:
			line = line.split(" #", 1)[0].strip()
			if (not line) or (line.startswith("#")):
				return
			for command in re.split(r"\s*(?:&&|\|\||;|\|)\s*", line):
				if command:
					result.append(shlex.split(command))

		for line in block.replace("\\\n", " ").splitlines():
			add_commands(line)
	return result


def apt_packages(path: Path) -> set[str]:
	"""Paquets de la première commande apt install d'un fichier Markdown."""
	for words in commands(path):
		without_sudo = words
		if words[:1] == ["sudo"]:
			without_sudo = words[1:]
		if without_sudo[:2] in (["apt", "install"], ["apt-get", "install"]):
			apt_packages = set()
			for word in without_sudo[2:]:
				if not word.startswith("-"):
					apt_packages.add(word)
			return apt_packages
	raise AssertionError(f"aucune commande apt install dans {path.name}")


def script_packages() -> set[str]:
	table = re.search(r"^PAQUETS=\((.*?)^\)", text(SCRIPT), flags=re.MULTILINE | re.DOTALL)
	assert table, "tableau PAQUETS introuvable dans install.sh"
	return set(table.group(1).split())


@then(parsers.parse("{readme} contient un lien vers {install}"))
def readme_link(readme: str, install: str) -> None:
	assert f"]({install})" in text(ROOT / readme)


@then(parsers.parse("la première commande apt de {document} installe les paquets d'install.sh"))
def apt_install(document: str) -> None:
	assert apt_packages(ROOT / document) == script_packages()


@then(parsers.parse("chaque paquet apt d'install.sh figure dans un tableau de {document}"))
def explained_packages(document: str) -> None:
	line_list = []
	for line in text(INSTALLS[document]).splitlines():
		if line.startswith("|"):
			line_list.append(line)
	tables = "\n".join(line_list)
	package_list = []
	for package in script_packages():
		if f"`{package}`" not in tables:
			package_list.append(package)
	absent_list = sorted(package_list)
	assert not absent_list, absent_list


@then(parsers.parse("{document} et install.sh accordent les quatre rôles par le même GRANT"))
def same_grant(document: str) -> None:
	absent_list = []
	for path in (ROOT / document, SCRIPT):
		if not GRANT.search(text(path)):
			absent_list.append(path.name)
	assert not absent_list, absent_list


@then(parsers.parse("aucune commande createuser de {document} ne donne de droit particulier"))
def createuser_without_right(document: str) -> None:
	createuser = []
	for words in commands(ROOT / document):
		if "createuser" in words:
			createuser.append(words)
	assert createuser, f"{document} ne cite pas createuser"
	for words in createuser:
		assert not PARTICULAR_RIGHTS & set(words), words


@then(parsers.parse("chaque option d'install.sh citée dans {document} figure dans son aide"))
def options_install(document: str) -> None:
	help_ = subprocess.run([str(SCRIPT), "--help"], capture_output=True, text=True, check=True).stdout
	cited_list = set()
	for words in commands(INSTALLS[document]):
		if words[:1] == ["./install.sh"]:
			for word in words[1:]:
				cited_list.add(word)
	assert cited_list, f"{document} ne cite pas ./install.sh avec ses options"
	option_list = []
	for option in cited_list:
		if option not in help_:
			option_list.append(option)
	unknown_list = sorted(option_list)
	assert not unknown_list, unknown_list


@then(parsers.parse("chaque commande Machin citée dans {document} appelle un binaire et des options qui existent"))
def machin_commands(document: str) -> None:
	pyproject = tomllib.loads(text(ROOT / "pyproject.toml"))
	# Le module de chaque binaire, d'après son point d'entrée : Machin_player lance machincast.player
	# (https://github.com/dascritch/machincast/issues/356).
	modules = {}
	for name, target in pyproject["project"]["scripts"].items():
		modules[name.removeprefix("Machin_")] = target.split(":")[0].removesuffix(".__main__")
	binaries = set(modules)
	options_wrapper = {"--config", "-h", "--help", "--binaries"}
	cited_list = []
	for words in commands(INSTALLS[document]):
		if (words[:1]) and (words[0] in WRAPPERS):
			cited_list.append(words[1:])
	assert cited_list, f"{document} ne cite aucune commande Machin"

	def machin_arguments(arguments) -> None:
		# Options du wrapper avant le binaire : --config FICHIER ou --config=FICHIER.
		while (arguments) and (arguments[0].startswith("-")):
			assert arguments[0].split("=")[0] in options_wrapper, arguments
			if arguments[0] == "--config":
				arguments = arguments[2:]
			else:
				arguments = arguments[1:]
		if (not arguments) or (arguments[0] == "logs"):
			return
		binary, *options = arguments
		assert binary in binaries, f"binaire inconnu : {binary}"
		help_ = subprocess.run(
			[sys.executable, "-m", modules[binary], "--help"], capture_output=True, text=True, check=True
		).stdout
		unknown_list = []
		for option in options:
			if (option.startswith("-")) and (option.split("=")[0] not in help_):
				unknown_list.append(option)
		assert not unknown_list, f"Machin {binary} : {unknown_list}"

	for arguments in cited_list:
		machin_arguments(arguments)


@then(parsers.parse("chaque étape de machincast.installation citée dans {document} existe"))
def installation_steps(document: str) -> None:
	# Importé ici : le module demande Qt et GStreamer, que le job de la documentation n'installe pas
	# (https://github.com/dascritch/machincast/issues/1078).
	from machincast.installation import ACTIONS

	cited_list = []
	for words in commands(INSTALLS[document]):
		if "machincast.installation" in words[:-1]:
			cited_list.append(words[words.index("machincast.installation") + 1])
	assert cited_list, f"{document} ne cite aucune étape de machincast.installation"
	unknown_list = sorted(set(cited_list) - set(ACTIONS))
	assert not unknown_list, unknown_list


@then(parsers.parse("chaque lien relatif de {document} mène à un fichier du dépôt"))
def relative_links(document: str) -> None:
	broken_list = broken_links(ROOT / document)
	assert not broken_list, broken_list


@then(parsers.parse("chaque ancre citée par {document} mène à un titre du fichier visé"))
def valid_anchors(document: str) -> None:
	broken_list = broken_anchors(ROOT / document)
	assert not broken_list, broken_list


@then("les règles de développement ont une section « Definition of done » qui exige la documentation humaine")
def section_definition_of_done() -> None:
	rules = text(ROOT / "doc" / "fr" / "regles" / "developpement.md")
	section = re.search(r"^## Definition of done\n(.*?)(?=^## |\Z)", rules, flags=re.MULTILINE | re.DOTALL)
	assert section, "section « Definition of done » absente"
	assert "documentées pour les humains" in section.group(1)


def _imperatives() -> str:
	return text(AGENTS).split("## Impératifs", 1)[1]


@then("les impératifs de AGENTS.md renvoient à la definition of done")
def imperatives() -> None:
	assert "doc/fr/regles/developpement.md#definition-of-done" in _imperatives()


@then("le modèle de description de PR comporte la case « documentation humaine à jour »")
def pr_model() -> None:
	model = ROOT / ".github" / "pull_request_template.md"
	assert model.exists(), "modèle de PR absent"
	assert "- [ ] documentation humaine à jour" in text(model)


# ─── Agents de code (https://github.com/dascritch/machincast/issues/988) ───

AGENT_PAGE = ROOT / "doc" / "fr" / "developpement" / "agent.md"


@then(parsers.parse("{document} ne dépasse pas {limit:d} Ko"))
def instructions_size(document: str, limit: int) -> None:
	"""Le texte d'une règle va dans la page de son sujet, qu'un agent n'ouvre que pour le code concerné."""
	size = (ROOT / document).stat().st_size / 1024
	assert size <= limit, (
		f"{document} : {size:.1f} Ko, le texte d'une règle va dans la page de son sujet, doc/fr/regles"
	)


@then("AGENTS.md mène à chaque page de doc/fr/regles")
def agents_rules() -> None:
	missing = []
	for page in sorted((ROOT / "doc" / "fr" / "regles").glob("*.md")):
		if f"]({page.relative_to(ROOT).as_posix()}" not in text(AGENTS):
			missing.append(page.name)
	assert not missing, missing


@then("un impératif de AGENTS.md, avec un lien vers sa règle, dit ce qui ne se touche pas :")
def agents_protections(datatable: list[list[str]]) -> None:
	missing = []
	for (protected,) in datatable:
		if re.search(rf"^- .*{re.escape(protected)}.*\]\(doc/fr/regles/", _imperatives(), re.MULTILINE) is None:
			missing.append(protected)
	assert not missing, missing


def _found(pattern: str) -> bool:
	"""Vrai si un fichier du dépôt répond au motif, cherché partout quand il ne donne pas de répertoire."""
	if "/" not in pattern:
		pattern = f"**/{pattern}"
	return next(ROOT.glob(pattern), None) is not None


@then("AGENTS.md écarte de la lecture, par des noms qui existent dans le dépôt :")
def agents_not_read(datatable: list[list[str]]) -> None:
	avoided = re.findall(r"`([^`]+)`", text(AGENTS).split("**À ne pas ouvrir", 1)[1].split("\n## ", 1)[0])
	assert [name for (name,) in datatable if name not in avoided] == []
	assert [name for name in avoided if not _found(name)] == []


@then("git ignore chaque fichier du dépôt que doc/fr/developpement/agent.md dit propre au poste")
def agent_files_ignored() -> None:
	section = text(AGENT_PAGE).split("## Ce qui reste sur chaque poste", 1)[1].split("\n## ", 1)[0]
	local = re.findall(r"^\| `([^~`][^`]*)` \|", section, re.MULTILINE)
	assert local, "aucun fichier propre au poste"
	for name in local:
		path = name
		if name.endswith("/"):
			# Un répertoire s'ignore avec ce qu'il contient.
			path = f"{name}essai"
		ignored = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "--quiet", "--no-index", path], check=False)
		assert ignored.returncode == 0, f"{name} : à ajouter à .gitignore"


# ─── Guide de l'antenne (https://github.com/dascritch/machincast/issues/975) ───

TICKET = re.compile(r"dascritch/machincast/(?:issues|pull)/\d+|#\d+\b(?!;)")
"""Un ticket ou une PR, en lien ou nu ; « &#8211; », une entité HTML, n'en est pas un."""


def _on_air_pages() -> list[Path]:
	"""Les pages de l'équipe de l'antenne, dans chaque langue : son guide, et les guides des plugins."""
	return sorted(ROOT.glob("doc/*/utilisateur/**/*.md")) + sorted(ROOT.glob("plugins/*/doc/*.md"))


def _citations(pattern: re.Pattern[str]) -> list[str]:
	"""Les lignes des pages de l'équipe de l'antenne où se trouve le motif."""
	found = []
	for page in _on_air_pages():
		for number, line in enumerate(text(page).splitlines(), start=1):
			if pattern.search(line):
				found.append(f"{page.relative_to(ROOT)}:{number}")
	return found


@then("aucune page du guide de l'antenne ni aucun guide de plugin ne cite un ticket ou une PR")
def without_ticket() -> None:
	assert _on_air_pages()
	cited = _citations(TICKET)
	assert not cited, cited


@then("aucune page du guide de l'antenne ni aucun guide de plugin ne cite une clé de configuration")
def without_configuration_key() -> None:
	sections = tomllib.loads(text(ROOT / "machincast.exemple.toml"))
	cited = _citations(re.compile(rf"`\[?(?:{'|'.join(sections)})\.\w+"))
	assert not cited, cited


# ─── Releases (https://github.com/dascritch/machincast/issues/208) ───

PLUGIN_NAMES = ("fr", "en")
"""Les langues où un plugin a un nom : celles de la documentation."""


def _plugin_names() -> list[tuple[Path, str, str]]:
	"""Chaque plugin, chaque langue de la documentation, et le nom qu'y donne son manifest."""
	names = []
	for path in sorted((ROOT / "plugins").glob("*/manifest.json")):
		l10n = json.loads(path.read_text(encoding="utf-8")).get("l10n", {})
		for language in PLUGIN_NAMES:
			names.append((path.parent, language, l10n.get(language, {}).get("name", "")))
	return names


def _plugin_guide(plugin: Path, language: str) -> Path:
	"""Le guide du plugin dans cette langue."""
	guides = []
	for guide in sorted((plugin / "doc").glob("*.md")):
		if guide.name.endswith(".en.md") == (language == "en"):
			guides.append(guide)
	assert len(guides) == 1, guides
	return guides[0]


@then("le manifest de chaque plugin lui donne un nom en français et en anglais")
def plugins_named() -> None:
	names = _plugin_names()
	assert names != []
	assert [(plugin.name, language) for plugin, language, name in names if name == ""] == []


@then("le guide de l'antenne présente chaque plugin sous ce nom")
def plugins_presented() -> None:
	missing = []
	for plugin, language, name in _plugin_names():
		guide = _plugin_guide(plugin, language).relative_to(ROOT).as_posix()
		if f"[{name}](../../../{guide})" not in (ROOT / "doc" / language / "utilisateur" / "README.md").read_text(
			encoding="utf-8"
		):
			missing.append((guide, name))
	assert missing == []


@then("le guide de chaque plugin le cite sous ce nom")
def plugins_quoted() -> None:
	missing = []
	for plugin, language, name in _plugin_names():
		guide = _plugin_guide(plugin, language)
		if f"« {name} »" not in guide.read_text(encoding="utf-8"):
			missing.append((guide.relative_to(ROOT).as_posix(), name))
	assert missing == []


CODE = re.compile(r"`[^`]*`|\]\([^)]*\)")
"""Ce qui n'est pas de la prose dans une ligne : le code et la cible d'un lien."""


def _says(text: str, word: str) -> bool:
	return re.search(rf"\b{re.escape(word)}s?\b", text, re.IGNORECASE) is not None


@then(parsers.parse("l'interface en anglais dit « {word} », jamais « {other} »"))
def interface_word(word: str, other: str) -> None:
	messages = [m.msgid.replace("&", "") for m in catalog.extract().values()]
	assert [message for message in messages if _says(message, word)] != []
	assert [message for message in messages if _says(message, other)] == []


@then(parsers.parse("aucun guide en anglais, de l'antenne, d'administration ni d'un plugin, ne dit « {other} »"))
def guide_word(other: str) -> None:
	pages = sorted((ROOT / "plugins").glob("*/doc/*.en.md"))
	for guide in ("utilisateur", "administration"):
		pages.extend(sorted((ROOT / "doc" / "en" / guide).rglob("*.md")))
	assert len(pages) > len(PLUGIN_NAMES)
	found = []
	for page in pages:
		for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
			if _says(CODE.sub("", line), other):
				found.append(f"{page.relative_to(ROOT)}:{number}")
	assert found == []


README_VERSION = {
	"README.md": "**Version {version}**, released on {date}",
	"README.fr.md": "**Version {version}**, publiée le {date}",
}
"""La phrase qui donne la dernière version publiée, dans chaque langue (https://github.com/dascritch/machincast/issues/355)."""


def published_list() -> list[version.News]:
	return version.news(ROOT / "src" / "machincast" / "interface" / "news.md")


def number(text: str) -> tuple[int, ...]:
	"""« 0.9.0 » → (0, 9, 0) ; les suffixes (« 1.0.0rc1 ») ne comptent pas."""
	count_list = []
	for count in re.findall(r"\d+", text)[:3]:
		count_list.append(int(count))
	return tuple(count_list)


@then("les nouveautés de l'interface ont une section par version, de la plus récente à la plus ancienne")
def ordinates_sections() -> None:
	sections = published_list()
	versions = []
	for section in sections:
		versions.append(number(section.version))
	assert versions == sorted(set(versions), reverse=True), versions
	days = []
	for section in sections:
		days.append(section.published_at)
	assert days == sorted(days, reverse=True), days
	every_one = True
	for section in sections:
		if section.text == "":
			every_one = False
			break
	assert every_one


@then(parsers.parse("{release} a les mêmes versions, aux mêmes dates, dans le même ordre"))
def release_md(release: str) -> None:
	expected_list = []
	for section in published_list():
		expected_list.append((section.version, section.published_at))
	if expected_list == []:
		return
	fetched_list = []
	for section in version.news(ROOT / release):
		fetched_list.append((section.version, section.published_at))
	assert fetched_list == expected_list, fetched_list


@then(parsers.parse("{readme} donne la dernière version publiée et sa date"))
def readme_version(readme: str) -> None:
	sections = published_list()
	if sections == []:
		return
	last = sections[0]
	sentence = README_VERSION[readme].format(version=last.version, date=f"{last.published_at:%Y-%m-%d}")
	assert sentence in text(ROOT / readme)


@then("la version de pyproject.toml n'est pas plus ancienne que la dernière publiée")
def project_version() -> None:
	sections = published_list()
	if sections == []:
		return
	project = tomllib.loads(text(ROOT / "pyproject.toml"))["project"]["version"]
	assert number(project) >= number(sections[0].version), project


# ─── Archive d'une release (https://github.com/dascritch/machincast/issues/41) ───


@when("je fais l'archive de la version de pyproject.toml", target_fixture="archive")
def make_archive(tmp_path: Path) -> dict[str, tarfile.TarInfo]:
	project_number = tomllib.loads(text(ROOT / "pyproject.toml"))["project"]["version"]
	path = tmp_path / f"machincast-{project_number}.tar.gz"
	subprocess.run(
		[
			"git",
			"-C",
			str(ROOT),
			"archive",
			"--format=tar.gz",
			f"--prefix=machincast-{project_number}/",
			f"--output={path}",
			"HEAD",
		],
		check=True,
	)
	with tarfile.open(path) as archive:
		member_dict = {}
		for member in archive.getmembers():
			member_dict[member.name] = member
		return member_dict


def project() -> str:
	return str(tomllib.loads(text(ROOT / "pyproject.toml"))["project"]["version"])


@then(parsers.parse("l'archive a pour répertoire « {directory} »"))
def archive_directory(archive: dict[str, tarfile.TarInfo], directory: str) -> None:
	expected = directory.replace("<version>", project())
	every_one = True
	for name in archive:
		if not ((name == expected) or (name.startswith(f"{expected}/"))):
			every_one = False
			break
	assert every_one, sorted(archive)[:5]


@then(parsers.parse("l'archive contient « {name} », exécutable"))
def executable(archive: dict[str, tarfile.TarInfo], name: str) -> None:
	member = archive[f"machincast-{project()}/{name}"]
	assert member.mode & 0o111, oct(member.mode)


@then(parsers.re(r"l'archive contient (?P<names>«.+»)$"))
def contains(archive: dict[str, tarfile.TarInfo], names: str) -> None:
	missing_list = []
	for name in re.findall(r"« ([^»]+) »", names):
		if f"machincast-{project()}/{name}" not in archive:
			missing_list.append(name)
	assert missing_list == [], missing_list


# ─── Documentation par langue (https://github.com/dascritch/machincast/issues/355) ───

FIRST_LEVEL = ("README", "INSTALL", "TROUBLESHOOTING", "CONTRIBUTING", "RELEASE")


@then("chaque document de premier niveau est en anglais, avec sa source française, et chacun mène à l'autre")
def first_level() -> None:
	for name in FIRST_LEVEL:
		english, french = text(ROOT / f"{name}.md"), text(ROOT / f"{name}.fr.md")
		assert f"*[Version française]({name}.fr.md)*" in english, name
		assert f"*[English version]({name}.md)*" in french, name


@then("doc ne contient que des répertoires de langue, dont la source française doc/fr")
def doc_by_language() -> None:
	# Un fichier commun à toutes les langues, comme la bannière du README, a sa place à la racine de doc
	# (https://github.com/dascritch/machincast/issues/461) : seuls les répertoires y sont des langues.
	path_list = []
	for path in (ROOT / "doc").iterdir():
		if path.is_dir():
			path_list.append(path.name)
	content = sorted(path_list)
	assert "fr" in content, content
	assert set(content) <= {"fr", "en"}, content


def _documents(language: str) -> list[Path]:
	"""AGENTS.md, les documents de premier niveau dans les deux langues, et les pages de doc/ dans la langue donnée."""
	documents = [AGENTS]
	for name in FIRST_LEVEL:
		for suffix in ("", ".fr"):
			documents.append(ROOT / f"{name}{suffix}.md")
	return documents + sorted((ROOT / "doc" / language).rglob("*.md"))


@then(
	parsers.parse("chaque lien relatif des documents de premier niveau et de doc/{language} mène à un fichier du dépôt")
)
def documentation_links(language: str) -> None:
	broken_list = []
	for document in _documents(language):
		for link in broken_links(document):
			broken_list.append(f"{document.relative_to(ROOT)}: {link}")
	assert not broken_list, broken_list


def _guide_files(language: str) -> list[str]:
	files = []
	for path in sorted((ROOT / "doc" / language).rglob("*.md")):
		if path.is_file():
			files.append(str(path.relative_to(ROOT / "doc" / language)))
	return files


@then("doc/en a les mêmes pages que doc/fr, et rien d'autre")
def english_pages() -> None:
	"""https://github.com/dascritch/machincast/issues/764 : toutes les pages, sous les mêmes noms ; leurs captures et
	leurs images restent celles de doc/fr."""
	assert _guide_files("fr")
	assert _guide_files("en") == _guide_files("fr")


def _plugin_french_pages() -> list[Path]:
	"""Les pages françaises des plugins : leur README.md, et les guides de leur répertoire doc/."""
	found = []
	for readme in sorted((ROOT / "plugins").glob("*/README.md")):
		found.append(readme)
	for guide in sorted((ROOT / "plugins").glob("*/doc/*.md")):
		if not guide.name.endswith(".en.md"):
			found.append(guide)
	return found


def _english(page: Path) -> Path:
	return page.with_name(page.name.removesuffix(".md") + ".en.md")


@then("chaque guide et chaque README d'un plugin a sa version anglaise, « .en.md », à côté de lui")
def english_plugin_pages() -> None:
	missing = []
	for page in _plugin_french_pages():
		if not _english(page).is_file():
			missing.append(str(_english(page).relative_to(ROOT)))
	assert not missing, missing


@then(
	parsers.parse(
		"les ancres citées par les documents de premier niveau et de doc/{language} mènent toutes à un titre du fichier visé"
	)
)
def documentation_anchors(language: str) -> None:
	broken_list = []
	for document in _documents(language):
		for anchor in broken_anchors(document):
			broken_list.append(f"{document.relative_to(ROOT)}: {anchor}")
	assert not broken_list, broken_list


def _english_documents() -> list[Path]:
	"""Les documents en anglais : ceux de premier niveau, les pages de doc/en, les pages anglaises des plugins."""
	found = []
	for name in FIRST_LEVEL:
		found.append(ROOT / f"{name}.md")
	found += sorted((ROOT / "doc" / "en").rglob("*.md"))
	for page in _plugin_french_pages():
		found.append(_english(page))
	return found


PAGE_LINK = re.compile(r"\]\(([^)#\s]+\.md)[)#]")
"""La cible d'un lien Markdown vers une page."""


def _french(target: str) -> bool:
	"""Une page française : de doc/fr, ou d'un plugin sans « .en.md » ; plugins/README.md, comme un document de premier
	niveau, est en anglais."""
	if "doc/fr/" in target:
		return True
	if target.endswith("plugins/README.md"):
		return False
	return ("/plugins/" in f"/{target}") and (not target.endswith(".en.md"))


@then("chaque document en anglais mène aux pages anglaises, jamais aux pages françaises de doc/fr ni des plugins")
def english_links() -> None:
	"""Les images des guides, comme les captures, restent dans doc/fr : seules leurs pages sont traduites."""
	misdirected = []
	for document in _english_documents():
		for target in PAGE_LINK.findall(text(document)):
			if _french(target):
				misdirected.append(f"{document.relative_to(ROOT)} → {target}")
	assert not misdirected, misdirected
	assert "doc/en/utilisateur/README.md" in text(ROOT / "README.md")
	assert "doc/en/administration/README.md" in text(ROOT / "README.md")


def _lines_of_two_sentences(document: Path) -> list[str]:
	"""https://github.com/dascritch/machincast/issues/445 : tests.markdown.sentence_ends dit où une ligne en porte
	deux ; la coupure se fait là, la suite indentée sous son élément de liste."""
	faults = []
	for number, line in prose_lines(document):
		if sentence_ends(line):
			faults.append(f"{document.relative_to(ROOT)}:{number} : {line[:80]}…")
	return faults


def _long_lines(document: Path, limit: int) -> list[str]:
	faults = []
	for number, line in enumerate(text(document).split("\n"), start=1):
		if len(line) > limit:
			faults.append(f"{document.relative_to(ROOT)}:{number} : {len(line)} caractères")
	return faults


@then(parsers.parse("chaque ligne de prose de « {document} » ne porte qu'une phrase"))
def one_sentence_per_line(document: str) -> None:
	faults = _lines_of_two_sentences(ROOT / document)
	assert not faults, faults


@then(parsers.parse("aucune ligne de « {document} » ne dépasse {limit:d} caractères"))
def short_lines(document: str, limit: int) -> None:
	faults = _long_lines(ROOT / document, limit)
	assert not faults, faults


# ─── Spécification, page par page (https://github.com/dascritch/machincast/issues/987) ───


def _specification_number(page: Path) -> tuple[int, ...]:
	"""Le numéro en tête du nom de la page, 8.3 → (8, 3) ; un README.md, l'introduction d'un chapitre, a celui de son
	répertoire."""
	name = page.name
	if name == "README.md":
		name = page.parent.name
	return number(name.split("-", 1)[0])


def _specification_pages(language: str) -> list[Path]:
	"""Les pages de la spécification, dans l'ordre de leurs numéros, sans son sommaire, spec.md."""
	pages = sorted((ROOT / "doc" / language / "spec").rglob("*.md"), key=_specification_number)
	assert pages, f"doc/{language}/spec n'a aucune page"
	return pages


def _specification() -> list[Path]:
	"""Toutes les pages de la spécification, dans les deux langues."""
	return _specification_pages("fr") + _specification_pages("en")


def _title(page: Path) -> str:
	return text(page).split("\n", 1)[0].removeprefix("# ")


def _contents(page: Path) -> Path:
	"""Le sommaire où figure une page : spec.md pour un chapitre, le README.md de son chapitre pour une sous-section."""
	if len(_specification_number(page)) > 1:
		return page.parent / "README.md"
	return ROOT / "doc" / page.relative_to(ROOT / "doc").parts[0] / "spec.md"


@then("le sommaire de la spécification mène à chaque chapitre, et celui d'un chapitre divisé à chacune de ses pages")
def specification_contents() -> None:
	expected: dict[Path, list[Path]] = {}
	for page in _specification():
		expected.setdefault(_contents(page), []).append(page)
	for contents, pages in expected.items():
		linked = [(contents.parent / target).resolve() for target in PAGE_LINK.findall(text(contents))]
		assert [page for page in linked if page in pages] == pages, contents


@then("le titre de chaque page de la spécification porte le numéro de son nom")
def specification_titles() -> None:
	faults = []
	for page in _specification():
		if number(_title(page).split(" ", 1)[0]) != _specification_number(page):
			faults.append(f"{page.relative_to(ROOT)} : {_title(page)}")
	assert not faults, faults


@then("le sommaire de la spécification a le titre de chaque chapitre")
def specification_chapters() -> None:
	missing = []
	for page in _specification():
		contents = _contents(page)
		if (contents.name == "spec.md") and (f"\n## {_title(page)}\n" not in text(contents)):
			missing.append(f"{page.relative_to(ROOT)} : {_title(page)}")
	assert not missing, missing


@then(parsers.parse("aucune page de la spécification ne dépasse {limit:d} Ko"))
def specification_sizes(limit: int) -> None:
	faults = []
	for page in _specification():
		size = page.stat().st_size / 1024
		if size > limit:
			faults.append(f"{page.relative_to(ROOT)} : {size:.0f} Ko, à découper")
	assert not faults, faults


@then("chaque ligne de prose des pages de la spécification ne porte qu'une phrase")
def specification_sentences() -> None:
	faults = []
	for page in _specification():
		faults.extend(_lines_of_two_sentences(page))
	assert not faults, faults


@then(parsers.parse("aucune ligne des pages de la spécification ne dépasse {limit:d} caractères"))
def specification_lines(limit: int) -> None:
	faults = []
	for page in _specification():
		faults.extend(_long_lines(page, limit))
	assert not faults, faults


# ─── Dépannage (https://github.com/dascritch/machincast/issues/1222) ───

TROUBLESHOOTING = ROOT / "TROUBLESHOOTING.fr.md"
SOUND = "SELECT crossfade_start, crossfade_end, detected_start, edited_fields, properties, modified_at FROM sounds WHERE title = %s"


@given("un sonore aux fondus, aux points et aux positions réglés à la main, et un autre sans fondu réglé")
def faded_sounds(empty_database: psycopg.Connection[Any]) -> None:
	empty_database.execute(
		"INSERT INTO sounds (type, location, title, crossfade_start, crossfade_end, detected_start, edited_fields, properties)"
		" VALUES ('file', '/srv/regle.flac', 'Réglé', '0 s', '3 s', '1 s',"
		' \'{title,crossfade_start,crossfade_end,detected_start}\', \'{"fade_in_point": 1.5, "fade_out_point": 2,'
		' "fade_in_position": "before", "fade_out_position": "after", "fade_in_rule": "force"}\'),'
		" ('file', '/srv/libre.flac', 'Libre', NULL, NULL, NULL, '{title}', '{}')"
	)


@when("je joue la commande du dépannage qui efface les fondus", target_fixture="before")
def clear_fades(empty_database: psycopg.Connection[Any]) -> object:
	before = empty_database.execute(SOUND, ("Libre",)).fetchone()
	(script,) = re.findall(
		r"psql machincast <<'SQL'\n(.+?)\nSQL\n", TROUBLESHOOTING.read_text(encoding="utf-8"), re.DOTALL
	)
	empty_database.execute(script)
	empty_database.execute("RESET ROLE")
	return before


@then("le premier sonore n'a plus aucun fondu réglé, et garde ses silences, son titre et sa règle de crête")
def cleared(empty_database: psycopg.Connection[Any]) -> None:
	found = empty_database.execute(SOUND, ("Réglé",)).fetchone()
	assert found is not None
	assert found[:-1] == (None, None, timedelta(seconds=1), ["title", "detected_start"], {"fade_in_rule": "force"})


@then("le second sonore n'a pas été modifié")
def left_alone(empty_database: psycopg.Connection[Any], before: object) -> None:
	assert empty_database.execute(SOUND, ("Libre",)).fetchone() == before

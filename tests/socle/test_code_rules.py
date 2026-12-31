"""Étapes des règles d'écriture du code, vérifiées en le lisant (https://github.com/dascritch/machincast/issues/1017).

La CI les joue à chaque PR, avec pytest et pytest-bdd pour seules dépendances, et sans tests/conftest.py : rien ici
n'importe MachinCast, Qt, GStreamer ni PostgreSQL.
"""

import ast
import json
import re
import tomllib
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from pytest_bdd import parsers, scenarios, then, when

from tests.joins import implicit_joins, joins_of
from tests.projections import projections_of, star_projections
from tests.style import faults as style_faults

ROOT = Path(__file__).resolve().parents[2]

scenarios("code_rules.feature")


# ─── Garde-fous ────────────────────────────────────────────

SOURCES = ROOT / "src" / "machincast"
DEDICATED_MODULES = {"clock.py", "randomness.py"}
# Appels qui lisent l'heure réelle ou un hasard non injecté.
FORBIDDEN_LIST = re.compile(
	r"\b(datetime\.now|datetime\.today|datetime\.utcnow|date\.today|time\.time|time\.monotonic|random\.(?!Random\b)\w+)\s*\("
	r"|^\s*(from random import|import random)\b",
	re.MULTILINE,
)


@then("aucun fichier de src/ ne lit l'heure ni le hasard en dehors de machincast.clock et machincast.randomness")
def keeps_crazy() -> None:
	faults = []
	for path in sorted(SOURCES.rglob("*.py")):
		if path.name not in DEDICATED_MODULES:
			for m in FORBIDDEN_LIST.finditer(path.read_text(encoding="utf-8")):
				faults.append(f"{path.relative_to(SOURCES)} : {m.group(0).strip()}")
	assert not faults, "utiliser machincast.clock ou machincast.randomness :\n" + "\n".join(faults)


# Un QPainter s'ouvre par with : il se ferme même quand le dessin lève une exception
# (https://github.com/dascritch/machincast/issues/413).
PAINTER = re.compile(r"QPainter\(")
PAINTER_IN_WITH = re.compile(r"^\s*with QPainter\(.*\) as \w+:")


@then("aucun fichier de src/ ne crée de QPainter hors d'un bloc with")
def painter_in_with() -> None:
	faults = []
	for path in sorted(SOURCES.rglob("*.py")):
		if path.parent.name != "ui":
			for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
				if (PAINTER.search(line.split("#", 1)[0])) and (not PAINTER_IN_WITH.match(line)):
					faults.append(f"{path.relative_to(SOURCES)}:{number}")
	assert not faults, "ouvrir le QPainter par « with QPainter(…) as painter: » :\n" + "\n".join(faults)


# Les messages des exécutables passent par logging et machincast.log, jamais par print
# (revue de https://github.com/dascritch/machincast/pull/65).
PRINT = re.compile(r"(?<![\w.])print\s*\(")


# Un bouton d'abandon nomme ce qu'il annule (https://github.com/dascritch/machincast/issues/983). Les saisies toutes
# faites de Qt (QInputDialog.getText…) ont un « Annuler » seul.
BARE_CANCEL = re.compile(r"""\(\s*["']Cancel["']\s*\)|\bQInputDialog\.get\w+""")


@then("aucun fichier de src/ ni des plugins n'a de bouton « Annuler » seul")
def named_cancel() -> None:
	faults = []
	for path in sorted(SOURCES.rglob("*.py")) + sorted((ROOT / "plugins").glob("*/src/**/*.py")):
		for m in BARE_CANCEL.finditer(path.read_text(encoding="utf-8")):
			faults.append(f"{path.relative_to(ROOT)} : {m.group(0)}")
	assert not faults, "dire ce que le bouton annule, dialogs.ask_text pour une saisie :\n" + "\n".join(faults)


@then("aucun fichier de src/ n'appelle print")
def without_print() -> None:
	faults = []
	for path in sorted(SOURCES.rglob("*.py")):
		for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
			if PRINT.search(line.split("#", 1)[0]):
				faults.append(f"{path.relative_to(SOURCES)}:{number}")
	assert not faults, "utiliser logging (machincast.log) au lieu de print :\n" + "\n".join(faults)


# Notation des chaînes (https://github.com/dascritch/machincast/issues/73). Les %s des requêtes SQL sont des
# valeurs liées par psycopg, pas du formatage de chaîne : ils ne sont pas visés.
FORMATTING_PERCENT = re.compile(
	# Message de journal composé par logging à partir d'arguments : log.info("… %s", valeur).
	r"""\b(?:log|logging|logger)\.(?:debug|info|warning|error|critical|exception)\(\s*f?["'][^"']*%[-\d.]*[sdrif(]"""
	# Format %(message)s de logging.Formatter ou de logging.basicConfig.
	r"|%\(\w+\)[sd]"
	# Opérateur % appliqué à une chaîne : "…" % valeur.
	r"""|["']\s*%\s*[\w(]"""
)
SCRIPTS_BASH = [
	ROOT / "install.sh",
	ROOT / "bin" / "Machin",
	ROOT / "bash-completion" / "Machin",
	*sorted((ROOT / "tests" / "wrapper").glob("*.bash")),
	*sorted((ROOT / "tests" / "wrapper").glob("*.bats")),
]
# $NOM sans accolades ; $1, $@, $#, $? et les substitutions $( … ) ne sont pas des noms de variables.
VARIABLE_WITHOUT_BRACES = re.compile(r"(?<!\\)\$[A-Za-z_]")


@then("aucun fichier Python du dépôt ne compose une chaîne ou un message de journal avec la notation %")
def without_percent() -> None:
	files = sorted(SOURCES.rglob("*.py")) + sorted((ROOT / "tests").rglob("*.py"))
	faults = []
	for path in files:
		if path.name != Path(__file__).name:
			for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
				if (FORMATTING_PERCENT.search(line)) and ("N_(" not in line):
					faults.append(f"{path.relative_to(ROOT)}:{number}")
	assert not faults, "utiliser une f-string, jamais la notation % :\n" + "\n".join(faults)


# Style des conditions (revue de https://github.com/dascritch/machincast/pull/100,
# https://github.com/dascritch/machincast/issues/103), vérifié par tests/style.py. Les écrans compilés par pyside6-uic
# n'y sont pas soumis : ils ne se modifient jamais à la main.


@when(parsers.parse("je vérifie le style de l'extrait « {code} »"), target_fixture="extract_faults")
def check_extract(code: str) -> set[str]:
	"""\\n dans l'extrait est une fin de ligne."""
	return {fault.kind for fault in style_faults(code.replace("\\n", "\n"))}


@then(parsers.re(r"l'extrait est (?P<verdict>accepté|refusé : .+)"))
def extract_verdict(extract_faults: set[str], verdict: str) -> None:
	expected_list = []
	if verdict != "accepté":
		expected_list = [verdict.removeprefix("refusé : ")]
	assert sorted(extract_faults) == expected_list


@then("aucun fichier Python de src/ ni de tests/ n'enfreint le style des conditions")
def condition_style() -> None:
	files = []
	for path in sorted(SOURCES.rglob("*.py")):
		if path.parent.name != "ui":
			files.append(path)
	files += sorted((ROOT / "tests").rglob("*.py"))
	faults = []
	for path in files:
		for fault in style_faults(path.read_text(encoding="utf-8")):
			faults.append(f"{path.relative_to(ROOT)}:{fault.line} : {fault.kind}")
	assert not faults, "doc/fr/regles/code.md, Style de code :\n" + "\n".join(faults[:40])


@then("aucun script bash du dépôt n'écrit une variable sans accolades")
def braces() -> None:
	faults = []
	for path in SCRIPTS_BASH:
		for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
			if VARIABLE_WITHOUT_BRACES.search(line):
				faults.append(f"{path.relative_to(ROOT)}:{number} : {line.strip()}")
	assert not faults, "écrire ${VARIABLE}, jamais $VARIABLE :\n" + "\n".join(faults[:20])


def _package(requirement: str) -> str:
	name = re.split(r"[\[<>=!~; ]", requirement, maxsplit=1)[0]
	return re.sub(r"[-_.]+", "-", name).lower()


def _pyproject() -> dict[str, Any]:
	return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))


@then("chaque dépendance de pyproject.toml, de développement comprise, a une version exacte dans constraints.txt")
def constraints_exact() -> None:
	project = _pyproject()["project"]
	declared = list(project["dependencies"]) + list(project["optional-dependencies"]["dev"])
	pinned = {}
	for line in (ROOT / "constraints.txt").read_text(encoding="utf-8").splitlines():
		found = re.fullmatch(r"([A-Za-z0-9_.-]+)==([0-9][^ ;]*)", line.strip())
		if found is not None:
			pinned[_package(found.group(1))] = found.group(2)
	missing = []
	for requirement in declared:
		if _package(requirement) not in pinned:
			missing.append(_package(requirement))
	assert missing == [], f"à ajouter à constraints.txt : {missing}"


@then("install.sh passe constraints.txt à pip")
def constraints_installed() -> None:
	lines = []
	for line in (ROOT / "install.sh").read_text(encoding="utf-8").splitlines():
		if ("pip" in line) and ("install" in line) and ("--editable" in line):
			lines.append(line)
	assert len(lines) == 2, lines
	for line in lines:
		assert "--constraint" in line, line
		assert "constraints.txt" in line, line


@then("la configuration de ruff active la règle RUF100")
def ruff_unused_noqa() -> None:
	assert "RUF100" in _pyproject()["tool"]["ruff"]["lint"]["select"]


@then("la configuration de coverage mesure les sous-processus")
def coverage_subprocess() -> None:
	run = _pyproject()["tool"]["coverage"]["run"]
	assert "subprocess" in run["patch"]
	assert run["parallel"] is True
	dev = _pyproject()["project"]["optional-dependencies"]["dev"]
	packages = []
	for requirement in dev:
		packages.append(_package(requirement))
	assert "coverage" in packages


@then("la configuration de ruff active la règle C901, avec une complexité d'au plus 15")
def ruff_complexity() -> None:
	ruff = _pyproject()["tool"]["ruff"]["lint"]
	assert "C901" in ruff["select"]
	assert ruff["mccabe"]["max-complexity"] <= 15


@then("la configuration de ruff active les règles FBT001 et FBT002 sur le code de src")
def ruff_keyword_booleans() -> None:
	"""Un booléen positionnel est refusé dans src (https://github.com/dascritch/machincast/issues/441) ; les tests,
	dont les étapes reçoivent leurs paramètres par leur nom, en sont dispensés."""
	ruff = _pyproject()["tool"]["ruff"]["lint"]
	assert {"FBT001", "FBT002"} <= set(ruff["select"])
	assert "tests/**" in ruff["per-file-ignores"]
	assert "src/**" not in ruff["per-file-ignores"]


def _imports(directory: Path) -> dict[str, set[str]]:
	"""Les modules de MachinCast que chaque fichier du répertoire importe, et ceux des autres bibliothèques."""
	found: dict[str, set[str]] = {}
	for path in sorted(directory.glob("*.py")):
		modules = set()
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			if (isinstance(node, ast.ImportFrom)) and (node.module is not None):
				modules.add(node.module)
			if isinstance(node, ast.Import):
				for name in node.names:
					modules.add(name.name)
		found[path.name] = modules
	return found


@then("l'interface n'importe ni la diffusion, ni son moteur, ni ses plans")
def interface_without_broadcast() -> None:
	"""https://github.com/dascritch/machincast/issues/442 : ce que l'interface partage avec la diffusion est dans
	machincast.shared."""
	forbidden = {
		"machincast.player.broadcast",
		"machincast.player.broadcast_types",
		"machincast.player.broadcast_plan",
		"machincast.player.broadcast_text",
		"machincast.player.engine",
		"machincast.player.interruptions",
		"machincast.player.rundown",
	}
	faults = []
	for name, modules in _imports(ROOT / "src" / "machincast" / "interface").items():
		for module in sorted(modules & forbidden):
			faults.append(f"{name} importe {module}")
	assert not faults, faults


@then("dans l'interface, seuls les adaptateurs du son importent GStreamer")
def interface_without_gstreamer() -> None:
	"""states est leur pilote, qui change l'état d'un pipeline hors du fil de l'interface."""
	faults = []
	for name, modules in _imports(ROOT / "src" / "machincast" / "interface").items():
		adapter = (name.endswith("_gstreamer.py")) or (name == "states.py")
		if (not adapter) and (modules & {"gi", "gi.repository"}):
			faults.append(name)
	assert not faults, faults


@then("le paquet partagé n'importe ni Qt, ni GStreamer, ni le player, ni l'interface")
def shared_without_dependencies() -> None:
	faults = []
	for name, modules in _imports(ROOT / "src" / "machincast" / "shared").items():
		for module in sorted(modules):
			library = module.split(".")[0] in ("PySide6", "gi")
			own = module.startswith(("machincast.player", "machincast.interface"))
			if (library) or (own):
				faults.append(f"{name} importe {module}")
	assert not faults, faults


PLUGINS = ROOT / "plugins"


def _plugin_imports() -> Iterator[tuple[str, str, str, str]]:
	"""Ce que le code de chaque plugin importe du paquet d'un autre : le plugin, l'autre, le module, et où."""
	packages = {}
	for package in PLUGINS.glob("*/src/machincast_*"):
		packages[package.name] = package.parents[1].name
	for path in sorted(PLUGINS.glob("*/src/**/*.py")):
		plugin = path.relative_to(PLUGINS).parts[0]
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			for module in _modules(node):
				package, _point, rest = module.partition(".")
				other = packages.get(package, plugin)
				if other != plugin:
					yield plugin, other, rest, f"{path.relative_to(PLUGINS)}:{node.lineno}"


def _modules(node: ast.AST) -> list[str]:
	if isinstance(node, ast.Import):
		return [alias.name for alias in node.names]
	if (isinstance(node, ast.ImportFrom)) and (node.module is not None):
		if "." in node.module:
			return [node.module]
		return [f"{node.module}.{alias.name}" for alias in node.names]
	return []


@then(parsers.parse("chaque plugin n'importe d'un autre que ses modules « {modules} »"))
def only_contracts(modules: str) -> None:
	allowed = modules.split(", ")
	faults = []
	for _plugin, other, module, where in _plugin_imports():
		if module not in allowed:
			faults.append(f"{where} importe {module} de {other}")
	assert not faults, "\n".join(faults)


@then("il demande cet autre plugin dans son manifest, avant sa version majeure suivante")
def bounded_requirement() -> None:
	faults = set()
	for plugin, other, _module, _where in _plugin_imports():
		manifest = json.loads((PLUGINS / plugin / "manifest.json").read_text(encoding="utf-8"))
		current = json.loads((PLUGINS / other / "manifest.json").read_text(encoding="utf-8"))["version"]
		major = int(current.partition(".")[0]) + 1
		wanted = manifest.get("requires", {}).get("plugins", {}).get(other, "")
		if not wanted.endswith(f",<{major}"):
			faults.add(f"{plugin} demande {other} « {wanted} », sans « ,<{major} »")
	assert not faults, faults


@then("aucun module de l'interface qui importe Qt n'exécute de requête")
def interface_without_queries() -> None:
	"""https://github.com/dascritch/machincast/issues/442 : les requêtes sont dans machincast.interface.queries, ou dans
	les modules sans Qt (deletion, groups, sessions…) ; une classe Qt les appelle."""
	faults = []
	for path in sorted((ROOT / "src" / "machincast" / "interface").glob("*.py")):
		tree = ast.parse(path.read_text(encoding="utf-8"))
		qt = False
		executed = []
		for node in ast.walk(tree):
			if (isinstance(node, ast.ImportFrom)) and (node.module is not None) and (node.module.startswith("PySide6")):
				qt = True
			if (
				(isinstance(node, ast.Call))
				and (isinstance(node.func, ast.Attribute))
				and (node.func.attr == "execute")
			):
				executed.append(node.lineno)
		if (qt) and (executed):
			faults.append(f"{path.name}:{executed[0]}")
	assert not faults, faults


QUERY_MODULES = (
	"player/queries.py",
	"indexer/queries.py",
	"webserver/queries.py",
	"interface/queries/",
	"prepare/queries.py",
	# L'adaptateur de Machin prepare recrée le schéma d'une base remise à neuf, par le compte qui la possède.
	"prepare/prepare_postgres.py",
	"admin_queries.py",
	"shared/queries.py",
	"plugins/queries.py",
	# open_connection endosse le rôle (SET ROLE), avant toute requête.
	"database.py",
)
"""Où s'écrivent les requêtes SQL, relatives à src/machincast (https://github.com/dascritch/machincast/issues/583)."""
"""Les modules dont les requêtes restent à déplacer : la liste se vide, binaire après binaire."""
SQL_TEXT = re.compile(
	r"^\s*\(?\s*(SELECT|INSERT|UPDATE|DELETE|WITH|CREATE|ALTER|DROP|GRANT|REVOKE|SET|VACUUM|LOCK|NOTIFY|LISTEN"
	r"|TRUNCATE|ANALYZE)\b"
)
"""Le début d'une chaîne SQL : un mot-clé en majuscules, comme le code les écrit. Sans COPY, que machincast.backup
cherche dans le script de pg_restore, sans l'exécuter."""


def _queries_outside(path: Path) -> list[int]:
	"""Les lignes d'un module qui exécutent une requête ou écrivent une chaîne SQL."""
	lines = []
	for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
		executed = (
			(isinstance(node, ast.Call))
			and (isinstance(node.func, ast.Attribute))
			and (node.func.attr in ("execute", "executemany"))
		)
		written = (isinstance(node, ast.Constant)) and (isinstance(node.value, str)) and (SQL_TEXT.match(node.value))
		if (executed) or (written):
			lines.append(node.lineno)
	return sorted(lines)


@then("aucune requête SQL n'est écrite ni exécutée hors des modules de requêtes")
def queries_in_their_modules() -> None:
	"""https://github.com/dascritch/machincast/issues/583 : un module de requêtes par binaire."""
	package = ROOT / "src" / "machincast"
	faults = []
	for path in sorted(package.rglob("*.py")):
		name = path.relative_to(package).as_posix()
		if (not name.startswith("migrations/")) and (not name.startswith(QUERY_MODULES)):
			lines = _queries_outside(path)
			if lines:
				faults.append(f"{name}:{lines[0]}")
	assert not faults, faults


@then(
	parsers.re(
		r"la requête « (?P<query>[^»]+) » (?:a pour jointure implicite « (?P<form>[^»]+) »|n'a que des jointures explicites)$"
	)
)
def query_joins(query: str, form: str | None) -> None:
	expected = []
	if form is not None:
		expected.append(form)
	assert implicit_joins(query) == expected


@then("aucune requête de src/, de plugins/, de tests/ ni de harness/ n'a de jointure implicite")
def repository_joins() -> None:
	"""https://github.com/dascritch/machincast/issues/780"""
	faults = []
	for folder in ("src", "plugins", "tests", "harness"):
		for path in sorted((ROOT / folder).rglob("*")):
			if path.suffix in (".py", ".sql"):
				for fault in joins_of(path):
					faults.append(f"{path.relative_to(ROOT)}:{fault}")
	assert not faults, faults


@when(parsers.parse("je vérifie la projection de la requête « {query} »"))
def check_projection(query: str) -> None:
	"""L'exemple du plan se joue dans l'étape suivante, qui reçoit la même requête."""


@then(parsers.re(r"la requête « (?P<query>[^»]+) » (?:a une projection « (?P<form>[^»]+) »|n'a aucune projection)$"))
def query_projection(query: str, form: str | None) -> None:
	expected = []
	if form is not None:
		expected.append(form)
	assert star_projections(query) == expected


@then("aucune requête de src/, de plugins/, de tests/ ni de harness/ n'a de projection « * »")
def repository_projections() -> None:
	"""https://github.com/dascritch/machincast/issues/1176"""
	faults = []
	for folder in ("src", "plugins", "tests", "harness"):
		for path in sorted((ROOT / folder).rglob("*")):
			if path.suffix in (".py", ".sql"):
				for fault in projections_of(path):
					faults.append(f"{path.relative_to(ROOT)}:{fault}")
	assert not faults, faults


@then("la configuration de ruff active les règles PLW0127 et PLW1510 sur le code de src")
def ruff_cleanups() -> None:
	"""https://github.com/dascritch/machincast/issues/443 : pas d'affectation à soi-même, un subprocess.run avec son
	check ; les tests en sont dispensés pour PLW1510. G004 reste inactive : le style du dépôt impose les f-strings."""
	ruff = _pyproject()["tool"]["ruff"]["lint"]
	assert {"PLW0127", "PLW1510"} <= set(ruff["select"])
	assert "PLW0127" not in ruff["per-file-ignores"]["tests/**"]
	assert "src/**" not in ruff["per-file-ignores"]


@then("chaque fonction publique de plus de 15 lignes a une docstring")
def long_public_functions_documented() -> None:
	"""https://github.com/dascritch/machincast/issues/443 : une fonction ou une méthode publique, sans « _ » initial,
	de plus de 15 lignes explique ce qu'elle fait ; le code généré (interface/ui), les fonctions imbriquées et les classes privées en sont dispensées."""
	limit = 15
	faults = []
	generated = ROOT / "src" / "machincast" / "interface" / "ui"
	for path in sorted((ROOT / "src" / "machincast").rglob("*.py")):
		tree = ast.parse(path.read_text(encoding="utf-8"))
		scopes = [tree.body]
		for node in tree.body:
			if (isinstance(node, ast.ClassDef)) and (not node.name.startswith("_")):
				scopes.append(node.body)
		for body in scopes:
			for node in body:
				if (isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)) and (not node.name.startswith("_")):
					length = ((node.end_lineno) or (node.lineno)) - node.lineno + 1
					undocumented = (length > limit) and ((ast.get_docstring(node)) is None)
					if (undocumented) and (generated not in path.parents):
						faults.append(f"{path.relative_to(ROOT)}:{node.lineno} {node.name}")
	assert not faults, faults


@then("aucun test n'appelle qtbot.wait ni time.sleep hors d'une boucle d'attente, sauf par tests/waiting.py")
def no_fixed_waiting() -> None:
	"""https://github.com/dascritch/machincast/issues/444 : une attente à durée fixe passe par `quiet` (l'absence d'un
	événement) ou `settle` (une condition) de tests/waiting.py ; un sondage dans une boucle, qui lit une condition à
	chaque tour, est une attente sur condition."""
	faults = []
	for path in sorted((ROOT / "tests").rglob("*.py")):
		tree = ast.parse(path.read_text(encoding="utf-8"))
		in_loop = set()
		for node in ast.walk(tree):
			if isinstance(node, ast.While | ast.For):
				for inner in ast.walk(node):
					in_loop.add(id(inner))
		for node in ast.walk(tree):
			waiting = (isinstance(node, ast.Call)) and (ast.unparse(node.func) in ("qtbot.wait", "time.sleep"))
			if (waiting) and (id(node) not in in_loop) and (path.name != "waiting.py"):
				faults.append(f"{path.name}:{node.lineno}")
	assert not faults, faults


@then("aucun fichier d'étapes partagées de tests/ ne dépasse 1500 lignes")
def steps_size() -> None:
	"""https://github.com/dascritch/machincast/issues/444 : les étapes d'un domaine ont leur greffon, au lieu d'un
	seul fichier qui grossit."""
	faults = []
	for path in sorted((ROOT / "tests").glob("*_steps.py")):
		lines = len(path.read_text(encoding="utf-8").splitlines())
		if lines > 1500:
			faults.append(f"{path.name} : {lines} lignes")
	assert not faults, faults


# Le lecteur de GStreamer qui se bloque parfois au démarrage (https://github.com/dascritch/machincast/issues/1212) :
# playbin3, seul ou en tête d'un pipeline écrit en toutes lettres.
PLAYBIN = re.compile(r"playbin3?(\s+\w[\w-]*=.*)?")
PLAYER_DEFINITION = SOURCES / "audio.py"


def _uses_playbin(code: str) -> bool:
	for node in ast.walk(ast.parse(code)):
		match node:
			case ast.ImportFrom(module="machincast.audio", names=names):
				if "PLAYER" in {alias.name for alias in names}:
					return True
			case ast.Attribute(value=ast.Name(id="audio"), attr="PLAYER"):
				return True
			case ast.Constant(value=str(text)):
				if PLAYBIN.fullmatch(text):
					return True
	return False


@when(parsers.re(r"je cherche playbin3 dans le code « (?P<code>.+) »"), target_fixture="searched_code")
def searched_code(code: str) -> str:
	return code


@then(parsers.re(r"ce code (?P<verdict>emploie|n'emploie pas) playbin3"))
def uses_playbin(searched_code: str, verdict: str) -> None:
	assert _uses_playbin(searched_code) is (verdict == "emploie")


@then("les seuls modules de src/ et de plugins/ qui emploient playbin3 sont :")
def players_watched(datatable: list[list[str]]) -> None:
	_header, *lines = datatable
	found = set()
	for path in (*SOURCES.rglob("*.py"), *(ROOT / "plugins").glob("*/src/**/*.py")):
		if (path != PLAYER_DEFINITION) and (_uses_playbin(path.read_text(encoding="utf-8"))):
			found.add(str(path.relative_to(ROOT)))
	assert found == {line[0] for line in lines}, "à ajouter à cette liste, et à blocked_start.feature"

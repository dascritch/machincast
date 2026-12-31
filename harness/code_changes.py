"""Quels jobs de la CI une PR concerne-t-elle ? Chaque job ne tourne que si la PR touche ce qu'il vérifie.

`python -m harness.code_changes --base <sha> --head <sha> [--github-output <fichier>]`

Écrit une ligne `<job>=true` ou `<job>=false` par job, sur la sortie et, avec `--github-output`, dans le fichier des
sorties du job (`$GITHUB_OUTPUT`). Les portées :

- `decodage` et `contrat` : leurs dossiers de tests, et tout fichier que ces tests importent, de proche en proche, dans
  `src/machincast` et `tests/` (lecture des `import` par ast, sans rien exécuter). Un test qui importe un nouveau
  module étend la portée sans autre changement. Les fichiers non Python de `src/` (migrations, gabarits, traductions)
  en font partie, par prudence. Un plugin qui a une suite de contrat (`plugins/<nom>/tests/contrat/`) la rejoue quand
  son code, ses migrations ou ses tests changent (https://github.com/dascritch/machincast/issues/913) ;
- `metriques` : le Python de `src/machincast`, que les métriques mesurent, et `harness/` ;
- `qualite` : tout fichier Python du dépôt, que ruff, mypy et les règles d'architecture lisent, et la référence de ces
  règles.

Une ligne de plus, `plugins=<noms>`, nomme les plugins que la PR modifie, séparés par des espaces : le job `plugins` joue
tous leurs tests, et eux seuls (https://github.com/dascritch/machincast/issues/1278). Vide, il est sauté.

Chaque job dépend aussi de son workflow, de `pyproject.toml`, de `constraints.txt` et de ce module. Aucun fichier
modifié, ou un lancement hors PR, fait tourner tous les jobs, sauf `plugins`, dont la suite complète joue les tests.
"""

import argparse
import ast
import functools
import re
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SOURCES = "src"
"""Le dossier des paquets importables de MachinCast."""
PACKAGES = {"machincast": SOURCES, "tests": ""}
"""Les paquets du dépôt suivis par les imports, et le dossier qui les contient."""
COMMON = frozenset({"pyproject.toml", "constraints.txt", "harness/code_changes.py"})
TESTS_WORKFLOW = ".github/workflows/tests-ci.yml"
METRICS_WORKFLOW = ".github/workflows/metriques.yml"
BASELINE = "harness/architecture_baseline.json"

TEST_ENTRIES: dict[str, tuple[str, ...]] = {
	"decodage": ("tests/integration_ci", "tests/playback_steps.py", "tests/contrat/son"),
	"contrat": ("tests/contrat",),
}
"""Les tests de chaque job de tests, d'où partent les imports. `tests/playback_steps.py` est chargé par `-p`."""
PLUGIN_CONTRACTS = "plugins/*/tests/contrat"
"""Les suites de contrat des plugins, que joue le job « contrat »."""
PLUGIN_PARTS = ("src", "migrations", "tests")
"""Ce qui, dans un plugin, change ce que vérifie sa suite de contrat."""
PLUGIN_FILE = re.compile(r"plugins/([a-z0-9_]+)/(?!doc/)(?!.*\.md$).+")
"""Un fichier de plugin, sauf sa documentation. Son nom, que le workflow passe à bash, n'a que ces caractères."""


def _entries(job: str, root: Path) -> tuple[str, ...]:
	"""Les tests d'un job, d'où partent les imports."""
	if job != "contrat":
		return TEST_ENTRIES[job]
	contracts = [path.relative_to(root).as_posix() for path in sorted(root.glob(PLUGIN_CONTRACTS))]
	return (*TEST_ENTRIES[job], *contracts)


def _directories(job: str, root: Path) -> list[str]:
	"""Les dossiers dont tout fichier concerne le job : ses tests, et les plugins dont il joue le contrat."""
	directories = list(TEST_ENTRIES[job])
	for entry in _entries(job, root)[len(directories) :]:
		plugin = PurePosixPath(entry).parents[1]
		directories.extend(str(plugin / part) for part in PLUGIN_PARTS)
	return directories


def _module_files(name: str, root: Path) -> list[Path]:
	"""Les fichiers qu'exécute l'import de `name` : le module et les `__init__.py` de ses paquets parents."""
	head = name.split(".")[0]
	if head not in PACKAGES:
		return []
	base = root / PACKAGES[head] if PACKAGES[head] != "" else root
	parts = name.split(".")
	files = []
	for depth in range(1, len(parts) + 1):
		path = base.joinpath(*parts[:depth])
		if (path / "__init__.py").is_file():
			files.append(path / "__init__.py")
		elif path.with_suffix(".py").is_file():
			files.append(path.with_suffix(".py"))
	return files


def _package_of(path: Path, root: Path) -> str:
	"""Le nom du paquet qui contient le fichier, pour résoudre ses imports relatifs."""
	relative = path.relative_to(root)
	if relative.parts[0] == SOURCES:
		relative = relative.relative_to(SOURCES)
	return ".".join(relative.with_suffix("").parts[:-1])


def _imported_names(path: Path, root: Path) -> set[str]:
	"""Les modules que le fichier importe, imports dans les fonctions compris, et les sous-modules d'un `from`."""
	tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
	names: set[str] = set()
	for node in ast.walk(tree):
		if isinstance(node, ast.Import):
			for alias in node.names:
				names.add(alias.name)
		elif isinstance(node, ast.ImportFrom):
			module = node.module or ""
			if node.level > 0:
				package = _package_of(path, root).split(".")
				package = package[: len(package) - (node.level - 1)]
				module = ".".join([*package, module]) if module != "" else ".".join(package)
			names.add(module)
			for alias in node.names:
				names.add(f"{module}.{alias.name}")
	return names


def imported_files(entries: Iterable[str], root: Path = ROOT) -> set[str]:
	"""Les fichiers des entrées, et ceux qu'elles importent de proche en proche, relatifs à la racine du dépôt."""
	pending: list[Path] = []
	for entry in entries:
		path = root / entry
		if path.is_dir():
			pending.extend(sorted(path.rglob("*.py")))
		elif path.is_file():
			pending.append(path)
	seen: set[Path] = set()
	while pending:
		path = pending.pop()
		if path in seen:
			continue
		seen.add(path)
		for name in _imported_names(path, root):
			pending.extend(_module_files(name, root))
	return {path.relative_to(root).as_posix() for path in seen}


def _under(path: str, directory: str) -> bool:
	return path.startswith(directory.rstrip("/") + "/")


@functools.cache
def _test_files(job: str, root: Path) -> frozenset[str]:
	"""La portée d'un job de tests, lue une fois par processus."""
	return frozenset(imported_files(_entries(job, root), root))


def _test_scope(job: str, root: Path) -> Callable[[str], bool]:
	entries = _directories(job, root)
	files = _test_files(job, root)

	def concerned(path: str) -> bool:
		if path in COMMON or path == TESTS_WORKFLOW or path in files:
			return True
		if any(_under(path, entry) or path == entry for entry in entries):
			return True
		return _under(path, SOURCES) and PurePosixPath(path).suffix != ".py"

	return concerned


def _metrics_scope(path: str) -> bool:
	if path in COMMON or path == METRICS_WORKFLOW or _under(path, "harness"):
		return True
	return _under(path, "src/machincast") and path.endswith(".py")


def _quality_scope(path: str) -> bool:
	return path in COMMON or path in (METRICS_WORKFLOW, BASELINE) or PurePosixPath(path).suffix in {".py", ".pyi"}


def scopes(root: Path = ROOT) -> dict[str, Callable[[str], bool]]:
	"""Pour chaque job, la question : ce fichier modifié le concerne-t-il ?"""
	return {
		"decodage": _test_scope("decodage", root),
		"contrat": _test_scope("contrat", root),
		"metriques": _metrics_scope,
		"qualite": _quality_scope,
	}


def concerned_jobs(paths: Iterable[str], root: Path = ROOT) -> dict[str, bool]:
	"""Chaque job, et s'il doit tourner. Aucun fichier modifié les fait tous tourner, par prudence."""
	changed = list(paths)
	result = {}
	for job, concerned in scopes(root).items():
		result[job] = (changed == []) or any(concerned(path) for path in changed)
	return result


def changed_plugins(paths: Iterable[str], root: Path = ROOT) -> list[str]:
	"""Les plugins modifiés qui ont des tests, dans l'ordre alphabétique ; un plugin supprimé n'en a plus."""
	names = {found[1] for path in paths if (found := PLUGIN_FILE.fullmatch(path)) is not None}
	return sorted(name for name in names if (root / "plugins" / name / "tests").is_dir())


def changed_paths(base: str, head: str) -> list[str]:
	"""Les fichiers modifiés entre la base de la PR et sa tête, depuis leur ancêtre commun."""
	result = subprocess.run(
		["git", "diff", "--name-only", f"{base}...{head}"], check=True, capture_output=True, text=True
	)
	return [line for line in result.stdout.splitlines() if line != ""]


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument("--base", help="commit de la branche de base ; sans lui, tous les jobs tournent")
	parser.add_argument("--head", help="commit de tête de la PR")
	parser.add_argument("--github-output", type=Path, help="fichier des sorties du job, $GITHUB_OUTPUT")
	arguments = parser.parse_args()
	paths: list[str] = []
	if (arguments.base is not None) and (arguments.head is not None):
		paths = changed_paths(arguments.base, arguments.head)
	lines = [f"{job}={str(run).lower()}" for job, run in concerned_jobs(paths).items()]
	lines.append(f"plugins={' '.join(changed_plugins(paths))}")
	print("\n".join(lines))
	if arguments.github_output is not None:
		with arguments.github_output.open("a", encoding="utf-8") as output:
			output.write("\n".join(lines) + "\n")


if __name__ == "__main__":
	main()

"""Chaque job de la CI ne tourne que si la PR touche ce qu'il vérifie."""

import subprocess
from pathlib import Path

import pytest
from harness.code_changes import changed_paths, changed_plugins, concerned_jobs, imported_files

JOBS = {"decodage", "contrat", "metriques", "qualite"}


def _running(*paths: str) -> set[str]:
	return {job for job, run in concerned_jobs(paths).items() if run}


@pytest.mark.parametrize(
	"path",
	[
		"doc/fr/developpement/plugins-et-ports.md",
		"doc/fr/utilisateur/captures/antenne.png",
		"README.md",
		"plugins/simulation/README.md",
		"LICENSE",
		"install.sh",
	],
)
def test_aucun_job_pour_un_fichier_hors_de_leurs_portees(path: str) -> None:
	assert _running(path) == set()


@pytest.mark.parametrize("path", ["pyproject.toml", "constraints.txt", "harness/code_changes.py"])
def test_tous_les_jobs_pour_les_dependances_et_la_garde(path: str) -> None:
	assert _running(path) == JOBS


def test_aucun_fichier_modifie_fait_tout_tourner() -> None:
	assert _running() == JOBS


def test_le_harnais_ne_rejoue_pas_les_tests_de_lecture() -> None:
	assert _running("harness/metrics/sources.py") == {"metriques", "qualite"}


def test_la_reference_des_ecarts_d_architecture_rejoue_la_qualite() -> None:
	assert "qualite" in _running("harness/architecture_baseline.json")


def test_le_workflow_des_metriques_ne_rejoue_pas_les_tests_de_lecture() -> None:
	assert _running(".github/workflows/metriques.yml") == {"metriques", "qualite"}


def test_le_workflow_des_tests_ne_rejoue_que_les_tests() -> None:
	assert _running(".github/workflows/tests-ci.yml") == {"decodage", "contrat"}


def test_un_module_de_l_ordonnanceur_rejoue_les_deux_suites() -> None:
	assert _running("src/machincast/player/rundown.py") == JOBS


def test_un_module_hors_des_imports_du_contrat_ne_le_rejoue_pas() -> None:
	running = _running("src/machincast/webserver/nginx.py")
	assert "contrat" not in running
	assert {"metriques", "qualite"} <= running


def test_un_plugin_sans_contrat_ne_rejoue_que_la_qualite() -> None:
	"""spectrum_wave n'a pas de base, donc ni port ni suite de contrat."""
	assert _running("plugins/spectrum_wave/src/machincast_spectrum_wave/colours.py") == {"qualite"}


@pytest.mark.parametrize(
	("path", "jobs"),
	[
		("plugins/color_the_shows/src/machincast_color_the_shows/genres_postgres.py", {"contrat", "qualite"}),
		("plugins/color_the_shows/tests/genre_doubles.py", {"contrat", "qualite"}),
		("plugins/color_the_shows/migrations/color_the_shows.0001.colours.sql", {"contrat"}),
		("plugins/color_the_shows/doc/couleurs.md", set()),
	],
)
def test_un_plugin_qui_a_un_contrat_le_rejoue(path: str, jobs: set[str]) -> None:
	"""https://github.com/dascritch/machincast/issues/913"""
	assert _running(path) == jobs


@pytest.mark.parametrize(
	("paths", "plugins"),
	[
		(["plugins/push/src/machincast_push/worker.py"], ["push"]),
		(["plugins/push/tests/features/push.feature", "plugins/push/manifest.json"], ["push"]),
		(["plugins/rerun/migrations/rerun.0001.rerun.sql", "plugins/push/src/x.py"], ["push", "rerun"]),
		(["plugins/push/doc/push.md", "plugins/push/README.md"], []),
		(["plugins/README.md", "src/machincast/clock.py"], []),
		(["plugins/disparu/src/x.py"], []),
		([], []),
	],
)
def test_les_plugins_modifies_se_nomment(paths: list[str], plugins: list[str]) -> None:
	"""https://github.com/dascritch/machincast/issues/1278 : un plugin supprimé, ou dont seule la documentation change, n'a
	rien à rejouer."""
	assert changed_plugins(paths) == plugins


def test_un_nom_de_plugin_ne_porte_pas_de_commande(tmp_path: Path) -> None:
	"""Le workflow passe ces noms à bash : une PR venue d'un fork peut nommer un dossier comme elle veut."""
	for name in ("$(id)", "a b", "sain"):
		(tmp_path / "plugins" / name / "tests").mkdir(parents=True)
	paths = [f"plugins/{name}/src/x.py" for name in ("$(id)", "a b", "sain")]
	assert changed_plugins(paths, tmp_path) == ["sain"]


def test_un_fichier_non_python_des_sources_rejoue_les_tests() -> None:
	assert _running("src/machincast/migrations/0001.sql") == {"decodage", "contrat"}


def test_un_test_du_contrat_ne_rejoue_pas_le_decodage() -> None:
	assert _running("tests/contrat/test_sound_repository.py") == {"contrat", "qualite"}


def test_les_imports_se_suivent_de_proche_en_proche(tmp_path: Path) -> None:
	"""Un test qui importe a, qui importe b dans une fonction : b est dans la portée, c ne l'est pas."""
	package = tmp_path / "src" / "machincast"
	package.mkdir(parents=True)
	(package / "__init__.py").write_text("", encoding="utf-8")
	(package / "a.py").write_text("def f():\n\tfrom . import b\n", encoding="utf-8")
	(package / "b.py").write_text("", encoding="utf-8")
	(package / "c.py").write_text("", encoding="utf-8")
	(tmp_path / "tests").mkdir()
	(tmp_path / "tests" / "test_x.py").write_text("from machincast import a\n", encoding="utf-8")
	assert imported_files(["tests"], tmp_path) == {
		"tests/test_x.py",
		"src/machincast/__init__.py",
		"src/machincast/a.py",
		"src/machincast/b.py",
	}


def _git(repository: Path, *arguments: str) -> str:
	result = subprocess.run(["git", *arguments], cwd=repository, check=True, capture_output=True, text=True)
	return result.stdout.strip()


def test_changed_paths_since_the_common_ancestor(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Un fichier modifié sur la base après le départ de la branche n'est pas compté pour la PR."""
	_git(tmp_path, "init", "-q", "-b", "preprod")
	_git(tmp_path, "config", "user.email", "test@example.invalid")
	_git(tmp_path, "config", "user.name", "test")
	(tmp_path / "README.md").write_text("départ\n", encoding="utf-8")
	_git(tmp_path, "add", ".")
	_git(tmp_path, "commit", "-q", "-m", "départ")
	_git(tmp_path, "checkout", "-q", "-b", "docs")
	(tmp_path / "doc").mkdir()
	(tmp_path / "doc" / "page.md").write_text("page\n", encoding="utf-8")
	_git(tmp_path, "add", ".")
	_git(tmp_path, "commit", "-q", "-m", "page")
	head = _git(tmp_path, "rev-parse", "HEAD")
	_git(tmp_path, "checkout", "-q", "preprod")
	(tmp_path / "code.py").write_text("x = 1\n", encoding="utf-8")
	_git(tmp_path, "add", ".")
	_git(tmp_path, "commit", "-q", "-m", "code")
	base = _git(tmp_path, "rev-parse", "HEAD")
	monkeypatch.chdir(tmp_path)
	assert changed_paths(base, head) == ["doc/page.md"]

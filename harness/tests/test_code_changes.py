"""Les jobs de vérification du code ne tournent que si la PR modifie du code."""

import subprocess
from pathlib import Path

import pytest
from harness.code_changes import changed_paths, is_documentation, touches_code


@pytest.mark.parametrize(
	"path",
	[
		"doc/fr/developpement/plugins-et-ports.md",
		"doc/fr/utilisateur/captures/antenne.png",
		"README.md",
		"tests/README.md",
		"plugins/simulation/README.md",
		"plugins/simulation/doc/simulation.md",
		"LICENSE",
	],
)
def test_documentation(path: str) -> None:
	assert is_documentation(path)


@pytest.mark.parametrize(
	"path",
	[
		"src/machincast/player/broadcast.py",
		"src/machincast/interface/news.md",
		"src/machincast/templates/installation.md",
		"plugins/push/src/machincast_push/notes.md",
		"tests/features/plugins.feature",
		".github/workflows/tests-ci.yml",
		"pyproject.toml",
		"src/machincast/locale/fr/LC_MESSAGES/machincast.po",
		"harness/code_changes.py",
		"install.sh",
	],
)
def test_code(path: str) -> None:
	assert not is_documentation(path)


def test_documentation_only_skips_the_checks() -> None:
	assert not touches_code(["doc/fr/developpement/README.md", "README.fr.md"])


def test_one_code_file_runs_the_checks() -> None:
	assert touches_code(["doc/fr/developpement/README.md", "src/machincast/cli.py"])


def test_no_file_runs_the_checks() -> None:
	assert touches_code([])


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

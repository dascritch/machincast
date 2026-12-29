"""Le classement des fichiers à découpler, sur un dépôt fictif (https://github.com/dascritch/machincast/issues/1199)."""

import subprocess
from pathlib import Path

import pytest
from harness import architecture
from harness.hotspots import Hotspot, ranked, revisions, table
from harness.source_code import Gap, Source

SCREEN = "src/machincast/interface/ecran.py"
RULE = "src/machincast/player/regle.py"
QUIET = "src/machincast/player/calme.py"
BRANCHED = "def lire(a):\n\tif a:\n\t\tif a > 1:\n\t\t\treturn a\n"


def _git(root: Path, *arguments: str) -> None:
	who = ("-c", "user.name=essai", "-c", "user.email=essai@radio.example", "-c", "commit.gpgsign=false")
	subprocess.run(["git", "-C", str(root), *who, *arguments], check=True, capture_output=True)


def _commit(root: Path, *paths: str, text: str) -> None:
	for path in paths:
		(root / path).parent.mkdir(parents=True, exist_ok=True)
		(root / path).write_text(text, encoding="utf-8")
	_git(root, "add", "--all")
	_git(root, "commit", "--message", "essai")


def test_revisions_leave_out_merges_and_translations(tmp_path: Path) -> None:
	_git(tmp_path, "init", "--initial-branch", "preprod")
	_commit(tmp_path, SCREEN, "src/machincast/locale/fr/LC_MESSAGES/machincast.po", text="1")
	_git(tmp_path, "checkout", "-b", "dev")
	_commit(tmp_path, SCREEN, text="2")
	_git(tmp_path, "checkout", "preprod")
	_commit(tmp_path, RULE, text="1")
	_git(tmp_path, "merge", "--no-ff", "dev")
	assert revisions(tmp_path) == {SCREEN: 2, RULE: 1}


def test_files_are_ranked_by_gaps_times_revisions() -> None:
	gaps = [Gap(SCREEN, 1, ""), Gap(RULE, 1, ""), Gap(RULE, 2, ""), Gap(QUIET, 1, ""), Gap(QUIET, 2, "")]
	sources = [Source.from_text(SCREEN, BRANCHED), Source.from_text(RULE, ""), Source.from_text(QUIET, "")]
	assert ranked(gaps, {SCREEN: 9, RULE: 3}, sources) == [
		Hotspot(SCREEN, 1, 9, 3),
		Hotspot(RULE, 2, 3, 0),
		Hotspot(QUIET, 2, 0, 0),
	]


def test_the_table_says_how_much_the_first_files_weigh() -> None:
	lines = table([Hotspot(SCREEN, 1, 6, 3), Hotspot(RULE, 2, 2, 0)], 1).splitlines()
	assert lines[0] == "Fichiers à découpler : 1 sur 2, 60 % des écarts × révisions sur 6 mois"
	assert lines[-1].split() == ["6", "1", "6", "3", SCREEN]
	assert len(lines) == 3


@pytest.mark.parametrize(("arguments", "count"), [(["--hotspots"], 10), (["--hotspots", "50"], 50)])
def test_the_command_shows_ten_files_or_as_many_as_asked(
	capsys: pytest.CaptureFixture[str], arguments: list[str], count: int
) -> None:
	assert architecture.main(arguments) == 0
	assert capsys.readouterr().out.startswith(f"Fichiers à découpler : {count} sur ")

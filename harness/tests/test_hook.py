"""Ce que l'agent reçoit après un fichier modifié (https://github.com/dascritch/machincast/issues/1155)."""

import json
import subprocess
from pathlib import Path

import pytest
from harness import hook
from harness.source_code import ROOT

SETTINGS = ROOT / ".claude/settings.json"
FAULTY = "from machincast import plugins\npoints = plugins.active().points\n"


def event(path: Path) -> str:
	return json.dumps({"hook_event_name": "PostToolUse", "tool_name": "Edit", "tool_input": {"file_path": str(path)}})


def written(root: Path, name: str, text: str) -> Path:
	path = root / name
	path.parent.mkdir(parents=True)
	path.write_text(text, encoding="utf-8")
	return path


def test_the_agent_gets_the_file_the_line_and_the_rule(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
	path = written(tmp_path, "src/machincast/player/essai.py", FAULTY)
	assert hook.main(event(path), tmp_path) == hook.REFUSED
	said = capsys.readouterr().err
	assert "src/machincast/player/essai.py:2 : " in said
	assert "(règle 9, Machin player reçoit les points des plugins de son point d'entrée)" in said


@pytest.mark.parametrize(
	("name", "text"),
	[
		("src/machincast/player/essai.py", "points = ()\n"),
		("src/machincast/interface/essai.py", FAULTY),
		("plugins/essai/tests/test_essai.py", FAULTY),
		("plugins/essai/manifest.json", "{}"),
	],
)
def test_the_agent_is_not_disturbed(tmp_path: Path, name: str, text: str, capsys: pytest.CaptureFixture[str]) -> None:
	assert hook.main(event(written(tmp_path, name, text)), tmp_path) == 0
	assert capsys.readouterr().err == ""


def test_a_file_out_of_the_repository_is_ignored(tmp_path: Path) -> None:
	assert hook.main(event(tmp_path / "ailleurs.py"), tmp_path / "depot") == 0


def test_claude_code_runs_it_after_each_edit() -> None:
	"""La commande de .claude/settings.json, telle quelle, avec le python3 du poste, et depuis un autre répertoire."""
	(after,) = json.loads(SETTINGS.read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
	(command,) = after["hooks"]
	assert after["matcher"] == "Edit|Write"
	done = subprocess.run(
		["bash", "-c", command["command"]],
		input=event(ROOT / "src/machincast/player/rundown.py"),
		env={"CLAUDE_PROJECT_DIR": str(ROOT), "PATH": "/usr/bin:/bin"},
		cwd="/",
		capture_output=True,
		text=True,
		check=False,
	)
	assert (done.returncode, done.stderr) == (0, "")

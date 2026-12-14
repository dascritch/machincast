"""Le type Result : Ok ou Err, lu par match, et mypy --strict signale un cas oublié (https://github.com/dascritch/machincast/issues/845)."""

import os
import subprocess
import sys
import textwrap
from pathlib import Path

from machincast.shared.result import Err, Ok

ROOT = Path(__file__).resolve().parents[2]

COMPLETE = """
from typing import assert_never

from machincast.shared.result import Err, Ok, Result


def describe(result: Result[int, str]) -> str:
	match result:
		case Ok(value=value):
			return str(value)
		case Err(error=error):
			return error
		case _:
			assert_never(result)
"""

FORGOTTEN = """
from typing import assert_never

from machincast.shared.result import Err, Ok, Result


def describe(result: Result[int, str]) -> str:
	match result:
		case Ok(value=value):
			return str(value)
		case _:
			assert_never(result)
"""


def _mypy(tmp_path: Path, code: str) -> subprocess.CompletedProcess[str]:
	snippet = tmp_path / "snippet.py"
	snippet.write_text(textwrap.dedent(code), encoding="utf-8")
	environment = dict(os.environ, MYPYPATH=str(ROOT / "src"))
	command = [
		sys.executable,
		"-m",
		"mypy",
		"--strict",
		"--no-incremental",
		"--cache-dir",
		str(tmp_path / "cache"),
		str(snippet),
	]
	return subprocess.run(command, capture_output=True, text=True, env=environment, check=False, cwd=tmp_path)


def test_ok_et_err_se_lisent_par_match() -> None:
	assert Ok(3) == Ok(3)
	assert Ok(3) != Err("trois")
	match Err("fichier illisible"):
		case Ok(value=value):
			raise AssertionError(f"Ok inattendu : {value}")
		case Err(error=error):
			assert error == "fichier illisible"


def test_un_match_complet_passe_mypy(tmp_path: Path) -> None:
	result = _mypy(tmp_path, COMPLETE)
	assert result.returncode == 0, result.stdout


def test_un_cas_oublie_est_signale_par_mypy(tmp_path: Path) -> None:
	result = _mypy(tmp_path, FORGOTTEN)
	assert result.returncode != 0, result.stdout
	assert "Err[str]" in result.stdout, result.stdout

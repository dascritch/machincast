"""Lire un plugin en anglais (https://github.com/dascritch/machincast/issues/1022) : les scénarios tournent en français,
et MachinCast choisit sa langue à son import, avec les noms des jours. Le code a donc son propre processus."""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]


def english(code: str, plugin: Path) -> Any:
	"""Ce que ce code imprime en JSON, lancé en anglais, avec les modules de ce plugin."""
	environment = {**os.environ, "LANGUAGE": "en", "PYTHONPATH": str(plugin / "src")}
	completed = subprocess.run(
		[sys.executable, "-c", code], capture_output=True, text=True, timeout=60, env=environment, cwd=ROOT, check=False
	)
	assert completed.returncode == 0, completed.stderr
	return json.loads(completed.stdout)

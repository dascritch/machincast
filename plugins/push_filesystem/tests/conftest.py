"""Les fixtures des scénarios du plugin « push_filesystem » (https://github.com/dascritch/machincast/issues/681) : celles de
MachinCast (tests/conftest.py), et les étapes du plugin « push », qu'il demande (push_steps)."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PUSH = PLUGIN.parent / "push"
for directory in (PUSH / "tests", PUSH / "src", PLUGIN / "src", PLUGIN / "tests"):
	sys.path.insert(0, str(directory))

pytest_plugins = ["tests.conftest", "push_steps"]

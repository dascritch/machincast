"""Les fixtures des scénarios des tableurs (https://github.com/dascritch/machincast/issues/391). Ils reprennent celles de
MachinCast (tests/conftest.py), sans base."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

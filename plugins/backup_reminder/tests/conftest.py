"""Les fixtures des scénarios du rappel des sauvegardes (https://github.com/dascritch/machincast/issues/828).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test : le plugin n'a pas de table à lui.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

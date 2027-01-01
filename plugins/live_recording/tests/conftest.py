"""Les fixtures des scénarios de l'enregistrement du direct (https://github.com/dascritch/machincast/issues/733).

Ils reprennent celles de MachinCast (tests/conftest.py) ; le plugin n'a ni table ni colonne.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

"""Les fixtures des scénarios du plugin virtuel « public_title » (https://github.com/dascritch/machincast/issues/374).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test : le plugin n'a ni table ni colonne.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pytest_plugins = ["tests.conftest"]

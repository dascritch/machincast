"""Les fixtures des scénarios du plugin « push » (https://github.com/dascritch/machincast/issues/123).

Ils reprennent celles de MachinCast (tests/conftest.py), et, pour ceux du plugin dans MachinCast, la même base de test : le
plugin n'a ni table ni colonne, ses destinations et ses publications sont des paramètres de la table parameters du cœur.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(PLUGIN / "tests"))

pytest_plugins = ["tests.conftest", "push_steps"]

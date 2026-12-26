"""Les fixtures des scénarios de la banque en emoji (https://github.com/dascritch/machincast/issues/505).

Ils reprennent celles de MachinCast (tests/conftest.py) : le plugin n'a ni table ni colonne, son emoji est au début du
nom interne des banques. Seule la fiche de la banque se joue sur la base de test.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

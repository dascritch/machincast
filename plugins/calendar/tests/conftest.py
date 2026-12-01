"""Les fixtures des scénarios du calendrier (https://github.com/dascritch/machincast/issues/662).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test : le plugin n'a ni table ni colonne,
il lit la grille. Les scénarios chargent aussi les plugins « alternation » et « rerun », voisins dans plugins/, pour un
créneau en alternance et une rediffusion.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(ROOT / "plugins" / "alternation" / "src"))
sys.path.insert(0, str(ROOT / "plugins" / "rerun" / "src"))

pytest_plugins = ["tests.conftest"]

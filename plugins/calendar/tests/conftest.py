"""Les fixtures des scénarios du calendrier (https://github.com/dascritch/machincast/issues/662).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test : le plugin n'a ni table ni colonne,
il lit la grille. Les scénarios chargent aussi les plugins « alternation » et « rerun », voisins dans plugins/, pour un
créneau en alternance et une rediffusion.
"""

import os
import sys
from pathlib import Path

# Le PDF par semaine s'imprime par Qt WebEngine (https://github.com/dascritch/machincast/issues/715), dont le bac à sable
# de Chromium refuse de tourner sous root, le compte de certains postes de test.
if os.geteuid() == 0:
	os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--no-sandbox")

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(ROOT / "plugins" / "alternation" / "src"))
sys.path.insert(0, str(ROOT / "plugins" / "rerun" / "src"))

pytest_plugins = ["tests.conftest"]

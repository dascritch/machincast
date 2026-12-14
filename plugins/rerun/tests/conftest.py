"""Les fixtures des scénarios des rediffusions (https://github.com/dascritch/machincast/issues/664).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test : le plugin n'a ni table ni
colonne, une rediffusion est un événement, ses réglages dans sa colonne properties. Les scénarios d'un créneau en
alternance chargent aussi le plugin « alternation », et ceux du calendrier exporté le plugin « push », voisins dans
plugins/.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))
sys.path.insert(0, str(ROOT / "plugins" / "alternation" / "src"))
sys.path.insert(0, str(ROOT / "plugins" / "push" / "src"))

pytest_plugins = ["tests.conftest"]

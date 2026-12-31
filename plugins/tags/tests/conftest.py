"""Les fixtures des scénarios des étiquettes (https://github.com/dascritch/machincast/issues/1096).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test : les tables des étiquettes sont celles
du cœur (https://github.com/dascritch/machincast/issues/1095).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

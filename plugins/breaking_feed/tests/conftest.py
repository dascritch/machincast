"""Les fixtures des scénarios de l'imprévu vers un feed (https://github.com/dascritch/machincast/issues/473).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test. Le plugin n'a pas de table : ses
imprévus sont des événements, que les scénarios purgent comme les autres tables.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

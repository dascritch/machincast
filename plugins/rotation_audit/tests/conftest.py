"""Les fixtures des scénarios de l'audit des rotations (https://github.com/dascritch/machincast/issues/433).

Ils reprennent celles de MachinCast (tests/conftest.py), sur la même base de test. Le plugin n'a pas de table : ses
rotations visées sont des paramètres de la table parameters du cœur, que les scénarios purgent comme les autres tables.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

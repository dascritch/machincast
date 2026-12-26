"""Les fixtures des scénarios de la diffusion en stream (https://github.com/dascritch/machincast/issues/386).

Ils reprennent celles de MachinCast (tests/conftest.py), et, pour ceux du plugin dans MachinCast, la même base de test. Le
plugin n'a pas de table : ses destinations sont des paramètres de la table parameters du cœur, que les scénarios purgent
comme les autres tables.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
PLUGIN = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(PLUGIN / "src"))

pytest_plugins = ["tests.conftest"]

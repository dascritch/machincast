"""Étapes des règles d'architecture, vérifiées en lisant le code (https://github.com/dascritch/machincast/issues/1160).

La CI les joue à chaque PR, avec pytest et pytest-bdd pour seules dépendances, et sans tests/conftest.py. Une règle qui a
encore des écarts émet un avertissement, que pytest montre à la fin : combien, et les fichiers qui en ont le plus.
"""

import re
import warnings
from collections import Counter
from pathlib import Path

from harness import architecture
from pytest_bdd import parsers, scenarios, then

scenarios("architecture.feature")

FEATURE = Path(__file__).resolve().parents[1] / "features" / "architecture.feature"
SHOWN = 5
"""Les fichiers que nomme un avertissement ; python -m harness.architecture les donne tous."""


class ArchitectureWarning(UserWarning):
	"""Du code s'écarte d'une règle d'architecture."""


def _rule(key: str) -> architecture.Rule | architecture.ImportRule:
	(found,) = [rule for rule in architecture.EVERY_RULE if rule.key == key]
	return found


@then(parsers.parse("aucun code ne s'écarte de la règle « {key} »"))
def followed(key: str) -> None:
	rule = _rule(key)
	gaps = rule.gaps(architecture.sources())
	assert rule.blocking
	assert gaps == [], f"règle {rule.number}, {rule.text} :\n" + "\n".join(str(gap) for gap in gaps)


@then(parsers.parse("la règle « {key} » avertit de ses écarts"))
def warns(key: str) -> None:
	rule = _rule(key)
	gaps = rule.gaps(architecture.sources())
	assert not rule.blocking
	said = "plus aucun écart, la rendre bloquante dans harness/architecture.py et architecture.feature"
	if gaps != []:
		worst = Counter(gap.path for gap in gaps).most_common(SHOWN)
		said = "le plus dans " + ", ".join(f"{path} ({count})" for path, count in worst)
	warnings.warn(f"{architecture.summary(rule, gaps)} ; {said}", ArchitectureWarning, stacklevel=1)


@then("les règles de cette page sont celles du harnais")
def all_played() -> None:
	played = re.findall(r"^\t\t\t\| ([a-z-]+) +\|$", FEATURE.read_text(encoding="utf-8"), re.MULTILINE)
	assert sorted(played) == sorted(rule.key for rule in architecture.EVERY_RULE)

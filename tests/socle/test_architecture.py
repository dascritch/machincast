"""Étapes des règles d'architecture, vérifiées en lisant le code (https://github.com/dascritch/machincast/issues/1160).

La CI les joue à chaque PR, avec pytest et pytest-bdd pour seules dépendances, et sans tests/conftest.py. Une règle qui a
encore des écarts émet un avertissement, que pytest montre à la fin : combien, et les fichiers qui en ont le plus. Elle
échoue s'il y en a plus que dans la référence (https://github.com/dascritch/machincast/issues/906).
"""

import re
import warnings
from collections import Counter
from pathlib import Path

from harness import architecture, baseline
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


@then(parsers.parse("la règle « {key} » avertit de ses écarts"), target_fixture="key")
def warns(key: str) -> str:
	rule = _rule(key)
	gaps = rule.gaps(architecture.sources())
	assert not rule.blocking
	said = "plus aucun écart, la rendre bloquante dans harness/architecture.py et architecture.feature"
	if gaps != []:
		worst = Counter(gap.path for gap in gaps).most_common(SHOWN)
		said = "le plus dans " + ", ".join(f"{path} ({count})" for path, count in worst)
	warnings.warn(f"{architecture.summary(rule, gaps)} ; {said}", ArchitectureWarning, stacklevel=1)
	return key


@then("elle n'en a pas plus que sa référence")
def not_above_its_baseline(key: str) -> None:
	rule = _rule(key)
	gaps, known = rule.gaps(architecture.sources()), baseline.read()[key]
	assert baseline.difference(gaps, known) <= 0, architecture.comparison(rule, gaps, known)


@then("les règles de cette page sont celles du harnais")
def all_played() -> None:
	played = re.findall(r"^\t\t\t\| ([a-z-]+) +\|$", FEATURE.read_text(encoding="utf-8"), re.MULTILINE)
	assert sorted(played) == sorted(rule.key for rule in architecture.EVERY_RULE)

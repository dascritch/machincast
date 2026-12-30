"""La référence des écarts d'architecture : combien chaque règle en a encore, fichier par fichier
(https://github.com/dascritch/machincast/issues/906).

harness/architecture_baseline.json ne garde que les règles qui ont encore des écarts : une règle suivie partout refuse
le premier. `python -m harness.architecture --update-baseline` la réécrit, quand des écarts ont disparu, ou pour en
accepter un de plus : la PR le montre alors dans son diff, et le justifie.
"""

import json
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path

from harness.source_code import Gap

FILE = Path(__file__).with_name("architecture_baseline.json")

type Counts = Mapping[str, int]
"""Les écarts d'une règle, par fichier."""


UPDATE = "python -m harness.architecture --update-baseline"


def read() -> dict[str, dict[str, int]]:
	found: dict[str, dict[str, int]] = json.loads(FILE.read_text(encoding="utf-8"))
	return found


def write(rules: Mapping[str, Counts]) -> None:
	FILE.write_text(json.dumps(rules, indent="\t", sort_keys=True) + "\n", encoding="utf-8")


def counted(gaps: Sequence[Gap]) -> Counter[str]:
	return Counter(gap.path for gap in gaps)


def difference(gaps: Sequence[Gap], known: Counts) -> int:
	"""Combien d'écarts de plus que la référence, tous fichiers confondus : un code qui change de fichier n'en ajoute pas."""
	return len(gaps) - sum(known.values())


def suspects(gaps: Sequence[Gap], known: Counts) -> list[Gap]:
	"""Les écarts des fichiers qui en ont plus que la référence. Une ligne bouge à chaque modification et ne dit pas lequel
	est nouveau : tous ceux du fichier sont donnés."""
	found = counted(gaps)
	return [gap for gap in gaps if found[gap.path] > known.get(gap.path, 0)]

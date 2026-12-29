"""Par quel fichier commencer : les écarts d'architecture d'un fichier, multipliés par ses révisions
(https://github.com/dascritch/machincast/issues/1199).

Un fichier plein d'écarts que personne ne touche peut attendre ; un fichier que chaque ticket modifie coûte à chaque fois.
"""

import subprocess
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from cognitive_complexity.api import get_cognitive_complexity

from harness.metrics.classes import functions_of
from harness.source_code import ROOT, Gap, Source

MONTHS = 6
"""L'historique que lisent les révisions."""


@dataclass(frozen=True)
class Hotspot:
	path: str
	gaps: int
	revisions: int
	cognitive: int
	"""La complexité cognitive du fichier, somme de celles de ses fonctions."""

	@property
	def score(self) -> int:
		return self.gaps * self.revisions


def revisions(root: Path = ROOT) -> Counter[str]:
	"""Les commits qui ont touché chaque fichier Python, sans les merges ; un catalogue de locale/ n'en est pas un."""
	command = ["git", "-C", str(root), "log", f"--since={MONTHS} months ago", "--no-merges", "--format=", "--name-only"]
	said = subprocess.run([*command, "--", "*.py"], capture_output=True, text=True, check=True)
	return Counter(said.stdout.split())


def ranked(gaps: Iterable[Gap], changed: Mapping[str, int], sources: Iterable[Source]) -> list[Hotspot]:
	"""Les fichiers qui ont un écart, celui à découpler en premier d'abord."""
	counts = Counter(gap.path for gap in gaps)
	found = []
	for source in sources:
		if source.path in counts:
			cognitive = sum(get_cognitive_complexity(function) for function in functions_of(source.tree.body))
			found.append(Hotspot(source.path, counts[source.path], changed.get(source.path, 0), cognitive))
	return sorted(found, key=lambda one: (-one.score, one.path))


def table(hotspots: Sequence[Hotspot], count: int) -> str:
	shown = hotspots[:count]
	weight = sum(one.score for one in shown) / max(1, sum(one.score for one in hotspots))
	lines = [
		f"Fichiers à découpler : {len(shown)} sur {len(hotspots)}, "
		f"{100 * weight:.0f} % des écarts × révisions sur {MONTHS} mois",
		f"{'poids':>7}{'écarts':>8}{'révisions':>11}{'complexité':>12}  fichier",
	]
	lines.extend(f"{one.score:>7}{one.gaps:>8}{one.revisions:>11}{one.cognitive:>12}  {one.path}" for one in shown)
	return "\n".join(lines) + "\n"

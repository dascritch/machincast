"""Séquences : suites de sonores et de banques réutilisables dans les événements
(https://github.com/dascritch/machincast/issues/99, spec § 3.1 et § 4.3).

Une séquence se place comme un élément de la liste d'un événement. Elle joue ses éléments dans l'ordre de leur
position ; chaque élément est un sonore ou une banque, jamais une autre séquence. Son déroulé est dans
machincast.player.rundown : ce module ne fait que porter ses valeurs et la règle de reprise.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SequenceItem:
	"""Un élément de la liste d'une séquence : un sonore ou une banque."""

	id: int
	sequence: int
	position: int
	sound: int | None
	bank: int | None


@dataclass(frozen=True)
class Sequence:
	id: int
	name: str
	items: list[SequenceItem]
	"""Dans l'ordre de leur position."""


def items_after(sequence: Sequence, last: int | None) -> list[SequenceItem]:
	"""Éléments qui restent à jouer après le dernier joué ; tous si dernier est None. Un dernier élément supprimé
	depuis termine la séquence : on ne sait plus où la reprendre."""
	if last is None:
		return sequence.items
	ids = []
	for item in sequence.items:
		ids.append(item.id)
	if last not in ids:
		return []
	return sequence.items[ids.index(last) + 1 :]

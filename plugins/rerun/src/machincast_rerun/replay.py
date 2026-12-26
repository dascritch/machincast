"""Ce qu'une rediffusion rejoue (https://github.com/dascritch/machincast/issues/664).

Une rediffusion est un événement de la grille dont la colonne properties a, sous la clé KEY, sa source, l'émission ou
le spécial rediffusé, son décalage, de 0 (le même jour) à MOST_OFFSET jours après la session rejouée, et s'il en
rejoue les mêmes sonores, ou la liste :

	{"rerun": {"source": 12, "offset": 1, "sounds": true}}

Au point « grid.substitutions », son occurrence qui commence un jour rejoue la session de sa source qui a commencé
tant de jours avant (Substitution.replaying, https://github.com/dascritch/machincast/issues/691) : la grille la fait
jouer par ce qui l'a jouée, l'émission qu'un créneau en alternance y a fait jouer, sous son nom, et ne la joue pas si
cette session n'a pas eu lieu, sautée ou espacée ; avec sounds, Machin player en rejoue les mêmes sonores
(https://github.com/dascritch/machincast/issues/692).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from machincast.shared.grid import Event, Priority, Replay, Substitution

KEY = "rerun"
MOST_OFFSET = 15
"""Une rediffusion joue au plus tard quinze jours après la session qu'elle rejoue."""


@dataclass(frozen=True)
class Rerun:
	"""Les réglages d'une rediffusion : sa source, son décalage en jours, et si elle rejoue les mêmes sonores."""

	source: int
	offset: int = 1
	sounds: bool = True

	def stored(self) -> dict[str, object]:
		return {"source": self.source, "offset": self.offset, "sounds": self.sounds}


@dataclass(frozen=True)
class Planned:
	"""L'événement d'une rediffusion, à écrire."""

	name: str
	priority: Priority
	start: datetime
	end: datetime
	days: frozenset[int]
	"""Ses jours de récurrence, 0 pour lundi ; vide si elle ne joue qu'une fois."""
	rerun: Rerun


def _whole(value: object) -> int | None:
	if (isinstance(value, int)) and (not isinstance(value, bool)):
		return value
	return None


def read(properties: Mapping[str, object]) -> Rerun | None:
	"""La rediffusion rangée dans les propriétés d'un événement ; None s'il n'en est pas une, ou qu'elle est invalide."""
	found = properties.get(KEY)
	if not isinstance(found, Mapping):
		return None
	source = _whole(found.get("source"))
	offset = _whole(found.get("offset"))
	if (source is None) or (offset is None) or (not 0 <= offset <= MOST_OFFSET):
		return None
	return Rerun(source, offset, found.get("sounds") is not False)


def _replaying(event: Event, day: date) -> Replay | None:
	found = read(event.properties)
	if found is None:
		return None
	return Replay(found.source, day - timedelta(days=found.offset), sounds=found.sounds)


def substitution() -> Substitution:
	"""La réponse du plugin au point « grid.substitutions » : il ne fait jouer aucun autre événement, il rejoue."""
	return Substitution(lambda _event: frozenset(), lambda _event, _day: None, replaying=_replaying)

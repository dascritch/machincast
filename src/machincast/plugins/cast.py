"""Ce que Machin cast raconte aux plugins (https://github.com/dascritch/machincast/issues/1120).

Le contrat de ses points : des types figés, jusqu'aux feuilles (https://github.com/dascritch/machincast/issues/1155). Le reste
de l'antenne, comme la banque du sonore ou ceux qui suivent, se lit dans Context.playing.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta


@dataclass(frozen=True)
class Event:
	"""« cast.event_start » : l'événement à l'antenne, ou celui qui lui prête son nom."""

	identifier: int
	name: str
	"""Son nom interne ; vide si Machin player n'a pas pu le lire."""


@dataclass(frozen=True)
class Sound:
	"""« cast.sound_start » : le sonore qui commence."""

	identifier: int
	public_text: str
	"""Ce qui se publie, masquage appliqué."""
	artist: str
	title: str
	"""L'artiste et le titre, jamais masqués ; vides s'ils sont inconnus."""
	start: datetime
	duration: timedelta | None
	"""None pour un stream."""

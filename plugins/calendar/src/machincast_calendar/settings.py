"""Les réglages du dernier export, gardés pour les suivants (https://github.com/dascritch/machincast/issues/662), partagés
par les postes de la station.

La présentation, les noms, les sessions annulées, les rediffusions, les couleurs, les champs de métadonnées, le format,
et la durée du planning,
en jours : le prochain export la reprend depuis le lundi de sa semaine. Sans « keep », seul ce refus est gardé, et la
fenêtre propose les réglages par défaut. Un réglage absent ou invalide prend sa valeur par défaut.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from machincast_calendar.planning import DEFAULT_WEEKS, FORMATS, LAYOUTS, NAMES, PDF, PUBLIC, WEEK

LONGEST = 366
"""La plus longue durée gardée, en jours."""


@dataclass(frozen=True)
class Kept:
	"""Les réglages gardés ; keep, les garder encore au prochain export."""

	layout: str = WEEK
	names: str = PUBLIC
	cancelled: bool = False
	reruns: bool = True
	colours: bool = True
	format: str = PDF
	days: int = DEFAULT_WEEKS * 7
	keep: bool = True
	metadata: tuple[str, ...] = ()
	"""Les champs de métadonnées montrés (https://github.com/dascritch/machincast/issues/649)."""
	details: bool = False
	"""Les heures et la priorité dans les blocs (https://github.com/dascritch/machincast/issues/717)."""

	def stored(self) -> dict[str, Any]:
		if not self.keep:
			return {"keep": False}
		return {
			"layout": self.layout,
			"names": self.names,
			"cancelled": self.cancelled,
			"reruns": self.reruns,
			"colours": self.colours,
			"format": self.format,
			"days": self.days,
			"keep": True,
			"metadata": list(self.metadata),
			"details": self.details,
		}


def _choice(value: object, choices: tuple[str, ...], default: str) -> str:
	if value in choices:
		return str(value)
	return default


def _flag(value: object, *, default: bool) -> bool:
	if isinstance(value, bool):
		return value
	return default


def _days(value: object) -> int:
	if (isinstance(value, int)) and (not isinstance(value, bool)) and (1 <= value <= LONGEST):
		return value
	return DEFAULT_WEEKS * 7


def from_stored(public: Mapping[str, Any]) -> Kept:
	if public.get("keep") is False:
		return Kept(keep=False)
	return Kept(
		layout=_choice(public.get("layout"), LAYOUTS, WEEK),
		names=_choice(public.get("names"), NAMES, PUBLIC),
		cancelled=_flag(public.get("cancelled"), default=False),
		reruns=_flag(public.get("reruns"), default=True),
		colours=_flag(public.get("colours"), default=True),
		format=_choice(public.get("format"), FORMATS, PDF),
		days=_days(public.get("days")),
		metadata=_names(public.get("metadata")),
		details=_flag(public.get("details"), default=False),
	)


def _names(value: object) -> tuple[str, ...]:
	"""Des noms de champs, en texte ; le reste est ignoré."""
	found: list[str] = []
	if isinstance(value, list):
		for name in value:
			if isinstance(name, str):
				found.append(name)
	return tuple(found)

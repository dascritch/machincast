"""Les relevés de l'élément level de GStreamer, communs à tous les VU-mètres (https://github.com/dascritch/machincast/issues/796),
sans importer ni GStreamer ni Qt : le port des niveaux s'en sert (https://github.com/dascritch/machincast/issues/1015).
"""

from dataclasses import dataclass
from typing import Protocol

LEVEL = "level"
"""Le nom des messages de l'élément level de GStreamer."""


class Structure(Protocol):
	"""Ce que reading lit d'un message de GStreamer (Gst.Structure), sans importer GStreamer."""

	def get_name(self) -> str: ...

	def get_value(self, fieldname: str) -> object: ...


@dataclass(frozen=True)
class Reading:
	"""Un relevé de l'élément level : le VU (RMS) et la crête de chaque canal, en décibels."""

	levels: list[float]
	peaks: list[float]


def _decibels(value: object) -> list[float]:
	found = []
	if isinstance(value, (list, tuple)):
		for level in value:
			found.append(float(level))
	return found


def reading(structure: Structure | None) -> Reading | None:
	"""Le relevé d'un message de l'élément level, ou None pour un autre message
	(https://github.com/dascritch/machincast/issues/796)."""
	if (structure is None) or (structure.get_name() != LEVEL):
		return None
	return Reading(_decibels(structure.get_value("rms")), _decibels(structure.get_value("peak")))

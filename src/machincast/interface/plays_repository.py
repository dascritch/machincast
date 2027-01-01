"""Le port de l'onglet Airplay (https://github.com/dascritch/machincast/issues/1159, machincast.interface.airplay_tab).
L'adaptateur est machincast.interface.plays_postgres, la doublure des tests tests.doubles.plays."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol

from machincast.interface.kinds_repository import KindsRepository
from machincast.player.outputs import Line


@dataclass(frozen=True)
class DisplayedPlay:
	start: datetime
	end: datetime | None
	"""None pour le passage en cours."""
	duration: timedelta | None
	artist: str | None
	title: str | None
	event: str | None
	sequence: str | None
	bank: str | None
	without_incident: bool | None
	id_sound: int | None = None
	id_event: int | None = None
	sequence_id: int | None = None
	id_bank: int | None = None
	"""Les éléments du passage, pour ouvrir leur fiche (https://github.com/dascritch/machincast/issues/144) ; None
	pour un élément supprimé depuis."""
	location: str | None = None
	"""Chemin du fichier, ou adresse du stream, recopié au passage (https://github.com/dascritch/machincast/issues/344)."""
	public_text: str | None = None
	"""Ce que les auditeurs ont vu du passage, masquage appliqué (https://github.com/dascritch/machincast/issues/858)."""
	hidden: bool = False
	"""Son artiste et son titre sont masqués au public (https://github.com/dascritch/machincast/issues/827)."""


class PlaysRepository(KindsRepository, Protocol):
	"""Ces deux lectures donnent les passages commencés depuis since, jusqu'à until s'il est donné
	(https://github.com/dascritch/machincast/issues/629), du plus récent au plus ancien. Elles lèvent Unreachable
	(machincast.plugins.repository) quand la base ne répond pas."""

	def displayed_plays(self, since: datetime, until: datetime | None) -> list[DisplayedPlay]:
		"""Les passages que l'onglet montre."""
		...

	def exported_plays(self, since: datetime, until: datetime | None) -> list[Line]:
		"""Les mêmes, tels que les écrit un export (https://github.com/dascritch/machincast/issues/244)."""
		...

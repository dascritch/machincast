"""Le port de la fenêtre de pré-écoute (https://github.com/dascritch/machincast/issues/1159, machincast.interface.preview).
L'adaptateur est machincast.interface.preview_postgres, la doublure des tests tests.doubles.preview."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from machincast.shared.feed_access import Authentication


@dataclass(frozen=True)
class StoredSource:
	"""Ce que la base dit d'un sonore à pré-écouter."""

	stream: bool
	location: str | None
	url: str | None
	"""Son adresse, ou celle de son feed."""
	artist: str | None
	title: str | None
	duration: timedelta | None
	detected_start: timedelta | None
	detected_end: timedelta | None
	silence_detection: bool
	"""Il joue sans ses silences détectés."""
	crossfade_start: timedelta | None
	crossfade_end: timedelta | None
	audited: bool
	buffer: timedelta | None = None
	"""La mémoire tampon de son feed."""
	authentication: Authentication | None = None
	"""Celle de son feed, son secret en clair, vide si la clé ne le déchiffre pas
	(https://github.com/dascritch/machincast/issues/804)."""
	fallback_urls: tuple[str, ...] = ()
	"""Les adresses de secours de son feed (https://github.com/dascritch/machincast/issues/805)."""


class PreviewRepository(Protocol):
	def stored(self, sound: int) -> StoredSource | None:
		"""Ce sonore ; None s'il n'est plus en base. Lève Unreachable (machincast.plugins.repository) quand la base ne répond
		pas."""
		...

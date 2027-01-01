"""Le port de l'enregistrement du direct (https://github.com/dascritch/machincast/issues/733) : ses réglages, ce que Machin cast
demande d'un sonore, et ce que la fenêtre propose."""

from datetime import datetime
from typing import Protocol

from machincast.shared.feed_access import Authentication
from machincast_live_recording.recordings import Settings, Source


class RecordingsRepository(Protocol):
	def settings(self) -> Settings:
		"""Les réglages enregistrés, ou ceux du départ."""
		...

	def write_settings(self, settings: Settings) -> None: ...

	def feed_of(self, sound: int) -> int | None:
		"""Le feed que suit ce sonore ; None s'il n'en suit pas."""
		...

	def authentication(self, feed: int) -> Authentication | None:
		"""Le compte et le mot de passe que demande le flux de ce feed, en clair ; None s'il n'en demande pas."""
		...

	def sources(self) -> list[Source]:
		"""Les feeds, entrées audio comprises, par nom. Au rôle de l'interface."""
		...

	def bank_directories(self) -> list[str]:
		"""Les répertoires des banques, où rien ne s'enregistre. Au rôle de l'interface."""
		...

	def note_incident(self, message: str, instant: datetime) -> None: ...

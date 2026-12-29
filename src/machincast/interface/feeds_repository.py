"""Le port de la fiche d'un feed (https://github.com/dascritch/machincast/issues/1159, machincast.interface.feed_card).
L'adaptateur est machincast.interface.feeds_postgres, la doublure des tests tests.doubles.feeds.

La fiche ne reçoit ni la clé des secrets, que garde l'adaptateur, ni le secret chiffré : elle sait s'il y en a un, et
ne le reçoit en clair que par secret, à la demande."""

from dataclasses import dataclass
from datetime import timedelta
from typing import Protocol

from machincast.interface.insertions_repository import Named
from machincast.shared.feed_access import Authentication
from machincast.shared.parameters import WrongSecretKey
from machincast.shared.result import Result


@dataclass(frozen=True)
class StoredFeed:
	name: str
	url: str
	buffer: timedelta
	authentication: Authentication | None = None
	"""Son secret toujours vide : has_secret dit s'il y en a un, secret le donne."""
	has_secret: bool = False
	fallback_urls: tuple[str, ...] = ()


@dataclass(frozen=True)
class EditedFeed:
	"""Un feed à enregistrer."""

	name: str
	url: str
	buffer: timedelta
	authentication: Authentication | None = None
	"""Un secret vide garde celui en base ; None retire l'authentification, et son secret."""
	fallback_urls: tuple[str, ...] = ()


class FeedsRepository(Protocol):
	"""Chaque opération lève Unreachable (machincast.plugins.repository) quand la base ne répond pas."""

	def feed(self, identifier: int) -> StoredFeed | None: ...

	def streams(self, identifier: int) -> list[Named]:
		"""Les streams, non supprimés, qui suivent le feed, par titre ; l'adresse du feed nomme celui qui n'en a pas."""
		...

	def name_taken(self, name: str, identifier: int | None) -> bool:
		"""Un autre feed porte ce nom."""
		...

	def insert(self, feed: EditedFeed) -> int:
		"""L'identifiant du nouveau feed. Un secret à écrire sans clé lève MissingSecretKey
		(machincast.shared.parameters), et rien ne s'écrit."""
		...

	def update(self, identifier: int, feed: EditedFeed) -> None:
		"""Sans toucher aux propriétés d'un plugin. Un secret à écrire sans clé lève MissingSecretKey, et rien ne
		s'écrit."""
		...

	def secret(self, identifier: int) -> Result[str, WrongSecretKey]:
		"""Le secret de l'authentification, en clair : Ok vide sans secret, ou sans clé ; Err pour une clé qui ne le
		déchiffre pas."""
		...

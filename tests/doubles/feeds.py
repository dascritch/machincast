"""Doublure en mémoire du port de la fiche d'un feed (machincast.interface.feeds_repository), pour sa suite de contrat et
les scénarios de la fiche (https://github.com/dascritch/machincast/issues/1159).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from copy import copy
from dataclasses import replace

from machincast.interface.feeds_repository import EditedFeed, StoredFeed
from machincast.interface.insertions_repository import Named
from machincast.plugins.repository import Unreachable
from machincast.shared.feed_access import SCOPE
from machincast.shared.parameters import MissingSecretKey, WrongSecretKey
from machincast.shared.result import Err, Ok, Result


class InMemoryFeeds:
	def __init__(self, key: str | None = "une clé de test") -> None:
		self.key = key
		self.feeds: dict[int, StoredFeed] = {}
		self.secrets: dict[int, tuple[str, str]] = {}
		"""Le secret de chaque feed, après la clé qui l'a chiffré."""
		self.following: dict[int, list[tuple[int, str | None]]] = {}
		"""Les streams qui suivent chaque feed : identifiant et titre."""
		self.asked = 0
		"""Le nombre de fois où un secret a été demandé en clair."""
		self.error = ""
		"""Ce que répond une base injoignable ; vide, elle répond."""

	def under(self, key: str | None) -> "InMemoryFeeds":
		"""Les mêmes feeds, lus et écrits avec cette clé, ou sans."""
		other = copy(self)
		other.key = key
		return other

	def feed(self, identifier: int) -> StoredFeed | None:
		self._reach()
		return self.feeds.get(identifier)

	def streams(self, identifier: int) -> list[Named]:
		self._reach()
		streams = [
			Named(stream, (title) or (self.feeds[identifier].url))
			for stream, title in self.following.get(identifier, [])
		]
		return sorted(streams, key=lambda stream: (stream.name, stream.identifier))

	def name_taken(self, name: str, identifier: int | None) -> bool:
		self._reach()
		return any((feed.name == name) and (number != identifier) for number, feed in self.feeds.items())

	def insert(self, feed: EditedFeed) -> int:
		identifier = max(self.feeds, default=0) + 1
		self.update(identifier, feed)
		return identifier

	def update(self, identifier: int, feed: EditedFeed) -> None:
		self._reach()
		authentication = feed.authentication
		if authentication is None:
			self.secrets.pop(identifier, None)
		else:
			self._seal(identifier, authentication.secret)
			authentication = replace(authentication, secret="")
		self.feeds[identifier] = StoredFeed(
			feed.name, feed.url, feed.buffer, authentication, identifier in self.secrets, feed.fallback_urls
		)

	def secret(self, identifier: int) -> Result[str, WrongSecretKey]:
		self._reach()
		self.asked += 1
		if (self.key is None) or (identifier not in self.secrets):
			return Ok("")
		key, secret = self.secrets[identifier]
		if key != self.key:
			return Err(WrongSecretKey(SCOPE))
		return Ok(secret)

	def _seal(self, identifier: int, secret: str) -> None:
		if secret == "":
			return
		if self.key is None:
			raise MissingSecretKey
		self.secrets[identifier] = (self.key, secret)

	def _reach(self) -> None:
		if self.error != "":
			raise Unreachable(self.error)

"""Doublure en mémoire du port de la diffusion en stream (machincast_streaming.streams_repository), pour tester la station,
la fenêtre et le bandeau sans PostgreSQL (https://github.com/dascritch/machincast/issues/920)."""

from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import datetime

from machincast_streaming import destinations
from machincast_streaming.destinations import Destination
from machincast_streaming.states import State
from machincast_streaming.streams_repository import PasswordLost, StreamsRepository

from machincast.plugins.repository import Unreachable
from machincast.shared.parameters import MissingSecretKey, WrongSecretKey


@dataclass(frozen=True)
class _Stored:
	destination: Destination
	"""Son mot de passe compris."""
	key: str | None = None
	"""La clé qui a chiffré le mot de passe."""

	def unlocked(self, key: str | None) -> str:
		"""Le mot de passe ; vide sans clé."""
		if (key is None) or (self.destination.password == ""):
			return ""
		if key != self.key:
			raise WrongSecretKey(destinations.SCOPE)
		return self.destination.password


class InMemoryStreams:
	def __init__(self) -> None:
		self._stored: dict[str, _Stored] = {}
		self._states: dict[str, State] = {}
		self.incidents: list[tuple[str, str]] = []
		"""Le genre et le message de chaque incident du log."""
		self.reachable = True

	@contextmanager
	def opened(self) -> Iterator[StreamsRepository]:
		"""Le dépôt, comme l'ouvre le cœur (machincast.plugins.repository)."""
		if not self.reachable:
			raise Unreachable("connexion refusée")
		yield self

	def destinations(self, key: str | None) -> list[Destination]:
		found = []
		for _name, stored in sorted(self._stored.items()):
			found.append(replace(stored.destination, password=stored.unlocked(key)))
		return found

	def password(self, name: str, key: str | None) -> str:
		if name not in self._stored:
			return ""
		return self._stored[name].unlocked(key)

	def save(self, destination: Destination, key: str | None, former: str | None = None) -> None:
		if (destination.password != "") and (key is None):
			raise MissingSecretKey
		former = (former) or (destination.name)
		kept = self._stored.get(former)
		stored = _Stored(destination, key)
		if (kept is not None) and (kept.destination.password != ""):
			if (key is None) and (former != destination.name):
				raise PasswordLost
			if key is not None:
				kept.unlocked(key)
			if destination.password == "":
				stored = _Stored(replace(destination, password=kept.destination.password), kept.key)
		self._stored.pop(former, None)
		self._stored[destination.name] = stored

	def remove(self, name: str) -> None:
		self._stored.pop(name, None)

	def states(self) -> dict[str, State]:
		return dict(self._states)

	def write_state(self, state: State) -> None:
		self._states[state.name] = state

	def note_incident(self, kind: str, message: str, instant: datetime) -> None:
		self.incidents.append((kind, message))

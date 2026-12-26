"""Adaptateur PostgreSQL du port de la diffusion en stream (https://github.com/dascritch/machincast/issues/920), au rôle de la
lecture dans Machin player, de l'interface dans Machin interface. Les destinations et l'état des flux sont des paramètres
du cœur (machincast.shared.parameters), les mots de passe chiffrés par PostgreSQL."""

from datetime import datetime
from typing import Any

import psycopg

from machincast.player.saving import record
from machincast.shared import parameters
from machincast_streaming import destinations, states
from machincast_streaming.destinations import PASSWORD, Destination
from machincast_streaming.states import State
from machincast_streaming.streams_repository import PasswordLost

Connection = psycopg.Connection[Any]


class PostgresStreams:
	"""Le dépôt sur une connexion ouverte, dans la transaction de celui qui l'ouvre."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def destinations(self, key: str | None) -> list[Destination]:
		found = parameters.read_scope(self._connection, destinations.SCOPE, key)
		return sorted((destinations.destination_from(parameter) for parameter in found), key=destinations.by_name)

	def password(self, name: str, key: str | None) -> str:
		if key is None:
			return ""
		stored = parameters.read(self._connection, destinations.SCOPE, name, key)
		if stored is None:
			return ""
		return destinations.destination_from(stored).password

	def save(self, destination: Destination, key: str | None, former: str | None = None) -> None:
		secret: dict[str, Any] = {}
		if destination.password != "":
			secret = {PASSWORD: destination.password}
		if (former is not None) and (former != destination.name):
			stored = parameters.read(self._connection, destinations.SCOPE, former, key)
			if (stored is not None) and (stored.has_secret) and (secret == {}):
				if key is None:
					raise PasswordLost
				secret = dict(stored.secret)
			self.remove(former)
		identity = (destinations.SCOPE, destination.name)
		parameters.write(self._connection, identity, destination.public(), secret, key)

	def remove(self, name: str) -> None:
		parameters.delete(self._connection, destinations.SCOPE, name)

	def states(self) -> dict[str, State]:
		found = parameters.read_scope(self._connection, states.SCOPE, None)
		return {parameter.name: states.state_from(parameter) for parameter in found}

	def write_state(self, state: State) -> None:
		parameters.write(self._connection, (states.SCOPE, state.name), state.public(), {}, None)

	def note_incident(self, kind: str, message: str, instant: datetime) -> None:
		record(self._connection, "incident", kind, message, instant)

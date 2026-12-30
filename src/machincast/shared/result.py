"""Un résultat qui vaut Ok ou Err, lu par match (https://github.com/dascritch/machincast/issues/845).

Un échec se lit dans le type de retour. Le match oblige à traiter les deux cas : mypy --strict signale un cas oublié,
quand le match se termine par assert_never. Pas de chaînage (map, and_then) : il attend un premier usage réel.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Ok[T]:
	"""Le résultat réussi, avec sa valeur."""

	value: T


@dataclass(frozen=True)
class Err[E]:
	"""L'échec, avec sa raison."""

	error: E


type Result[T, E] = Ok[T] | Err[E]

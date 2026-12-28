"""Un secret rangé hors de la table parameters : l'authentification d'un feed, dans ses propriétés
(https://github.com/dascritch/machincast/issues/804), et la clé de l'application d'authentification d'un compte
(https://github.com/dascritch/machincast/issues/1156).

Il est chiffré par pgcrypto avec la clé parameters.key de machincast.toml, comme les secrets des paramètres
(machincast.shared.parameters), puis mis en texte ASCII (armor). La clé n'est jamais en base.
"""

import psycopg
from psycopg.rows import TupleRow

from machincast.shared import queries
from machincast.shared.parameters import MissingSecretKey, WrongSecretKey
from machincast.shared.result import Err, Ok, Result

Connection = psycopg.Connection[TupleRow]


def seal(connection: Connection, text: str, key: str | None) -> str:
	"""Le secret chiffré ; sans clé, lève MissingSecretKey."""
	if key is None:
		raise MissingSecretKey
	line = queries.seal(connection, text, key)
	assert line is not None
	return str(line[0])


def unseal(connection: Connection, sealed: str | None, key: str | None, owner: str) -> Result[str, WrongSecretKey]:
	"""Le secret en clair : Ok vide sans secret ou sans clé, Err(WrongSecretKey), qui nomme owner, pour une clé qui ne
	le déchiffre pas. La transaction reste utilisable."""
	if (sealed is None) or (key is None):
		return Ok("")
	try:
		with connection.transaction():
			line = queries.unseal(connection, sealed, key)
	except psycopg.Error:
		return Err(WrongSecretKey(owner))
	assert line is not None
	return Ok(str(line[0]))

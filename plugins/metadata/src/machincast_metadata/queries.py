"""Les requêtes des métadonnées (https://github.com/dascritch/machincast/issues/649).

Les champs et le répertoire des documents sont des paramètres de la table parameters du cœur
(machincast.shared.parameters) ; les valeurs d'un événement sont dans sa colonne properties, sous la clé du plugin,
sans toucher aux autres clés : {"metadata": {"podcast": "https://…"}}.
"""

import json
from typing import Any

import psycopg

Connection = psycopg.Connection[Any]
KEY = "metadata"
"""La clé du plugin, dans la colonne properties des événements."""


def event_values(connection: Connection) -> list[tuple[int, str, object]]:
	"""Chaque émission ou spécial non supprimé : identifiant, priorité et valeurs, None sans elles."""
	return connection.execute(
		"SELECT id, priority::text, properties -> %s FROM events"
		" WHERE deleted_at IS NULL AND priority IN ('show', 'special')",
		(KEY,),
	).fetchall()


def values_of(connection: Connection, event: int) -> object:
	"""Les valeurs de l'événement, ou None."""
	found = connection.execute("SELECT properties -> %s FROM events WHERE id = %s", (KEY, event)).fetchone()
	if found is None:
		return None
	return found[0]


def write_values(connection: Connection, event: int, values: dict[str, str]) -> None:
	"""Les valeurs de l'événement ; sans valeur, la clé du plugin quitte ses propriétés."""
	if values == {}:
		connection.execute("UPDATE events SET properties = properties - %s WHERE id = %s", (KEY, event))
		return
	connection.execute(
		"UPDATE events SET properties = properties || jsonb_build_object(%s::text, %s::jsonb) WHERE id = %s",
		(KEY, json.dumps(values), event),
	)


def forget_field(connection: Connection, name: str) -> None:
	"""Un champ retiré quitte les événements qui avaient une valeur pour lui."""
	connection.execute(
		"UPDATE events SET properties = properties #- ARRAY[%s, %s] WHERE properties -> %s ? %s",
		(KEY, name, KEY, name),
	)
	connection.execute(
		"UPDATE events SET properties = properties - %s WHERE properties -> %s = '{}'::jsonb",
		(KEY, KEY),
	)

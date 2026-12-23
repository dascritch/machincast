"""Les requêtes de l'audit des rotations (https://github.com/dascritch/machincast/issues/433), au rôle
machincast_interface : elles ne font que lire les événements, leurs listes, les séquences, les banques et les sonores.
Les rotations visées et l'événement choisi sont des paramètres (machincast_rotation_audit.targets).

Un sonore jouable, pour l'estimation : actif, non supprimé, dans sa période de diffusion quand elle est renseignée ; son
maximum de lectures n'est pas compté.
"""

from datetime import datetime
from typing import Any

import psycopg

Connection = psycopg.Connection[Any]

PLAYABLE = (
	"s.state = 'active' AND s.deleted_at IS NULL AND (s.broadcast_start IS NULL OR s.broadcast_start <= %(instant)s)"
	" AND (s.broadcast_end IS NULL OR s.broadcast_end > %(instant)s)"
)


def events(connection: Connection) -> list[tuple[int, str, str]]:
	"""Les événements non supprimés qui ont une liste : identifiant, nom interne et priorité, les fils antenne
	d'abord."""
	return connection.execute(
		"SELECT e.id, e.internal_name, e.priority::text FROM events e WHERE e.deleted_at IS NULL"
		" AND EXISTS (SELECT 1 FROM event_items i WHERE i.event_id = e.id)"
		" ORDER BY e.priority <> 'background_programming', e.internal_name, e.id"
	).fetchall()


def items(connection: Connection, event: int) -> list[tuple[int | None, int | None]]:
	"""Les éléments de la liste de l'événement, ses séquences dépliées, dans leur ordre : la banque, ou le sonore. Une
	séquence supprimée ne fournit rien."""
	return connection.execute(
		"SELECT i.bank_id, i.sound_id FROM unfolded_items i LEFT JOIN sequences q ON q.id = i.sequence_id"
		" WHERE i.event_id = %s AND q.deleted_at IS NULL AND num_nonnulls(i.bank_id, i.sound_id) = 1"
		" ORDER BY i.position, i.sequence_position",
		(event,),
	).fetchall()


def banks(
	connection: Connection, identifiers: list[int], instant: datetime
) -> list[tuple[int, str, int, float | None]]:
	"""Chaque banque non supprimée de la liste : identifiant, nom interne, nombre de sonores jouables et leur durée
	moyenne en secondes, None si aucune n'est connue ; dans l'ordre des noms."""
	return connection.execute(
		"SELECT b.id, b.internal_name, count(s.id), extract(epoch FROM avg(s.duration))::float FROM banks b"
		" LEFT JOIN bank_sounds bs ON bs.bank_id = b.id"
		f" LEFT JOIN sounds s ON s.id = bs.sound_id AND {PLAYABLE}"
		" WHERE b.id = ANY(%(banks)s) AND b.deleted_at IS NULL GROUP BY b.id ORDER BY b.internal_name, b.id",
		{"banks": identifiers, "instant": instant},
	).fetchall()


def sounds(connection: Connection, identifiers: list[int], instant: datetime) -> list[tuple[int, float | None]]:
	"""Chaque sonore jouable de la liste : identifiant, et sa durée en secondes, None si inconnue."""
	return connection.execute(
		f"SELECT s.id, extract(epoch FROM s.duration)::float FROM sounds s WHERE s.id = ANY(%(sounds)s) AND {PLAYABLE}",
		{"sounds": identifiers, "instant": instant},
	).fetchall()

"""Les requêtes du plugin « push », toutes ici (https://github.com/dascritch/machincast/issues/123) : ce que lit
l'antenne, au rôle de la lecture dans Machin player, de l'interface dans Machin interface. Les destinations et les publications, elles, sont des
paramètres du cœur (machincast.shared.parameters). L'appelant ouvre la transaction.
"""

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]

RECENT_PLAYS = 200
"""Les derniers passages lus pour retrouver les événements passés."""


def event_names(connection: Connection, event: int) -> TupleRow | None:
	"""Le nom interne et le nom public d'un événement."""
	return connection.execute("SELECT internal_name, public_name FROM events WHERE id = %s", (event,)).fetchone()


def masks(connection: Connection, references: tuple[int | None, int | None, int | None, int | None]) -> TupleRow | None:
	"""Le masquage de l'événement, de la séquence, de la banque et du sonore, puis leurs noms publics (événement,
	séquence, banque), comme la page publique les lit d'un passage."""
	event, sequence, bank, sound = references
	return connection.execute(
		"SELECT (SELECT hide_metadata FROM events WHERE id = %s), (SELECT hide_metadata FROM sequences WHERE id = %s),"
		" (SELECT hide_metadata FROM banks WHERE id = %s), (SELECT hide_metadata FROM sounds WHERE id = %s),"
		" (SELECT public_name FROM events WHERE id = %s), (SELECT public_name FROM sequences WHERE id = %s),"
		" (SELECT public_name FROM banks WHERE id = %s)",
		(event, sequence, bank, sound, event, sequence, bank),
	).fetchone()


def recent_events(connection: Connection) -> list[TupleRow]:
	"""L'événement de chacun des derniers passages, celui qui prête son nom sinon le sien, et son début, du plus récent
	au plus ancien."""
	return connection.execute(
		"SELECT COALESCE(lender_event_id, event_id), started_at FROM airplay ORDER BY started_at DESC, id DESC LIMIT %s",
		(RECENT_PLAYS,),
	).fetchall()


def ongoing_event(connection: Connection) -> TupleRow | None:
	"""L'événement du passage en cours, sans fin, s'il y en a un."""
	return connection.execute(
		"SELECT COALESCE(lender_event_id, event_id) FROM airplay WHERE ended_at IS NULL"
		" ORDER BY started_at DESC, id DESC LIMIT 1"
	).fetchone()

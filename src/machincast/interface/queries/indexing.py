"""Requête de l'avancement de l'indexation (https://github.com/dascritch/machincast/issues/442)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.maintenance_repository import Status

Connection = psycopg.Connection[TupleRow]

QUERY = """
WITH latest AS (
	SELECT max(logged_at) AS started_at FROM log WHERE kind = 'start' AND starts_with(message, %s || ' ')
),
directories AS (
	SELECT directory,
		bool_and((scanned_at IS NOT NULL) AND (scanned_at >= COALESCE((SELECT started_at FROM latest), '-infinity')))
			AS scanned
	FROM indexed_directories
	GROUP BY directory
)
SELECT
	(SELECT started_at FROM latest),
	(SELECT count(*) FROM directories),
	(SELECT count(*) FROM directories WHERE scanned),
	count(*),
	count(*) FILTER (WHERE (checked_at IS NOT NULL) AND (audited_at IS NULL)),
	count(*) FILTER (WHERE audited_at IS NOT NULL)
FROM sounds
WHERE type = 'file' AND deleted_at IS NULL
"""


def status(connection: Connection, executable: str) -> Status:
	"""Où en sont les indexations de ce programme ; dans une transaction."""
	(line,) = connection.execute(QUERY, (executable,)).fetchall()
	return Status(*line)

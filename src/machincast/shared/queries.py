"""Les requêtes SQL communes à plusieurs binaires, toutes ici (https://github.com/dascritch/machincast/issues/583) :
la grille, que lisent Machin player, l'interface et l'intranet (machincast.shared.grid), et le démarrage précédent d'un
binaire, que Machin player et Machin indexer vérifient (machincast.runs). Sans Qt ni GStreamer ; l'appelant ouvre la
transaction.
"""

from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


def sequence_name_taken(connection: Connection, name: str, identifier: int | None) -> bool:
	"""Une autre séquence, non supprimée, porte ce nom interne (https://github.com/dascritch/machincast/issues/775)."""
	taken = connection.execute(
		"SELECT 1 FROM sequences WHERE internal_name = %s AND id IS DISTINCT FROM %s AND deleted_at IS NULL",
		(name, identifier),
	).fetchone()
	return taken is not None


EVENT_COLUMNS = (
	"id, internal_name, priority::text, starts_at, ends_at, recurrence_days::text[], modified_at, deleted_at,"
	" ARRAY(SELECT s.day FROM event_skips s WHERE s.event_id = events.id), end_of_list::text,"
	" (properties ->> 'end_fallback_event')::bigint, (properties ->> 'stream_fallback_event')::bigint, properties"
)
"""Ce que la grille lit d'un événement (machincast.shared.grid_postgres), ses sessions sautées comprises. Une autre table
lue ici s'ajoute à machincast.player.queries.GRID_VERSION, qui dit à Machin player de relire la grille."""


COMING = (
	"(starts_at IS NULL OR recurrence_days <> '{}' OR COALESCE(ends_at, starts_at) > %s - interval '2 days'"
	" OR properties <> '{}' OR id::text IN (SELECT number #>> '{}' FROM events slots CROSS JOIN LATERAL"
	" jsonb_path_query(slots.properties, '$.** ? (@.type() == \"number\")') AS number WHERE slots.properties <> '{}'))"
)
"""Un événement qui compte encore dans le planning après cet instant : fini depuis deux jours, il ne joue plus, et n'arrête
plus un événement sans fin, qui dure un jour au plus (machincast.shared.grid.Planned.end). Ou qu'un plugin peut faire
jouer par un autre, qui le désigne par un nombre dans ses propriétés, comme l'émission d'un créneau en alternance ou la
source d'une rediffusion, et cet autre."""


def grid_events(connection: Connection, *, deleted_list: bool, since: datetime | None = None) -> list[TupleRow]:
	"""Les événements de la grille, sans les événements de secours ; les supprimés aussi, avec deleted_list. since laisse
	ceux qui ne comptent plus dans le planning après cet instant (COMING)."""
	conditions = ["priority <> 'fallback'"]
	values: list[object] = []
	if not deleted_list:
		conditions.append("deleted_at IS NULL")
	if since is not None:
		conditions.append(COMING)
		values.append(since)
	return connection.execute(
		f"SELECT {EVENT_COLUMNS} FROM events WHERE {' AND '.join(conditions)} ORDER BY id", values
	).fetchall()


def event(connection: Connection, identifier: int) -> list[TupleRow]:
	"""Un événement, quelle que soit sa priorité."""
	return connection.execute(f"SELECT {EVENT_COLUMNS} FROM events WHERE id = %s", (identifier,)).fetchall()


def previous_start(connection: Connection, program: str) -> TupleRow | None:
	"""Le démarrage précédent de ce binaire : son instant, son PID, et s'il a une fin
	(machincast_previous_start, SECURITY DEFINER, https://github.com/dascritch/machincast/issues/341)."""
	return connection.execute("SELECT started_at, pid, ended FROM machincast_previous_start(%s)", (program,)).fetchone()


# ─── Paramètres (https://github.com/dascritch/machincast/issues/123) ───

CIPHER = "cipher-algo=aes256"
"""L'algorithme de pgp_sym_encrypt pour les secrets des paramètres."""


def parameters(connection: Connection, scope: str, name: str | None, key: str | None) -> list[TupleRow]:
	"""Les paramètres d'une portée, ou l'un d'eux : son nom, ses réglages en clair, s'il a des secrets, ses secrets
	déchiffrés, ou None sans clé, et son dernier enregistrement. Une clé qui ne les déchiffre pas lève ExternalRoutineInvocationException."""
	return connection.execute(
		"SELECT name, public, secret IS NOT NULL,"
		" CASE WHEN %s::text IS NULL OR secret IS NULL THEN NULL ELSE pgp_sym_decrypt(secret, %s)::jsonb END,"
		" updated_at"
		" FROM parameters WHERE scope = %s AND (%s::text IS NULL OR name = %s) ORDER BY name",
		(key, key, scope, name, name),
	).fetchall()


SOUNDS_FORMAT_PARAMETER = ("public_title", "sounds")
"""La portée et le nom du paramètre qui garde le format général du titrage public
(https://github.com/dascritch/machincast/issues/170), que lisent Machin player, ses envois et l'interface."""
SOUNDS_FORMAT = (
	"(SELECT public ->> 'format' FROM parameters"
	f" WHERE scope = '{SOUNDS_FORMAT_PARAMETER[0]}' AND name = '{SOUNDS_FORMAT_PARAMETER[1]}')"
)
"""Ce format, dans une requête qui lit les noms publics de l'événement, de la séquence et de la banque ; il vient après
eux (machincast.shared.public_text)."""


def sounds_format(connection: Connection) -> str:
	"""Vide s'il n'y en a pas."""
	found = connection.execute(f"SELECT COALESCE({SOUNDS_FORMAT}, '')").fetchone()
	assert found is not None
	return str(found[0])


def kept_secrets(connection: Connection, scope: str, key: str | None) -> list[TupleRow]:
	"""Le nom de chaque paramètre de la portée qui a des secrets, et ses secrets, chaque valeur remplacée par vrai avant
	de quitter la base ; ceux d'un groupe, un à un. Une clé qui ne les déchiffre pas lève
	ExternalRoutineInvocationException."""
	return connection.execute(
		"SELECT parameters.name, kept.names FROM parameters CROSS JOIN LATERAL ("
		" SELECT jsonb_object_agg(one.key, CASE jsonb_typeof(one.value) WHEN 'object' THEN"
		" (SELECT COALESCE(jsonb_object_agg(part.key, true), '{}'::jsonb) FROM jsonb_each(one.value) AS part)"
		" ELSE 'true'::jsonb END) AS names"
		" FROM jsonb_each(pgp_sym_decrypt(parameters.secret, %s)::jsonb) AS one) AS kept"
		" WHERE parameters.scope = %s AND kept.names IS NOT NULL",
		(key, scope),
	).fetchall()


def seal(connection: Connection, text: str, key: str) -> TupleRow | None:
	"""Un secret chiffré par la clé, en texte ASCII (armor), pour une propriété JSON ou une colonne texte
	(machincast.shared.sealed)."""
	return connection.execute("SELECT armor(pgp_sym_encrypt(%s::text, %s, %s))", (text, key, CIPHER)).fetchone()


def unseal(connection: Connection, sealed: str, key: str) -> TupleRow | None:
	"""Le secret déchiffré ; une clé qui ne le déchiffre pas lève ExternalRoutineInvocationException."""
	return connection.execute("SELECT pgp_sym_decrypt(dearmor(%s), %s)", (sealed, key)).fetchone()


def save_parameter(
	connection: Connection, identity: tuple[str, str], public: str, secret: tuple[str | None, str] | None
) -> None:
	"""Écrit un paramètre, ses réglages en clair en JSON ; secret : ses secrets en JSON (None pour n'en avoir aucun),
	chiffrés par la clé, ou None pour garder ceux qui sont en base."""
	scope, name = identity
	if secret is None:
		connection.execute(
			"INSERT INTO parameters (scope, name, public) VALUES (%s, %s, %s::jsonb)"
			" ON CONFLICT (scope, name) DO UPDATE SET public = EXCLUDED.public, updated_at = clock_timestamp()",
			(scope, name, public),
		)
		return
	text, key = secret
	connection.execute(
		"INSERT INTO parameters (scope, name, public, secret) VALUES (%s, %s, %s::jsonb,"
		" CASE WHEN %s::text IS NULL THEN NULL ELSE pgp_sym_encrypt(%s::text, %s, %s) END)"
		" ON CONFLICT (scope, name) DO UPDATE SET public = EXCLUDED.public, secret = EXCLUDED.secret,"
		" updated_at = clock_timestamp()",
		(scope, name, public, text, text, key, CIPHER),
	)


def delete_parameter(connection: Connection, scope: str, name: str) -> None:
	connection.execute("DELETE FROM parameters WHERE scope = %s AND name = %s", (scope, name))


def parameter_dates(connection: Connection) -> list[TupleRow]:
	"""La portée, le nom et le dernier enregistrement de chaque paramètre."""
	return connection.execute("SELECT scope, name, updated_at FROM parameters").fetchall()


def touch_parameter(connection: Connection, scope: str, name: str) -> None:
	"""Le paramètre est à jour à cet instant : le fichier qui vient de s'écrire n'est pas plus récent que lui."""
	connection.execute(
		"UPDATE parameters SET updated_at = clock_timestamp() WHERE scope = %s AND name = %s", (scope, name)
	)

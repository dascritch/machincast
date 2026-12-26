"""Requêtes des actions groupées sur des sonores ou des banques (machincast.interface.groups,
https://github.com/dascritch/machincast/issues/583). Sans transaction : l'appelant l'ouvre.
"""

from datetime import datetime

import psycopg
from psycopg.rows import TupleRow

Connection = psycopg.Connection[TupleRow]


CAN_BE_ENABLED = "state IN ('scheduled', 'active', 'disabled', 'expired')"
"""Ce que l'interface peut activer : ni un sonore en aperçu, ni un sonore défectueux, que seul l'indexeur rend jouable
(https://github.com/dascritch/machincast/issues/1018)."""


def enable(connection: Connection, sounds: list[int]) -> list[TupleRow]:
	"""Active ceux de ces sonores qui peuvent l'être, et ne le sont pas déjà ; rend ceux qui changent."""
	return connection.execute(
		f"UPDATE sounds SET state = 'active' WHERE id = ANY(%s) AND {CAN_BE_ENABLED} AND state <> 'active' RETURNING id",
		(sounds,),
	).fetchall()


def disable(connection: Connection, sounds: list[int]) -> list[TupleRow]:
	"""Désactive ceux de ces sonores qui ne sont ni en aperçu, ni déjà désactivés ; rend ceux qui changent."""
	return connection.execute(
		"UPDATE sounds SET state = 'disabled' WHERE id = ANY(%s) AND state NOT IN ('preview', 'disabled') RETURNING id",
		(sounds,),
	).fetchall()


def defective(connection: Connection, sounds: list[int]) -> int:
	"""Combien de ces sonores l'indexeur a écartés."""
	((count,),) = connection.execute(
		"SELECT count(*) FROM sounds WHERE id = ANY(%s) AND state IN ('corrupt', 'unsupported', 'missing')", (sounds,)
	).fetchall()
	return int(str(count))


def ask_recheck(connection: Connection, sounds: list[int]) -> list[int]:
	"""Parmi ces sonores, à appeler avant de les activer, les fichiers désactivés ou expirés : l'indexeur n'a pas changé
	leur état pendant ce temps, même devenus défectueux. Leur audit est demandé, et le dernier oublié, pour que même un
	fichier inchangé soit relu, par cette interface ou par l'indexation suivante (https://github.com/dascritch/machincast/issues/1018)."""
	rows = connection.execute(
		"UPDATE sounds SET audit_requested = true, audited_at = NULL, audit_threshold = NULL"
		" WHERE id = ANY(%s) AND type = 'file' AND state IN ('disabled', 'expired') RETURNING id",
		(sounds,),
	).fetchall()
	return sorted(int(str(row[0])) for row in rows)


def later_among(connection: Connection, sounds: list[int], instant: datetime) -> list[int]:
	"""Parmi ces sonores à activer, sans ceux qui ne peuvent pas l'être, ceux dont la diffusion ne commence qu'après cet instant,
	s'ils sont au milieu d'autres (https://github.com/dascritch/machincast/issues/962) ; aucun sinon."""
	(line,) = connection.execute(
		"WITH enabled AS (SELECT id, COALESCE(broadcast_start > %s, false) AS later FROM sounds"
		f" WHERE id = ANY(%s) AND {CAN_BE_ENABLED})"
		" SELECT ARRAY(SELECT id FROM enabled WHERE later AND EXISTS (SELECT 1 FROM enabled WHERE NOT later) ORDER BY id)",
		(instant, sounds),
	).fetchall()
	return list(line[0])


KEEP_BEFORE_ENABLING = (
	"properties = properties || jsonb_build_object('before_enabling',"
	" jsonb_build_object('at', instant, 'state', state, 'broadcast_start', broadcast_start))"
)
"""« Activer maintenant » garde dans les propriétés d'un sonore qu'il change ce qu'il était, et l'instant de l'action,
pour undo_enabling (https://github.com/dascritch/machincast/issues/962)."""


def start_now(connection: Connection, sounds: list[int], instant: datetime) -> None:
	"""La diffusion de ces sonores à activer, si elle devait commencer plus tard, commence à cet instant."""
	connection.execute(
		f"UPDATE sounds SET {KEEP_BEFORE_ENABLING},"
		" broadcast_start = CASE WHEN broadcast_start > instant THEN instant ELSE broadcast_start END"
		" FROM (SELECT %s::timestamptz AS instant) AS action"
		f" WHERE id = ANY(%s) AND {CAN_BE_ENABLED} AND (state <> 'active' OR broadcast_start > instant)",
		(instant, sounds),
	)


def start_later(connection: Connection, sounds: list[int], instant: datetime) -> None:
	"""Ces sonores à activer attendent leur date de début, programmés jusqu'à elle ; actifs si, depuis que la question a
	été posée, elle est venue ou a été retirée."""
	connection.execute(
		f"UPDATE sounds SET {KEEP_BEFORE_ENABLING},"
		" state = CASE WHEN broadcast_start > instant THEN 'scheduled'::sound_state ELSE 'active' END"
		" FROM (SELECT %s::timestamptz AS instant) AS action"
		f" WHERE id = ANY(%s) AND {CAN_BE_ENABLED} AND state <> 'scheduled'",
		(instant, sounds),
	)


def enabling(connection: Connection, sound: int) -> TupleRow | None:
	"""L'instant où « Activer maintenant » a changé ce sonore, et ceux changés à cet instant, lui compris, qui sont
	toujours actifs ou programmés ; None s'il ne l'a pas été ainsi, ou n'est plus ni l'un ni l'autre."""
	return connection.execute(
		"SELECT (c.properties #>> '{before_enabling,at}')::timestamptz, array_agg(s.id ORDER BY s.id)"
		" FROM sounds c JOIN sounds s"
		" ON s.properties #> '{before_enabling,at}' = c.properties #> '{before_enabling,at}'"
		" WHERE c.id = %s AND c.properties ? 'before_enabling' AND c.state IN ('active', 'scheduled')"
		" AND s.state IN ('active', 'scheduled') AND s.deleted_at IS NULL GROUP BY 1",
		(sound,),
	).fetchone()


def undo_enabling(connection: Connection, sounds: list[int]) -> list[TupleRow]:
	"""Ces sonores retrouvent l'état et la date de début qu'ils avaient avant « Activer maintenant » ; rend ceux qui
	changent."""
	return connection.execute(
		"UPDATE sounds SET state = (properties #>> '{before_enabling,state}')::sound_state,"
		" broadcast_start = (properties #>> '{before_enabling,broadcast_start}')::timestamptz,"
		" properties = properties - 'before_enabling'"
		" WHERE id = ANY(%s) AND state IN ('active', 'scheduled') AND properties ? 'before_enabling' RETURNING id",
		(sounds,),
	).fetchall()


def bank_sounds_locked(connection: Connection, bank: int) -> list[TupleRow]:
	"""Les sonores de la banque, verrouillés jusqu'à la fin de la transaction."""
	return connection.execute("SELECT sound_id FROM bank_sounds WHERE bank_id = %s FOR UPDATE", (bank,)).fetchall()


def last_position(connection: Connection, bank: int) -> int:
	line = connection.execute(
		"SELECT COALESCE(MAX(position), 0) FROM bank_sounds WHERE bank_id = %s", (bank,)
	).fetchone()
	assert line is not None
	return int(str(line[0]))


def remove_from_banks(connection: Connection, sounds: list[int], banks: list[int]) -> list[TupleRow]:
	"""Retire les sonores des banques ; rend chaque retrait, sonore et banque."""
	return connection.execute(
		"DELETE FROM bank_sounds WHERE sound_id = ANY(%s::bigint[]) AND bank_id = ANY(%s) RETURNING sound_id, bank_id",
		(sounds, banks),
	).fetchall()


def tighten(connection: Connection, banks: list[int]) -> None:
	"""Les positions restantes des banques se resserrent, celles qui sont déjà bonnes laissées telles quelles ; leur
	unicité n'est vérifiée qu'en fin de transaction."""
	connection.execute(
		"UPDATE bank_sounds bs SET position = r.rang FROM ("
		" SELECT bank_id, sound_id, row_number() OVER (PARTITION BY bank_id ORDER BY position) AS rang"
		" FROM bank_sounds WHERE bank_id = ANY(%s)) r"
		" WHERE bs.bank_id = r.bank_id AND bs.sound_id = r.sound_id AND bs.position <> r.rang",
		(banks,),
	)


def ask_audit(connection: Connection, sounds: list[int]) -> list[TupleRow]:
	"""Demande l'audit complet des fichiers parmi ces sonores ; rend ceux qui sont marqués."""
	return connection.execute(
		"UPDATE sounds SET audit_requested = true WHERE id = ANY(%s) AND type = 'file' RETURNING id", (sounds,)
	).fetchall()


def ask_bank_audit(connection: Connection, banks: list[int]) -> list[TupleRow]:
	"""Demande l'audit complet des fichiers de ces banques ; rend ceux qui sont marqués."""
	return connection.execute(
		"UPDATE sounds SET audit_requested = true WHERE type = 'file'"
		" AND id IN (SELECT sound_id FROM bank_sounds WHERE bank_id = ANY(%s)) RETURNING id",
		(banks,),
	).fetchall()


def hide(connection: Connection, banks: list[int], *, value: bool | None) -> list[TupleRow]:
	"""Le masquage de l'artiste et du titre de ces banques ; rend celles qui changent."""
	return connection.execute(
		"UPDATE banks SET hide_metadata = %s WHERE id = ANY(%s) RETURNING id", (value, banks)
	).fetchall()


def sound_banks(connection: Connection, sounds: list[int]) -> list[TupleRow]:
	"""Les banques où figure l'un des sonores, par nom."""
	return connection.execute(
		"SELECT b.id FROM banks b WHERE b.id IN (SELECT bank_id FROM bank_sounds WHERE sound_id = ANY(%s::bigint[]))"
		" ORDER BY b.internal_name, b.id",
		(sounds,),
	).fetchall()


def bank_names(connection: Connection, banks: list[int]) -> list[TupleRow]:
	return connection.execute("SELECT id, internal_name FROM banks WHERE id = ANY(%s)", (banks,)).fetchall()

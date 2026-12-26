"""Adaptateur PostgreSQL du port du cartouchier (https://github.com/dascritch/machincast/issues/912) : les boutons d'un
compte, lus au rôle machincast_webserver pour la page et l'API, réglés au rôle machincast_interface."""

from typing import Any

import psycopg

from machincast_cartwall.buttons import Button, Fields

Connection = psycopg.Connection[Any]

_BUTTONS = """
SELECT b.id, b.label, b.colour, b.action, t.id, b.blank, t.name, t.deleted_at IS NOT NULL,
	EXISTS (SELECT 1 FROM banks k WHERE k.id = b.bank_id AND k.no_repeat AND k.id = (
		SELECT a.bank_id FROM airplay a ORDER BY a.id DESC LIMIT 1
	))
FROM cartwall__buttons b
JOIN api_users u ON u.id = b.api_user_id
LEFT JOIN targets t ON (t.kind, t.id) IN (
	('sequence', b.sequence_id), ('bank', b.bank_id), ('event', b.event_id), ('feed', b.feed_id)
)
"""
_TARGETS = "SELECT id, name FROM targets WHERE kind = %s AND deleted_at IS NULL ORDER BY name"
_FALLBACKS = (
	"SELECT id, internal_name FROM events WHERE priority = 'fallback' AND deleted_at IS NULL ORDER BY internal_name"
)


class PostgresButtons:
	"""Le dépôt sur une connexion ouverte, dans la transaction de celui qui l'ouvre."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def accounts(self) -> list[tuple[int, str]]:
		return self._connection.execute("SELECT id, name FROM api_users ORDER BY name").fetchall()

	def targets(self, kind: str) -> list[tuple[int, str]]:
		if kind == "fallback":
			return self._connection.execute(_FALLBACKS).fetchall()
		return self._connection.execute(_TARGETS, (kind,)).fetchall()

	def buttons_of(self, user: str) -> list[Button]:
		return self._buttons("WHERE u.name = %s", user)

	def buttons_of_account(self, account: int) -> list[Button]:
		return self._buttons("WHERE u.id = %s", account)

	def _buttons(self, condition: str, value: object) -> list[Button]:
		lines = self._connection.execute(_BUTTONS + condition + " ORDER BY b.position", (value,)).fetchall()
		return [Button(*line) for line in lines]

	def add(self, account: int, fields: Fields) -> int:
		line = self._connection.execute(
			"INSERT INTO cartwall__buttons (api_user_id, position, label, colour, action, sequence_id, bank_id, event_id,"
			" feed_id, blank) SELECT %(account)s, COALESCE(max(position), 0) + 1, %(label)s, %(colour)s, %(action)s,"
			" %(sequence_id)s, %(bank_id)s, %(event_id)s, %(feed_id)s, %(blank)s FROM cartwall__buttons"
			" WHERE api_user_id = %(account)s RETURNING id",
			{**_columns(fields), "account": account},
		).fetchone()
		assert line is not None
		return int(line[0])

	def replace(self, button: int, fields: Fields) -> None:
		self._connection.execute(
			"UPDATE cartwall__buttons SET label = %(label)s, colour = %(colour)s, action = %(action)s,"
			" sequence_id = %(sequence_id)s, bank_id = %(bank_id)s, event_id = %(event_id)s, feed_id = %(feed_id)s,"
			" blank = %(blank)s WHERE id = %(button)s",
			{**_columns(fields), "button": button},
		)

	def remove(self, button: int) -> None:
		self._connection.execute("SET CONSTRAINTS cartwall__buttons_position DEFERRED")
		line = self._connection.execute(
			"DELETE FROM cartwall__buttons WHERE id = %s RETURNING api_user_id, position", (button,)
		).fetchone()
		if line is not None:
			self._connection.execute(
				"UPDATE cartwall__buttons SET position = position - 1 WHERE api_user_id = %s AND position > %s", line
			)

	def move(self, button: int, offset: int) -> None:
		self._connection.execute("SET CONSTRAINTS cartwall__buttons_position DEFERRED")
		self._connection.execute(
			"UPDATE cartwall__buttons AS b SET position = CASE WHEN b.id = m.id THEN m.position + %(offset)s"
			" ELSE m.position END FROM cartwall__buttons AS m WHERE m.id = %(button)s AND b.api_user_id = m.api_user_id"
			" AND b.position IN (m.position, m.position + %(offset)s)"
			" AND EXISTS (SELECT 1 FROM cartwall__buttons o WHERE o.api_user_id = m.api_user_id"
			" AND o.position = m.position + %(offset)s)",
			{"button": button, "offset": offset},
		)


def _columns(fields: Fields) -> dict[str, object]:
	columns: dict[str, object] = {
		"label": fields.label,
		"colour": fields.colour,
		"action": fields.action,
		"sequence_id": None,
		"bank_id": None,
		"event_id": None,
		"feed_id": None,
		"blank": fields.blank,
	}
	column = {
		"insert_sequence": "sequence_id",
		"insert_bank": "bank_id",
		"cut_by_fallback": "event_id",
		"cut_by_feed": "feed_id",
	}.get(fields.action)
	if column is not None:
		columns[column] = fields.target
	return columns

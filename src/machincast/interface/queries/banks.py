"""Requêtes des banques et de leurs sonores, pour la fiche d'une banque (https://github.com/dascritch/machincast/issues/442)."""

from dataclasses import astuple
from pathlib import Path

import psycopg
from psycopg.rows import TupleRow, args_row, scalar_row

from machincast.interface.bank_sounds_repository import BankPage, BankSound
from machincast.interface.banks_repository import StoredBank
from machincast.interface.maintenance_repository import IndexedDirectory
from machincast.shared.crossfade_peak import ENTRY_RULE_KEY, OUTPUT_RULE_KEY

Connection = psycopg.Connection[TupleRow]

SOUND = "s.id, s.artist, s.title, s.duration, s.location, s.address, s.state::text"
FETCHED_SOUNDS = f"SELECT {SOUND} FROM located_sounds s"
PAGE = (
	f"SELECT {SOUND}, bs.position FROM bank_sounds bs JOIN located_sounds s ON s.id = bs.sound_id"
	" WHERE bs.bank_id = %s AND bs.position > %s ORDER BY bs.position LIMIT %s::int + 1"
)
"""Les sonores de la banque qui suivent une position, dans l'ordre de la banque, au plus un nombre, et un de plus, qui dit
qu'il en reste : la fiche les lit par pages (https://github.com/dascritch/machincast/issues/383)."""
TAIL_STATES = (
	"SELECT s.state::text, count(*) FROM bank_sounds bs JOIN sounds s ON s.id = bs.sound_id"
	" WHERE bs.bank_id = %s AND bs.position > %s GROUP BY 1"
)
"""Les états des sonores de la banque qui ne sont pas encore lus, et leur nombre, pour l'avertissement de la fiche."""
FADE_RULES = f"jsonb_strip_nulls(jsonb_build_object('{ENTRY_RULE_KEY}', %s::text, '{OUTPUT_RULE_KEY}', %s::text))"
"""Les règles d'une banque pour son fade-in et son fade-out près d'une crête, dans sa colonne properties
(https://github.com/dascritch/machincast/issues/823) ; une règle absente n'y est pas."""


def all_directories(connection: Connection) -> list[IndexedDirectory]:
	"""Chaque répertoire indexé par une banque non supprimée, avec le nom de la banque, par répertoire
	(https://github.com/dascritch/machincast/issues/533)."""
	lines = connection.execute("SELECT directory, bank FROM indexed_directories ORDER BY directory, lower(bank)")
	return [IndexedDirectory(Path(directory), bank) for directory, bank in lines.fetchall()]


def read_bank(connection: Connection, bank: int) -> StoredBank | None:
	"""Les colonnes suivent l'ordre des champs de StoredBank."""
	rows = connection.cursor(row_factory=args_row(StoredBank))
	return rows.execute(
		"SELECT b.internal_name, b.public_name, b.mode::text, b.hide_metadata, b.no_repeat,"
		" b.crossfade_start_rule::text, b.crossfade_start, b.crossfade_end_rule::text, b.crossfade_end,"
		" b.min_duration, b.max_duration, b.silence_detection, b.properties ->> %s, b.properties ->> %s,"
		" ARRAY(SELECT d.directory FROM bank_directories d WHERE d.bank_id = b.id) FROM banks b WHERE b.id = %s",
		(ENTRY_RULE_KEY, OUTPUT_RULE_KEY, bank),
	).fetchone()


def page(connection: Connection, bank: int, after: int, limit: int | None) -> BankPage:
	"""Les sonores de la banque après cette position, au plus limit, et les états de ceux qui restent."""
	lines = connection.execute(PAGE, (bank, after, limit)).fetchall()
	sounds = [BankSound(*line) for *line, _position in lines[:limit]]
	if len(lines) == len(sounds):
		return BankPage(sounds)
	last = lines[len(sounds) - 1][-1]
	return BankPage(sounds, last, dict(connection.execute(TAIL_STATES, (bank, last)).fetchall()))


def name_taken(connection: Connection, name: str, identifier: int | None) -> bool:
	"""Une autre banque, non supprimée, porte ce nom interne."""
	taken = connection.execute(
		"SELECT 1 FROM banks WHERE internal_name = %s AND id IS DISTINCT FROM %s AND deleted_at IS NULL",
		(name, identifier),
	).fetchone()
	return taken is not None


def insert(connection: Connection, bank: StoredBank) -> int:
	"""L'identifiant de la nouvelle banque, sans ses répertoires ; les valeurs suivent l'ordre des champs de StoredBank."""
	created = connection.execute(
		"INSERT INTO banks (internal_name, public_name, mode, hide_metadata, no_repeat,"
		" crossfade_start_rule, crossfade_start, crossfade_end_rule, crossfade_end, min_duration, max_duration,"
		" silence_detection, properties)"
		f" VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, {FADE_RULES}) RETURNING id",
		astuple(bank)[:-1],
	).fetchone()
	assert created is not None
	return int(str(created[0]))


def update(connection: Connection, identifier: int, bank: StoredBank) -> None:
	"""La banque, sans ses répertoires ; ses autres propriétés sont gardées."""
	connection.execute(
		"UPDATE banks SET internal_name = %s, public_name = %s, mode = %s, hide_metadata = %s,"
		" no_repeat = %s, crossfade_start_rule = %s, crossfade_start = %s, crossfade_end_rule = %s,"
		" crossfade_end = %s, min_duration = %s, max_duration = %s, silence_detection = %s,"
		f" properties = (properties - '{ENTRY_RULE_KEY}' - '{OUTPUT_RULE_KEY}') || {FADE_RULES} WHERE id = %s",
		(*astuple(bank)[:-1], identifier),
	)


def replace_directories(connection: Connection, bank: int, directories: list[str]) -> None:
	connection.execute("DELETE FROM bank_directories WHERE bank_id = %s", (bank,))
	connection.execute(
		"INSERT INTO bank_directories (bank_id, directory) SELECT %s, unnest(%s::text[])", (bank, directories)
	)


def locked_sounds(connection: Connection, bank: int) -> list[int]:
	"""Les sonores de la banque, dans son ordre, verrouillés pour la réécriture de la liste."""
	rows = connection.cursor(row_factory=scalar_row)
	return rows.execute(
		"SELECT sound_id FROM bank_sounds WHERE bank_id = %s ORDER BY position FOR UPDATE", (bank,)
	).fetchall()


def existing_sounds(connection: Connection, sounds: list[int]) -> set[int]:
	"""Ceux de ces sonores qui sont en base."""
	rows = connection.cursor(row_factory=scalar_row)
	return set(rows.execute("SELECT id FROM sounds WHERE id = ANY(%s)", (sounds,)))


def keep_sounds(connection: Connection, bank: int, sounds: list[int]) -> None:
	"""La banque ne garde que ces sonores."""
	connection.execute(
		"DELETE FROM bank_sounds WHERE bank_id = %s AND NOT sound_id = ANY(%s::bigint[])", (bank, sounds)
	)


def place_sounds(connection: Connection, bank: int, sounds: list[int], after: int) -> None:
	"""Ces sonores prennent, dans leur ordre, les positions qui suivent celle-ci : ajoutés à la banque s'ils n'y sont pas,
	déplacés sinon. Un sonore déjà à sa place n'est pas réécrit (https://github.com/dascritch/machincast/issues/780)."""
	connection.execute(
		"INSERT INTO bank_sounds AS b (bank_id, sound_id, position)"
		" SELECT %s, placed.sound, %s + placed.rank"
		" FROM unnest(%s::bigint[]) WITH ORDINALITY AS placed (sound, rank)"
		" ON CONFLICT (bank_id, sound_id) DO UPDATE SET position = EXCLUDED.position"
		" WHERE b.position <> EXCLUDED.position",
		(bank, after, sounds),
	)


def sounds_by_location(connection: Connection, files: list[str]) -> list[BankSound]:
	rows = connection.cursor(row_factory=args_row(BankSound))
	return rows.execute(f"{FETCHED_SOUNDS} WHERE s.location = ANY(%s)", (files,)).fetchall()


def sounds_by_identifier(connection: Connection, sounds: list[int]) -> list[BankSound]:
	rows = connection.cursor(row_factory=args_row(BankSound))
	return rows.execute(f"{FETCHED_SOUNDS} WHERE s.id = ANY(%s)", (sounds,)).fetchall()

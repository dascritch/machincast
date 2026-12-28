"""Requêtes des banques et de leurs sonores, pour la fiche d'une banque (https://github.com/dascritch/machincast/issues/442)."""

from pathlib import Path

import psycopg
from psycopg.rows import TupleRow
from psycopg.types.json import Jsonb

from machincast.interface.maintenance_repository import IndexedDirectory
from machincast.shared.crossfade_peak import ENTRY_RULE_KEY, OUTPUT_RULE_KEY

Connection = psycopg.Connection[TupleRow]

SOUND = "s.id, s.artist, s.title, s.duration, s.location, s.address, s.state::text"
FETCHED_SOUNDS = f"SELECT {SOUND} FROM located_sounds s"
PAGE = (
	f"SELECT {SOUND}, bs.position FROM bank_sounds bs JOIN located_sounds s ON s.id = bs.sound_id"
	" WHERE bs.bank_id = %s AND bs.position > %s ORDER BY bs.position LIMIT %s"
)
"""Les sonores de la banque qui suivent une position, dans l'ordre de la banque, au plus un nombre : la fiche les lit
par pages (https://github.com/dascritch/machincast/issues/383)."""
TAIL_STATES = (
	"SELECT s.state::text, count(*) FROM bank_sounds bs JOIN sounds s ON s.id = bs.sound_id"
	" WHERE bs.bank_id = %s AND bs.position > %s GROUP BY 1"
)
"""Les états des sonores de la banque qui ne sont pas encore lus, et leur nombre, pour l'avertissement de la fiche."""


def all_directories(connection: Connection) -> list[IndexedDirectory]:
	"""Chaque répertoire indexé par une banque non supprimée, avec le nom de la banque, par répertoire
	(https://github.com/dascritch/machincast/issues/533)."""
	lines = connection.execute("SELECT directory, bank FROM indexed_directories ORDER BY directory, lower(bank)")
	return [IndexedDirectory(Path(directory), bank) for directory, bank in lines.fetchall()]


def read_bank(connection: Connection, bank: int) -> TupleRow | None:
	"""Les champs de la banque, dans l'ordre de la fiche ; None si elle est absente."""
	return connection.execute(
		"SELECT internal_name, public_name, mode::text, hide_metadata, no_repeat,"
		" crossfade_start_rule::text, crossfade_start, crossfade_end_rule::text, crossfade_end,"
		" min_duration, max_duration, silence_detection FROM banks WHERE id = %s",
		(bank,),
	).fetchone()


def fade_rules(connection: Connection, bank: int) -> tuple[str | None, str | None]:
	"""Les règles de la banque pour son fade-in et son fade-out près d'une crête
	(https://github.com/dascritch/machincast/issues/823), dans sa colonne properties ; None : sans règle."""
	line = connection.execute(
		"SELECT properties ->> %s, properties ->> %s FROM banks WHERE id = %s", (ENTRY_RULE_KEY, OUTPUT_RULE_KEY, bank)
	).fetchone()
	if line is None:
		return None, None
	return line[0], line[1]


def write_fade_rules(connection: Connection, bank: int, entry: str | None, output: str | None) -> None:
	"""Écrit les règles de la banque, ou en retire la clé d'une règle sans valeur ; ses autres propriétés sont gardées."""
	given = {key: rule for key, rule in ((ENTRY_RULE_KEY, entry), (OUTPUT_RULE_KEY, output)) if rule is not None}
	connection.execute(
		"UPDATE banks SET properties = (properties - %s::text[]) || %s::jsonb WHERE id = %s",
		([ENTRY_RULE_KEY, OUTPUT_RULE_KEY], Jsonb(given), bank),
	)


def directories(connection: Connection, bank: int) -> list[str]:
	"""Les répertoires indexés de la banque."""
	found = []
	for (directory,) in connection.execute("SELECT directory FROM bank_directories WHERE bank_id = %s", (bank,)):
		found.append(str(directory))
	return found


def page(connection: Connection, bank: int, after: int, limit: int | None) -> list[TupleRow]:
	"""Les sonores de la banque après cette position, au plus limit ; la dernière colonne est leur position."""
	return connection.execute(PAGE, (bank, after, limit)).fetchall()


def tail_states(connection: Connection, bank: int, after: int) -> dict[str, int]:
	"""Les états des sonores qui restent après cette position, et leur nombre."""
	counts = {}
	for state, count in connection.execute(TAIL_STATES, (bank, after)):
		counts[str(state)] = int(str(count))
	return counts


def name_taken(connection: Connection, name: str, identifier: int | None) -> bool:
	"""Une autre banque, non supprimée, porte ce nom interne."""
	taken = connection.execute(
		"SELECT 1 FROM banks WHERE internal_name = %s AND id IS DISTINCT FROM %s AND deleted_at IS NULL",
		(name, identifier),
	).fetchone()
	return taken is not None


def insert(connection: Connection, values: list[object]) -> int:
	"""Crée la banque de ces douze valeurs, dans l'ordre de la fiche ; son identifiant."""
	created = connection.execute(
		"INSERT INTO banks (internal_name, public_name, mode, hide_metadata, no_repeat,"
		" crossfade_start_rule, crossfade_start, crossfade_end_rule, crossfade_end, min_duration, max_duration,"
		" silence_detection) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s) RETURNING id",
		values,
	).fetchone()
	assert created is not None
	return int(str(created[0]))


def update(connection: Connection, identifier: int, values: list[object]) -> None:
	connection.execute(
		"UPDATE banks SET internal_name = %s, public_name = %s, mode = %s, hide_metadata = %s,"
		" no_repeat = %s, crossfade_start_rule = %s, crossfade_start = %s, crossfade_end_rule = %s,"
		" crossfade_end = %s, min_duration = %s, max_duration = %s, silence_detection = %s WHERE id = %s",
		(*values, identifier),
	)


def replace_directories(connection: Connection, bank: int, directories: list[str]) -> None:
	connection.execute("DELETE FROM bank_directories WHERE bank_id = %s", (bank,))
	connection.execute(
		"INSERT INTO bank_directories (bank_id, directory) SELECT %s, unnest(%s::text[])", (bank, directories)
	)


def locked_sounds(connection: Connection, bank: int) -> list[int]:
	"""Les sonores de la banque, dans son ordre, verrouillés pour la réécriture de la liste."""
	lines = connection.execute(
		"SELECT sound_id FROM bank_sounds WHERE bank_id = %s ORDER BY position FOR UPDATE", (bank,)
	).fetchall()
	return [int(str(sound)) for (sound,) in lines]


def existing_sounds(connection: Connection, sounds: list[int]) -> set[int]:
	"""Ceux de ces sonores qui sont en base."""
	lines = connection.execute("SELECT id FROM sounds WHERE id = ANY(%s)", (sounds,)).fetchall()
	return {int(str(sound)) for (sound,) in lines}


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


def sounds_by_location(connection: Connection, files: list[str]) -> list[TupleRow]:
	return connection.execute(f"{FETCHED_SOUNDS} WHERE s.location = ANY(%s)", (files,)).fetchall()


def sounds_by_identifier(connection: Connection, sounds: list[int]) -> list[TupleRow]:
	return connection.execute(f"{FETCHED_SOUNDS} WHERE s.id = ANY(%s)", (sounds,)).fetchall()

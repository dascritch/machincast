"""Ce que Machin prepare crée en base (https://github.com/dascritch/machincast/issues/372).

Les banques du scénario, chacune sur le répertoire que l'installateur a choisi, et le fil musical, permanent, qui les
enchaîne dans l'ordre du scénario. Les répertoires ne sont que notés : aucun fichier n'y est lu, ni touché.
"""

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import _
from machincast.interface.queries import banks as bank_queries
from machincast.interface.queries import events as event_queries
from machincast.interface.queries import suggestions as queries
from machincast.prepare.scenarios import Scenario


def create(connection: psycopg.Connection[TupleRow], scenario: Scenario, directories: tuple[str, ...]) -> None:
	"""Crée les banques du scénario, une par répertoire, puis le fil musical qui les enchaîne."""
	with connection.transaction():
		identifiers = {}
		for bank, directory in zip(scenario.banks, directories, strict=True):
			identifier = queries.insert_bank(
				connection,
				_(bank.name),
				"random",
				no_repeat=bank.no_repeat,
				max_duration=None,
				rule="sound",
				created_for=bank.name,
			)
			bank_queries.replace_directories(connection, identifier, [directory])
			identifiers[bank.name] = identifier
		thread = event_queries.insert_background_programming(connection, _(scenario.thread_name), scenario.thread_name)
		for position, name in enumerate(scenario.thread, 1):
			queries.add_bank_item(connection, thread, position, identifiers[name])

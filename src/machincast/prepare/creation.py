"""Ce que Machin prepare crée en base (https://github.com/dascritch/machincast/issues/372).

Les banques du scénario, avec leurs réglages, chacune sur le répertoire que l'installateur a choisi quand elle en
demande un, et le fil musical, permanent, qui les enchaîne dans l'ordre du scénario ; puis, si l'installateur le
choisit, le fil de nuit, et le station ID régulier. Les répertoires ne sont que notés : aucun fichier n'y est lu, ni
touché.
"""

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import _
from machincast.prepare import queries
from machincast.prepare.choices import Choices
from machincast.prepare.scenarios import NIGHT, NIGHT_BANK, NIGHT_THREAD, STATION_ID


def create(connection: psycopg.Connection[TupleRow], chosen: Choices) -> None:
	"""Crée les banques du scénario et leur fil musical, puis le fil de nuit s'il est choisi."""
	scenario = chosen.scenario
	directories = dict(zip(scenario.asked(chosen.options), chosen.directories, strict=True))
	station_id = STATION_ID in chosen.options
	with connection.transaction():
		identifiers = {}
		for bank in scenario.banks_for(chosen.options):
			identifiers[bank.name] = queries.insert_bank(connection, _(bank.name), bank)
			if bank in directories:
				queries.add_directory(connection, identifiers[bank.name], directories[bank])
		thread = queries.insert_background_programming(
			connection, _(scenario.thread_name), scenario.thread_name, station_id=station_id
		)
		for position, name in enumerate(scenario.thread, 1):
			queries.add_bank_item(connection, thread, position, identifiers[name])
		if NIGHT in chosen.options:
			night = queries.insert_night(connection, _(NIGHT_THREAD), NIGHT_THREAD, station_id=station_id)
			queries.add_bank_item(connection, night, 1, identifiers[NIGHT_BANK.name])

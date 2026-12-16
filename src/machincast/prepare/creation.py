"""Ce que Machin prepare crée en base (https://github.com/dascritch/machincast/issues/372).

Les banques du scénario, avec leurs réglages, chacune sur le répertoire que l'installateur a choisi quand elle en
demande un ; ses événements, avec leurs éléments dans l'ordre (une banque, ou le stream d'un feed à l'adresse donnée),
et le secours des streams perdus ; puis, si l'installateur le choisit, le fil de nuit. Le station ID régulier se pose
sur les événements qui le demandent, quand le plugin est activé. Les répertoires ne sont que notés : aucun fichier n'y
est lu, ni touché.
"""

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import _
from machincast.prepare import queries
from machincast.prepare.choices import Choices, selected
from machincast.prepare.scenarios import NIGHT, NIGHT_BANK, NIGHT_THREAD, TIMELY_STATION_ID, Event, Feed

Connection = psycopg.Connection[TupleRow]


def _banks(connection: Connection, chosen: Choices) -> dict[str, int]:
	"""Crée les banques, chacune sur son répertoire si elle en demande un ; leurs identifiants, par nom."""
	scenario = chosen.scenario
	directories = dict(zip(scenario.asked(chosen.options), chosen.directories, strict=True))
	identifiers = {}
	for bank in scenario.banks_for(chosen.options):
		identifiers[bank.name] = queries.insert_bank(connection, _(bank.name), bank)
		if bank in directories:
			queries.add_directory(connection, identifiers[bank.name], directories[bank])
	return identifiers


def _event(
	connection: Connection, event: Event, banks: dict[str, int], addresses: dict[str, str], *, station_id: bool
) -> int:
	"""Crée l'événement et ses éléments ; son identifiant."""
	identifier = queries.insert_event(
		connection, _(event.name), event.priority, event.name, station_id=station_id and event.station_id
	)
	for position, item in enumerate(event.items, 1):
		if isinstance(item, Feed):
			queries.add_stream(connection, identifier, position, _(item.name), addresses[item.name])
		else:
			queries.add_bank_item(connection, identifier, position, banks[item])
	return identifier


def create(connection: Connection, chosen: Choices) -> None:
	"""Crée les banques, les événements du scénario et leurs secours, puis le fil de nuit s'il est choisi."""
	scenario = chosen.scenario
	addresses = {feed.name: url for feed, url in zip(scenario.feeds(), chosen.feeds, strict=True)}
	station_id = TIMELY_STATION_ID in selected(chosen)
	with connection.transaction():
		banks = _banks(connection, chosen)
		events = {}
		for event in scenario.events:
			events[event.name] = _event(connection, event, banks, addresses, station_id=station_id)
		for event in scenario.events:
			if event.fallback is not None:
				queries.set_stream_fallback(connection, events[event.name], events[event.fallback])
		if NIGHT in chosen.options:
			night = queries.insert_night(connection, _(NIGHT_THREAD), NIGHT_THREAD, station_id=station_id)
			queries.add_bank_item(connection, night, 1, banks[NIGHT_BANK.name])

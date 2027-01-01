"""Les ports de la fiche d'un événement, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159). À part de machincast.interface.events_postgres : ceux de toute fiche
importent Qt."""

from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.event_ports import EventPorts
from machincast.interface.event_sessions_postgres import PostgresEventSessions
from machincast.interface.events_postgres import PostgresEvents
from machincast.interface.items_postgres import list_ports
from machincast.interface.public_format_postgres import PostgresPublicFormat
from machincast.shared.grid_repository import GridRepository


def event_ports(connection: Connection, grid: GridRepository) -> EventPorts:
	return EventPorts(
		card_ports(connection, "event"),
		PostgresEvents(connection),
		list_ports(connection, "event"),
		PostgresEventSessions(connection),
		grid,
		PostgresPublicFormat(connection),
	)

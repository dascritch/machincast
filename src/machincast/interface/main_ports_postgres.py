"""Tous les ports de la fenêtre principale, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159) : le seul endroit qui les construit. Importe Qt."""

from functools import partial
from pathlib import Path

from machincast.clock import Clock
from machincast.interface import lists, lists_postgres, search_postgres
from machincast.interface.account_sessions_postgres import PostgresAccountSessions
from machincast.interface.accounts_postgres import PostgresAccounts
from machincast.interface.authenticators_postgres import PostgresAuthenticators
from machincast.interface.background_postgres import PostgresBackground
from machincast.interface.bank_ports_postgres import bank_ports
from machincast.interface.calendar_postgres import calendar_ports
from machincast.interface.card_ports_postgres import Connection
from machincast.interface.choice_postgres import choosing
from machincast.interface.cuts_postgres import PostgresCuts
from machincast.interface.database_link_postgres import PostgresDatabaseLink
from machincast.interface.event_ports_postgres import event_ports
from machincast.interface.feed_ports_postgres import feed_ports
from machincast.interface.fine_settings_postgres import PostgresFineSettings
from machincast.interface.grid_check_postgres import PostgresGridCheck
from machincast.interface.group_ports_postgres import group_ports
from machincast.interface.incidents_postgres import PostgresIncidents
from machincast.interface.input_feeds_postgres import PostgresInputFeeds
from machincast.interface.insertions_postgres import PostgresInsertions
from machincast.interface.kinds_postgres import PostgresKinds
from machincast.interface.main_ports import ActionsPorts, CardsPorts, MainPorts, TabsPorts, WindowsPorts
from machincast.interface.maintenance_postgres import PostgresMaintenance
from machincast.interface.on_air_postgres import on_air_ports
from machincast.interface.plays_postgres import PostgresPlays
from machincast.interface.plugin_questions_postgres import asking
from machincast.interface.presence_postgres import PostgresPresence
from machincast.interface.preview_postgres import PostgresPreview
from machincast.interface.public_format_postgres import PostgresPublicFormat
from machincast.interface.remote_connections_postgres import PostgresRemoteConnections
from machincast.interface.saved_views_postgres import PostgresSavedViews
from machincast.interface.sequence_ports_postgres import sequence_ports
from machincast.interface.simulated_events_postgres import PostgresSimulatedEvents
from machincast.interface.sound_card_ports_postgres import sound_card_ports
from machincast.interface.sound_checks_postgres import PostgresSoundChecks
from machincast.interface.sound_ports import SoundPorts
from machincast.shared.grid_repository import GridRepository


def main_ports(
	link: PostgresDatabaseLink, grid: GridRepository, audio: SoundPorts, clock: Clock, secrets_key: str | None
) -> MainPorts:
	"""link : la connexion de l'interface, remplacée quand elle est perdue. grid : la grille, sur la même. audio : le son, pour la fiche d'un sonore. secrets_key : la clé
	parameters.key de machincast.toml, qu'aucun écran ne reçoit (https://github.com/dascritch/machincast/issues/804)."""
	connection = link.connection
	return MainPorts(
		CardsPorts(
			event_ports(connection, grid),
			sequence_ports(connection),
			bank_ports(connection),
			sound_card_ports(connection, audio),
			feed_ports(connection, secrets_key),
		),
		TabsPorts(
			create_list=lambda source: lists_postgres.create(source, connection, clock=clock),
			searches=search_postgres.in_database_of(connection, lists.WORDS),
			calendar=calendar_ports(connection, grid),
			on_air=partial(on_air_ports, connection),
			plays=partial(PostgresPlays, connection),
			incidents=PostgresIncidents(connection),
			simulated_events=PostgresSimulatedEvents(connection),
			saved_views=PostgresSavedViews(connection),
			accounts=PostgresAccounts(connection),
			account_sessions=PostgresAccountSessions(connection),
			authenticators=PostgresAuthenticators(connection, secrets_key),
			kinds=PostgresKinds(connection),
			presence=PostgresPresence(connection),
		),
		_windows(connection, secrets_key),
		_actions(link, clock),
	)


def _windows(connection: Connection, secrets_key: str | None) -> WindowsPorts:
	maintenance = PostgresMaintenance(connection)
	return WindowsPorts(
		preview=PostgresPreview(connection, secrets_key),
		fine_settings=PostgresFineSettings(connection),
		directories=maintenance,
		external_backup=maintenance,
		deleted=maintenance,
		indexing_status=maintenance,
		grid_check=PostgresGridCheck(connection),
		public_format=PostgresPublicFormat(connection),
	)


def _actions(link: PostgresDatabaseLink, clock: Clock) -> ActionsPorts:
	connection = link.connection
	return ActionsPorts(
		groups=group_ports(connection),
		choose=choosing(connection),
		cuts=PostgresCuts(connection),
		insertions=PostgresInsertions(connection),
		remote_connections=PostgresRemoteConnections(connection),
		background=PostgresBackground(connection),
		input_feeds=PostgresInputFeeds(connection),
		sound_checks=PostgresSoundChecks(Path(connection.info.host), connection.info.dbname, clock),
		ask_plugins=asking(connection),
		link=link,
	)

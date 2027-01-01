"""Les ports de la fiche d'une banque, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159). À part de machincast.interface.banks_postgres : ceux de toute fiche
importent Qt."""

from machincast.interface.bank_ports import BankPorts
from machincast.interface.bank_sounds_postgres import PostgresBankSounds
from machincast.interface.banks_postgres import PostgresBanks
from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.public_format_postgres import PostgresPublicFormat
from machincast.interface.sound_states_postgres import PostgresSoundStates


def bank_ports(connection: Connection) -> BankPorts:
	return BankPorts(
		card_ports(connection, "bank"),
		PostgresBanks(connection),
		PostgresBankSounds(connection),
		PostgresSoundStates(connection),
		PostgresPublicFormat(connection),
	)

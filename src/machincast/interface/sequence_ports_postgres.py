"""Les ports de la fiche d'une séquence, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159). À part de machincast.interface.sequences_postgres : ceux de toute
fiche importent Qt."""

from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.items_postgres import list_ports
from machincast.interface.public_format_postgres import PostgresPublicFormat
from machincast.interface.sequence_ports import SequencePorts
from machincast.interface.sequences_postgres import PostgresSequences


def sequence_ports(connection: Connection) -> SequencePorts:
	return SequencePorts(
		card_ports(connection, "sequence"),
		PostgresSequences(connection),
		list_ports(connection, "sequence"),
		PostgresPublicFormat(connection),
	)

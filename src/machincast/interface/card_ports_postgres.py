"""Les ports d'une fiche, sur la connexion de l'interface (https://github.com/dascritch/machincast/issues/1159). À part de
machincast.interface.card_postgres : les listes à choisir importent Qt."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.card_ports import CardPorts
from machincast.interface.card_postgres import PostgresCard
from machincast.interface.choice_postgres import choosing
from machincast.interface.deletion_postgres import PostgresDeletion
from machincast.interface.plugin_questions_postgres import asking, tell

Connection = psycopg.Connection[TupleRow]


def card_ports(connection: Connection, category: str) -> CardPorts:
	return CardPorts(
		PostgresCard(connection, category),
		PostgresDeletion(connection, category),
		asking(connection),
		tell,
		choosing(connection),
	)

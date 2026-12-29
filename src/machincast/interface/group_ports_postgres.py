"""Les ports des actions sur une sélection, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159)."""

import psycopg
from psycopg.rows import TupleRow

from machincast.interface.card_postgres import PostgresCard
from machincast.interface.enablings_postgres import PostgresEnablings
from machincast.interface.group_ports import GroupPorts
from machincast.interface.groups_postgres import PostgresGroups
from machincast.interface.sound_states_postgres import PostgresSoundStates


def group_ports(connection: psycopg.Connection[TupleRow]) -> GroupPorts:
	return GroupPorts(
		PostgresGroups(connection),
		PostgresSoundStates(connection),
		PostgresEnablings(connection),
		PostgresCard(connection, "sound"),
	)

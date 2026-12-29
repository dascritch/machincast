"""Les ports de la fiche d'un feed, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159). À part de machincast.interface.feeds_postgres : ceux de toute fiche
importent Qt."""

from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.feed_ports import FeedPorts
from machincast.interface.feeds_postgres import PostgresFeeds


def feed_ports(connection: Connection, secrets_key: str | None) -> FeedPorts:
	return FeedPorts(card_ports(connection, "feed"), PostgresFeeds(connection, secrets_key))

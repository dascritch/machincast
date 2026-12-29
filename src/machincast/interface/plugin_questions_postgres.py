"""De quoi interroger les plugins sur la connexion de l'interface (https://github.com/dascritch/machincast/issues/1159)."""

import psycopg
from psycopg.rows import TupleRow

from machincast import plugins
from machincast.interface.plugin_questions import AskPlugins


def asking(connection: psycopg.Connection[TupleRow]) -> AskPlugins:
	"""Le dépôt de chaque plugin se construit sur cette connexion."""

	def ask(point: str, data: dict[str, object]) -> list[tuple[str, object]]:
		return plugins.active().points.collect(point, data, connection)

	return ask


def tell(point: str, data: dict[str, object]) -> None:
	plugins.active().points.notify(point, data)

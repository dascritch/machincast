"""La mise à jour du gain rangé de chaque sonore, dans un fil de travail, après l'enregistrement des réglages
(https://github.com/dascritch/machincast/issues/959) : l'interface reste utilisable, et la fenêtre du plugin suit
l'avancée de la base. Le fil a sa propre connexion, au rôle de l'interface, et ne tient jamais un verrou plus longtemps
que le lot en cours (machincast_loudness_normalization.gain.store_in_batches)."""

from collections.abc import Callable

import psycopg
from PySide6.QtCore import QObject, Signal

from machincast_loudness_normalization import gain, queries
from machincast_loudness_normalization.rule import Settings


class Signals(QObject):
	advanced = Signal(int, int)
	"""Les sonores faits, sur le total, après chaque lot."""
	finished = Signal(str)
	"""La fin : vide si tout est fait, sinon pourquoi la base n'a pas pu l'être."""


def run(connect: Callable[[], queries.Connection], settings: Settings, signals: Signals) -> None:
	"""Dans le fil de travail : tout ce qui échoue est dit à la fenêtre, jamais levé."""
	error = ""
	try:
		with connect() as connection:
			connection.autocommit = True
			gain.store_in_batches(connection, settings, signals.advanced.emit)
	except psycopg.Error as caught:
		error = str(caught)
	signals.finished.emit(error)

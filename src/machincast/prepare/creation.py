"""Ce que Machin prepare crée en base (https://github.com/dascritch/machincast/issues/372).

La configuration minimale : le fil musical, permanent, et une banque aléatoire dont l'installateur a choisi le
répertoire, placée dans ce fil. Le répertoire n'est que noté : aucun fichier n'y est lu, ni touché.
"""

import psycopg
from psycopg.rows import TupleRow

from machincast.i18n import N_, _
from machincast.interface import background_programming
from machincast.interface.queries import banks as bank_queries
from machincast.interface.queries import suggestions as queries

BANK = N_("Music")
"""Le nom canonique, en anglais, de la banque de la configuration minimale."""


def create_minimal(connection: psycopg.Connection[TupleRow], directory: str) -> None:
	"""Crée le fil musical s'il manque, la banque, son répertoire, et place la banque dans le premier fil musical
	encore vide ; un fil qui a déjà des éléments reste tel quel."""
	with connection.transaction():
		background_programming.guarantee(connection)
		bank = queries.insert_bank(
			connection, _(BANK), "random", no_repeat=False, max_duration=None, rule="sound", created_for=BANK
		)
		bank_queries.replace_directories(connection, bank, [directory])
		event = queries.empty_background_programming(connection)
		if event is not None:
			queries.add_bank_item(connection, event, 1, bank)

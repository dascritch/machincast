"""Étape partagée des genres que l'interface montre (https://github.com/dascritch/machincast/issues/898).

Sans séquence, ou avec moins de deux événements ou de deux banques, l'interface masque le genre : un scénario qui
s'appuie sur ces colonnes, lignes ou entrées de menu l'annonce par cette étape.
"""

from pytest_bdd import given

from tests.interface_steps import Connection


@given("la base justifie de montrer les événements, les séquences et les banques")
def every_kind(empty_database: Connection) -> None:
	"""Une séquence, et un événement et une banque de plus que ceux du scénario, sans rien d'autre à leur nom."""
	empty_database.execute("INSERT INTO sequences (internal_name) VALUES ('Genre justifié')")
	empty_database.execute(
		"INSERT INTO events (internal_name, priority) VALUES ('Genre justifié 1', 'background_programming'),"
		" ('Genre justifié 2', 'background_programming')"
	)
	empty_database.execute(
		"INSERT INTO banks (internal_name, mode) VALUES ('Genre justifié 1', 'random'), ('Genre justifié 2', 'random')"
	)

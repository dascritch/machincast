"""Le port de la connexion de l'interface à la base, que tous ses adaptateurs partagent
(https://github.com/dascritch/machincast/issues/1229, machincast.interface.lost_database). L'adaptateur est
machincast.interface.database_link_postgres, la doublure des tests tests.doubles.database_link."""

from typing import Protocol


class DatabaseLink(Protocol):
	def lost(self) -> bool:
		"""La connexion ne servira plus : une lecture ou une écriture vient de le découvrir."""
		...

	def open(self) -> None:
		"""Ouvre une connexion neuve, et la garde de côté. Attend la base : à appeler hors du fil de l'interface. Lève
		Unreachable (machincast.plugins.repository) quand elle ne répond pas."""
		...

	def replace(self) -> None:
		"""La neuve, s'il y en a une, prend la place de la perdue, pour tout ce qui est construit dessus. Dans le fil de
		l'interface : jamais au milieu d'un enregistrement."""
		...

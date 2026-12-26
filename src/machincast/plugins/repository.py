"""Le dépôt d'un plugin hors d'une fiche ou d'une liste (https://github.com/dascritch/machincast/issues/925) : sa fenêtre,
ou ce qu'il garde en mémoire et relit de temps en temps, l'ouvrent le temps d'une transaction.

Ce module n'importe ni psycopg ni la base : les règles et les écrans d'un plugin s'en servent, et leurs tests donnent
une doublure. machincast.plugins.Plugin.repository rend un Opener sur la vraie base.
"""

from collections.abc import Callable
from contextlib import AbstractContextManager


class Unreachable(Exception):
	"""La base ne répond pas, ou refuse une lecture ou un enregistrement."""


type Opener[R] = Callable[[], AbstractContextManager[R]]
"""Ouvre un dépôt sur sa propre connexion : ce qui est écrit est validé à la fermeture, ou annulé sur une erreur. Lève
Unreachable si la base ne suit pas."""

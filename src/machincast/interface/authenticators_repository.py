"""Le port de l'application d'authentification d'un compte et de ses navigateurs connus
(https://github.com/dascritch/machincast/issues/1159, https://github.com/dascritch/machincast/issues/601, machincast.interface.api_tab).
L'adaptateur est machincast.interface.authenticators_postgres, la doublure des tests tests.doubles.authenticators."""

from typing import Protocol


class AuthenticatorsRepository(Protocol):
	"""Chaque opération qui touche la base lève Unreachable (machincast.plugins.repository) quand elle ne répond pas."""

	def ready(self) -> bool:
		"""Une clé permet de chiffrer celle d'une application (https://github.com/dascritch/machincast/issues/1156)."""
		...

	def set_up(self, account: int, secret: str) -> None:
		"""La clé de l'application du compte, gardée chiffrée, à la place de l'ancienne. Lève MissingSecretKey
		(machincast.shared.parameters) quand rien ne permet de la chiffrer."""
		...

	def remove(self, account: int) -> None:
		"""Le compte n'a plus d'application d'authentification."""
		...

	def forget_browsers(self, account: int) -> int:
		"""Les navigateurs connus du compte, oubliés : sa prochaine connexion repasse la première connexion. Leur
		nombre."""
		...

"""Port du cartouchier (https://github.com/dascritch/machincast/issues/912).

La page et l'API, dans Machin webserver, et la fenêtre des réglages, dans Machin interface, l'ouvrent le temps d'une
transaction (machincast.plugins.repository.Opener), sans connexion. PostgresButtons
(machincast_cartwall.buttons_postgres) le réalise ; la suite de contrat (tests/contrat) vérifie aussi la doublure en
mémoire, InMemoryButtons.
"""

from typing import Protocol

from machincast_cartwall.buttons import Button, Fields


class ButtonsRepository(Protocol):
	"""Les boutons de chaque compte de l'API, et ce qu'ils peuvent viser, qu'il ne fait que lire."""

	def accounts(self) -> list[tuple[int, str]]:
		"""Les comptes de l'API, par nom."""
		...

	def targets(self, kind: str) -> list[tuple[int, str]]:
		"""Ce qu'une action peut viser : les séquences, les banques, les secours ou les feeds, par nom."""
		...

	def buttons_of(self, user: str) -> list[Button]:
		"""Les boutons du compte nommé, dans l'ordre ; aucun pour un compte inconnu."""
		...

	def buttons_of_account(self, account: int) -> list[Button]:
		"""Les boutons du compte, dans l'ordre."""
		...

	def add(self, account: int, fields: Fields) -> int:
		"""Un bouton de plus, au bout de ceux du compte ; son identifiant."""
		...

	def replace(self, button: int, fields: Fields) -> None:
		"""Le bouton, réglé autrement, à la même place."""
		...

	def remove(self, button: int) -> None:
		"""Retire le bouton ; ceux qui le suivent remontent d'un rang."""
		...

	def move(self, button: int, offset: int) -> None:
		"""Échange le bouton avec son voisin, offset -1 avant lui, 1 après ; rien au bord."""
		...

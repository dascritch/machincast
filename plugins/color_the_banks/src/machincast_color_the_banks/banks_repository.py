"""Le port par lequel le plugin lit et règle la couleur des banques (https://github.com/dascritch/machincast/issues/1312)."""

from typing import Protocol


class ColoursRepository(Protocol):
	def colours(self) -> dict[str, str]:
		"""La couleur « #rrggbb » de chaque banque qui en a une, par son nom interne ; aucune banque supprimée."""
		...

	def colour(self, bank: int) -> str | None: ...

	def write_colour(self, bank: int, colour: str | None) -> None:
		"""La couleur de cette banque ; None la retire."""
		...

	def on_timeline(self) -> bool:
		"""Vrai si la frise de l'onglet Antenne prend aussi la couleur des banques ; faux au départ."""
		...

	def colour_timeline(self, *, on: bool) -> None: ...

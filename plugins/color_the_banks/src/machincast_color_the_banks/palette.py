"""Ce que le plugin répond au point « interface.bank_colour » (https://github.com/dascritch/machincast/issues/1312).

Le point est demandé à chaque dessin d'une cellule : la palette répond de mémoire. Elle relit la base au plus toutes les
LIFETIME secondes, et aussitôt après un changement dans l'interface (forget). Une base injoignable garde ce qu'elle avait.
"""

import logging
import time
from collections.abc import Callable, Mapping
from typing import Any

from machincast.plugins.repository import Opener, Unreachable
from machincast_color_the_banks.banks_repository import ColoursRepository
from machincast_color_the_banks.texts import t

log = logging.getLogger(__name__)

LIFETIME = 30.0
"""Secondes pendant lesquelles la palette répond sans relire la base."""
NEVER = float("-inf")


class Palette:
	def __init__(self, open_colours: Opener[ColoursRepository], clock: Callable[[], float] = time.monotonic) -> None:
		self.open_colours = open_colours
		self.clock = clock
		self._colours: dict[bool, dict[str, str]] = {False: {}, True: {}}
		"""La couleur de chaque banque, pour une cellule, et pour la frise."""
		self._read_at = NEVER

	def forget(self) -> None:
		"""La prochaine réponse relit la base."""
		self._read_at = NEVER

	def answer(self, data: Mapping[str, Any]) -> str | None:
		"""La couleur de la banque, pour une cellule ou pour la frise ; None si elle n'en a pas."""
		if self.clock() - self._read_at >= LIFETIME:
			self._read()
		return self._colours[data["timeline"]].get(data["bank"])

	def _read(self) -> None:
		self._read_at = self.clock()
		try:
			with self.open_colours() as repository:
				found = repository.colours()
				self._colours = {False: found, True: {}}
				if repository.on_timeline():
					self._colours[True] = found
		except Unreachable as error:
			log.error(t("color_the_banks: colours unreadable: {error}").format(error=error))

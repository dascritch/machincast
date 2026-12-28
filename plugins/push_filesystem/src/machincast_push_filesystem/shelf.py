"""Le port des répertoires où publier (https://github.com/dascritch/machincast/issues/681). disk.Disk le réalise ; les
scénarios jouent sur une doublure en mémoire."""

from collections.abc import Mapping
from pathlib import Path
from typing import Protocol


class Shelf(Protocol):
	def publish(self, directory: Path, files: Mapping[str, bytes]) -> None:
		"""Écrit ces fichiers, chacun d'un coup, dans ce répertoire, qui existe déjà ; lève OSError. Un fichier que
		MachinCast n'a pas créé, ou un sonore, est refusé, et alors rien n'est écrit."""
		...

	def try_out(self, directory: Path, files: Mapping[str, bytes]) -> None:
		"""Écrit ces fichiers temporaires, pour les regarder, dans ce répertoire, créé au besoin ; lève OSError."""
		...

	def on_network(self, directory: Path) -> bool:
		"""Ce répertoire est-il sur un partage réseau, monté en ce moment ?"""
		...

"""Le port d'un partage réseau (https://github.com/dascritch/machincast/issues/680). smb_share.SmbShare le réalise ; les
scénarios jouent sur une doublure en mémoire."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol


@dataclass(frozen=True)
class Place:
	"""Un répertoire d'un partage, et le compte qui y dépose."""

	host: str
	share: str
	directory: tuple[str, ...] = ()
	"""Ses répertoires, l'un dans l'autre ; vide, la racine du partage."""
	port: int = 445
	username: str = ""
	password: str = field(default="", repr=False)
	domain: str = ""

	def path(self) -> str:
		"""Tel que Windows l'écrit : « \\\\serveur\\partage\\antenne »."""
		return "\\".join(["", "", self.host, self.share, *self.directory])


class Share(Protocol):
	def deposit(self, place: Place, files: Mapping[str, bytes]) -> None:
		"""Dépose ces fichiers, chacun à la place du précédent ; lève Refused."""
		...

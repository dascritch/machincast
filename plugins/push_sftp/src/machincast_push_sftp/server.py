"""Le port d'un serveur SFTP (https://github.com/dascritch/machincast/issues/679). asyncssh_server.AsyncsshServer le réalise ;
les scénarios jouent sur une doublure en mémoire."""

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from machincast_push.api import Refused


@dataclass(frozen=True)
class Account:
	"""Un compte sur un serveur, et le répertoire où il dépose."""

	host: str
	username: str
	directory: str
	"""Absolu, ou relatif au répertoire du compte ; « . », ce répertoire lui-même."""
	port: int = 22
	password: str = field(default="", repr=False)
	private_key: str = field(default="", repr=False)
	"""Une clé privée au format d'OpenSSH, sans phrase de passe."""
	fingerprint: str = ""
	"""Les empreintes permises du serveur, « SHA256:… », séparées d'une espace."""


class UnknownServer(Refused):
	"""La clé du serveur n'est pas une de celles du compte : rien ne lui a été dit, pas même le mot de passe."""

	def __init__(self, fingerprint: str) -> None:
		super().__init__(fingerprint)
		self.fingerprint = fingerprint


class Server(Protocol):
	def deposit(self, account: Account, files: Mapping[str, bytes]) -> None:
		"""Dépose ces fichiers, chacun à la place du précédent ; lève Refused."""
		...

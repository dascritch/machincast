"""La clé SSH d'une destination (https://github.com/dascritch/machincast/issues/679) : une paire Ed25519, dont le partenaire
n'a que la moitié publique."""

from dataclasses import dataclass, field

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat

COMMENT = "machincast"


@dataclass(frozen=True)
class Pair:
	private: str = field(repr=False)
	public: str
	"""Une ligne d'authorized_keys."""


def new_pair() -> Pair:
	key = Ed25519PrivateKey.generate()
	private = key.private_bytes(Encoding.PEM, PrivateFormat.OpenSSH, NoEncryption()).decode()
	public = key.public_key().public_bytes(Encoding.OpenSSH, PublicFormat.OpenSSH).decode()
	return Pair(private, f"{public} {COMMENT}")

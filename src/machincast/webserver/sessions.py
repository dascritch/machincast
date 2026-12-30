"""Les sessions de l'intranet et de l'API, côté serveur (https://github.com/dascritch/machincast/issues/539).

1. Nom et mot de passe valides, d'un compte actif : une session à valider (pending), un cookie aléatoire dont la base
   ne garde que l'empreinte SHA-256, et un code à 6 chiffres. L'interface montre au pupitre qui demande à se
   connecter ; elle n'en montre le code qu'une fois la connexion acceptée (accepted_at), et aucun code n'est essayé
   avant (https://github.com/dascritch/machincast/issues/547).
2. Le code saisi sur le poste distant, avant validate_before : la session devient valide, jusqu'à expires_at.
   Selon intranet.first_login (https://github.com/dascritch/machincast/issues/600), la session à valider n'a pas de
   code, et l'acceptation au pupitre suffit ; ou, sans validation, elle est valide dès la connexion.
   Un code faux est compté ; au cinquième, comme passé le délai, la session est invalide. Un compte n'a que
   MAXIMUM_PENDING sessions à valider à la fois ; le portail freine aussi les codes faux, par adresse et par compte
   (https://github.com/dascritch/machincast/issues/547).
3. Une session valide sert l'intranet comme l'API : le même cookie, ou « Authorization: Bearer ».

Les heures sont celles de la base (clock_timestamp()) ; un délai passé se juge à la lecture (queries.STATE_NOW). Ces
types et ces constantes sont partagés par le port machincast.webserver.sessions_repository, son adaptateur
PostgreSQL et sa doublure.
"""

import hashlib
import secrets
from dataclasses import dataclass, field
from datetime import datetime

from machincast.shared import passwords

ACCOUNTS = "api_users"
"""Le nom que donne WrongSecretKey aux clés des applications d'authentification."""

ATTEMPTS = 5
"""Codes faux permis avant que la session soit invalide."""
MAXIMUM_PENDING = 2
PENDING_LOCK = 547
"""Le premier mot du verrou consultatif qui compte les sessions à valider d'un compte, le second étant son id."""
"""Sessions à valider d'un compte, au plus, à la fois (https://github.com/dascritch/machincast/issues/547)."""
TOKEN_BYTES = 32
COOKIE = "machincast_session"
BROWSER_COOKIE = "machincast_browser"
"""Le cookie d'un navigateur connu (https://github.com/dascritch/machincast/issues/601)."""
BROWSER_DAYS = 400
"""Jours du cookie d'un navigateur connu : la limite des navigateurs courants."""
DECOY = passwords.digest("machincast-decoy-password")
"""Une empreinte vérifiée pour un nom inconnu : la réponse prend le même temps, et ne dit pas si le compte existe."""


def token() -> str:
	"""Un jeton de session aléatoire, à mettre dans le cookie."""
	return secrets.token_urlsafe(TOKEN_BYTES)


def fingerprint(value: str) -> str:
	"""L'empreinte d'un jeton, seule gardée en base."""
	return hashlib.sha256(value.encode("utf-8")).hexdigest()


def code() -> str:
	"""Un code à 6 chiffres, de 000000 à 999999."""
	return f"{secrets.randbelow(1_000_000):06d}"


@dataclass(frozen=True)
class Session:
	"""Une session, telle que le serveur la lit."""

	identifier: int
	user: str
	role: str
	state: str
	expires_at: datetime | None


@dataclass(frozen=True)
class Pending:
	"""Une session à valider, telle que la validation la lit (https://github.com/dascritch/machincast/issues/601)."""

	identifier: int
	code: str | None
	attempts: int
	accepted: bool
	late: bool
	desk: bool
	totp: bool
	user: int

	def stage(self) -> str:
		"""Ce qu'elle attend : « waiting », l'acceptation au pupitre, sans code ; « code », le code du pupitre ;
		« totp », celui de l'application d'authentification ; « ready », plus rien."""
		if (self.desk) and (self.code is not None):
			return "code"
		if (self.desk) and (not self.accepted):
			return "waiting"
		if self.totp:
			return "totp"
		return "ready"


@dataclass
class Validation:
	"""Ce qu'il faut pour valider une session : le jeton, ce qui est saisi, la durée de la session, et, pour
	l'application d'authentification, l'heure et le dernier pas accepté de chaque compte, qu'un code ne serve qu'une
	fois (https://github.com/dascritch/machincast/issues/601)."""

	value: str
	given: str | None
	hours: int
	at: datetime | None = None
	used: dict[int, int] = field(default_factory=dict)
	key: str | None = None
	"""La clé parameters.key, qui déchiffre celle de l'application (https://github.com/dascritch/machincast/issues/1156)."""

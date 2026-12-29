"""Le port des sessions de l'intranet et de l'API, et des navigateurs connus
(https://github.com/dascritch/machincast/issues/1177).

L'adaptateur PostgreSQL est machincast.webserver.sessions_postgres, la doublure des tests tests.doubles.sessions.
Les types de session et les constantes des règles sont dans machincast.webserver.sessions.
"""

from typing import Protocol

from machincast.webserver.sessions import Session, Validation


class SessionRepository(Protocol):
	"""Ce que le portail demande des sessions et des navigateurs connus."""

	def authenticate(self, name: str, password: str) -> int | None:
		"""L'identifiant du compte actif à ce nom et ce mot de passe ; None sinon, dans le même temps."""
		...

	def find(self, value: str) -> Session | None:
		"""La session de ce jeton, d'un compte actif ; None, jeton inconnu ou compte désactivé."""
		...

	def open_pending(
		self,
		user: int,
		value: str,
		validation: int,
		client: tuple[str, str],
		*,
		with_code: bool = True,
		steps: tuple[bool, bool] = (True, False),
	) -> str | None:
		"""Une session à valider dans les minutes de validation, avec son code ou sans lui ; None si le compte a déjà
		le nombre maximal de sessions à valider."""
		...

	def open_valid(self, user: int, value: str, hours: int, client: tuple[str, str]) -> None:
		"""Une session valide aussitôt, pour hours heures, sans validation au pupitre."""
		...

	def has_authenticator(self, user: int) -> bool:
		"""Le compte a une application d'authentification."""
		...

	def known_browser(self, user: int, value: str | None) -> bool:
		"""Le cookie de ce navigateur est celui d'un navigateur connu du compte."""
		...

	def remember_browser(self, session: str) -> str:
		"""Retient le navigateur de cette session valide pour son compte, et rend son cookie."""
		...

	def stage(self, value: str) -> str:
		"""Ce qu'attend la session à valider de ce jeton, sans rien écrire ; « invalid », elle ne se valide plus."""
		...

	def validate(self, validation: Validation) -> str:
		"""Le code saisi et son issue : waiting, valid, totp, wrong, wrong_totp, exhausted ou invalid."""
		...

	def end(self, value: str) -> None:
		"""La déconnexion : la session de ce jeton devient invalide."""
		...

	def browser_logged_in(self) -> bool:
		"""Une connexion par le navigateur, à l'intranet, a déjà eu lieu."""
		...

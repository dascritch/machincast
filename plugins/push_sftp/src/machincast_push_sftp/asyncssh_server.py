"""L'adaptateur d'un serveur SFTP (machincast_push_sftp.server), par la bibliothèque asyncssh.

Il ne lit rien du compte qui le lance : ni ~/.ssh/config, ni known_hosts, ni l'agent, ni ses clés. Le service et la
personne devant l'écran se connectent donc pareil.
"""

import asyncio
import contextlib
import posixpath
from collections.abc import Mapping

import asyncssh
from machincast_push.api import Refused

from machincast_push_sftp.server import Account, UnknownServer
from machincast_push_sftp.texts import t

TIMEOUT = 30.0
"""Secondes laissées à un dépôt, connexion comprise."""


class _Visitor(asyncssh.SSHClient):
	"""Ne reconnaît que les empreintes du compte, et retient celle du serveur."""

	def __init__(self, allowed: str) -> None:
		self.allowed = allowed.split()
		self.seen = ""

	def validate_host_public_key(self, host: str, addr: str, port: int, key: asyncssh.SSHKey) -> bool:
		self.seen = key.get_fingerprint()
		return self.seen in self.allowed


class AsyncsshServer:
	def deposit(self, account: Account, files: Mapping[str, bytes]) -> None:
		visitor = _Visitor(account.fingerprint)
		try:
			asyncio.run(asyncio.wait_for(_deposit(account, files, visitor), TIMEOUT))
		except asyncssh.HostKeyNotVerifiable as error:
			raise UnknownServer(visitor.seen) from error
		except asyncssh.PermissionDenied as error:
			raise Refused(
				t("the server refuses the account “{account}”: check its password, or its key").format(
					account=account.username
				)
			) from error
		except asyncssh.SFTPNoSuchFile as error:
			raise Refused(
				t("directory not found on the server: {directory}").format(directory=account.directory)
			) from error
		except asyncssh.SFTPPermissionDenied as error:
			raise Refused(
				t("the account “{account}” cannot write in {directory}").format(
					account=account.username, directory=account.directory
				)
			) from error
		except TimeoutError as error:
			raise Refused(t("no answer in {seconds:g} seconds").format(seconds=TIMEOUT)) from error
		except (OSError, asyncssh.Error) as error:
			raise Refused(str(error)) from error


async def _deposit(account: Account, files: Mapping[str, bytes], visitor: _Visitor) -> None:
	keys = []
	if account.private_key != "":
		try:
			keys.append(asyncssh.import_private_key(account.private_key))
		except asyncssh.KeyImportError as error:
			raise Refused(t("private key that cannot be read: {error}").format(error=error)) from error
	async with (
		asyncssh.connect(
			account.host,
			account.port,
			client_factory=lambda: visitor,
			username=account.username,
			password=(account.password) or (None),
			client_keys=keys,
			known_hosts=([], [], []),
			config=None,
			agent_path=None,
		) as connection,
		connection.start_sftp_client() as client,
	):
		for name, content in files.items():
			await _replace(client, posixpath.join(account.directory, name), content)


async def _replace(client: asyncssh.SFTPClient, path: str, content: bytes) -> None:
	"""Écrit le fichier à côté, puis le renomme : qui le lit a l'ancien ou le nouveau, jamais un morceau."""
	directory, name = posixpath.split(path)
	temporary = posixpath.join(directory, f".{name}.machincast")
	try:
		async with client.open(temporary, "wb") as file:
			await file.write(content)
		try:
			await client.posix_rename(temporary, path)
		except asyncssh.SFTPOpUnsupported:
			# Un serveur sans cette extension d'OpenSSH refuse de renommer sur un fichier déjà là.
			with contextlib.suppress(asyncssh.SFTPNoSuchFile):
				await client.remove(path)
			await client.rename(temporary, path)
	except asyncssh.SFTPError:
		with contextlib.suppress(asyncssh.SFTPError):
			await client.remove(temporary)
		raise

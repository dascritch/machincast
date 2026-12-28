"""L'adaptateur d'un partage réseau (machincast_push_samba.share), par la bibliothèque smbprotocol : SMB 2 et 3, signé.

SMB 1, abandonné par Microsoft et par Samba, n'est pas compris.
"""

import errno
from collections.abc import Mapping
from typing import Any

import smbclient
from machincast_push.api import Refused
from smbprotocol.exceptions import LogonFailure, SMBAuthenticationError, SMBException

from machincast_push_samba.share import Place
from machincast_push_samba.texts import t

TIMEOUT = 10
"""Secondes laissées à la connexion."""


class SmbShare:
	def deposit(self, place: Place, files: Mapping[str, bytes]) -> None:
		# Une connexion par dépôt : un mot de passe changé vaut aussitôt.
		connections: dict[str, Any] = {}
		try:
			_deposit(place, files, connections)
		except (LogonFailure, SMBAuthenticationError) as error:
			raise Refused(
				t("the server refuses the account “{account}”: check its password").format(account=place.username)
			) from error
		except OSError as error:
			raise Refused(_explained(error, place)) from error
		except (SMBException, ValueError) as error:
			raise Refused(str(error)) from error
		finally:
			smbclient.reset_connection_cache(fail_on_error=False, connection_cache=connections)


def _deposit(place: Place, files: Mapping[str, bytes], connections: dict[str, Any]) -> None:
	username = place.username
	if place.domain != "":
		username = f"{place.domain}\\{place.username}"
	smbclient.register_session(
		place.host,
		username=username,
		password=place.password,
		port=place.port,
		connection_timeout=TIMEOUT,
		connection_cache=connections,
	)
	reached: dict[str, Any] = {"port": place.port, "connection_cache": connections}
	for name, content in files.items():
		# Écrit à côté, puis renommé : qui le lit a l'ancien ou le nouveau, jamais un morceau.
		temporary = f"{place.path()}\\.{name}.machincast"
		with smbclient.open_file(temporary, mode="wb", **reached) as file:
			file.write(content)
		smbclient.replace(temporary, f"{place.path()}\\{name}", **reached)


def _explained(error: OSError, place: Place) -> str:
	if error.errno == errno.ENOENT:
		return t("share or directory not found: {path}").format(path=place.path())
	if error.errno == errno.EACCES:
		return t("the account “{account}” cannot write in {path}").format(account=place.username, path=place.path())
	return str(error)

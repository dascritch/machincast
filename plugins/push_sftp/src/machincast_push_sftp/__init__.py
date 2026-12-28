"""Le plugin « push_sftp » : un mode d'envoi de plus pour le plugin « push », qui dépose les documents sur un serveur, par SFTP
(https://github.com/dascritch/machincast/issues/679).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT

from machincast.plugins import Plugin
from machincast_push_sftp.asyncssh_server import AsyncsshServer
from machincast_push_sftp.transport import Sftp


def register(plugin: Plugin) -> None:
	transport = Sftp(AsyncsshServer())
	plugin.on(POINT, lambda _data: transport)

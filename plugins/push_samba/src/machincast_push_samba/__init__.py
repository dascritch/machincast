"""Le plugin « push_samba » : un mode d'envoi de plus pour le plugin « push », qui dépose les documents sur un partage Windows
ou Samba, sans le monter (https://github.com/dascritch/machincast/issues/680).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT

from machincast.plugins import Plugin
from machincast_push_samba.smb_share import SmbShare
from machincast_push_samba.transport import Samba


def register(plugin: Plugin) -> None:
	transport = Samba(SmbShare())
	plugin.on(POINT, lambda _data: transport)

"""Le plugin « push_filesystem » : un mode d'envoi de plus pour le plugin « push », qui publie les documents dans un
répertoire du poste, ou d'un partage NFS que l'administrateur y a monté (https://github.com/dascritch/machincast/issues/681).
Sans répertoire, c'est un test : les documents s'écrivent dans /tmp, pour les regarder.

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT

from machincast.plugins import Plugin
from machincast_push_filesystem.disk import Disk
from machincast_push_filesystem.transport import FileSystem


def register(plugin: Plugin) -> None:
	transport = FileSystem(Disk())
	plugin.on(POINT, lambda _data: transport)

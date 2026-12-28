"""Le plugin « push_s3 » : un mode d'envoi de plus pour le plugin « push », qui dépose les documents dans un espace de stockage
S3, celui d'AWS ou un compatible (https://github.com/dascritch/machincast/issues/682).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT, post

from machincast.clock import SystemClock
from machincast.plugins import Plugin
from machincast_push_s3.transport import S3


def register(plugin: Plugin) -> None:
	transport = S3(post, SystemClock())
	plugin.on(POINT, lambda _data: transport)

"""Le plugin « push_bluesky » : un mode d'envoi de plus pour le plugin « push », en messages sur Bluesky
(https://github.com/dascritch/machincast/issues/684).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT, post

from machincast.clock import SystemClock
from machincast.plugins import Plugin
from machincast_push_bluesky.transport import Bluesky


def register(plugin: Plugin) -> None:
	transport = Bluesky(post, SystemClock())
	plugin.on(POINT, lambda _data: transport)

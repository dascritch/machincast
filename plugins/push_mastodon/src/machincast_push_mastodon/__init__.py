"""Le plugin « push_mastodon » : un mode d'envoi de plus pour le plugin « push », en messages sur Mastodon
(https://github.com/dascritch/machincast/issues/685).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT, post

from machincast.plugins import Plugin
from machincast_push_mastodon.transport import Mastodon


def register(plugin: Plugin) -> None:
	transport = Mastodon(post)
	plugin.on(POINT, lambda _data: transport)

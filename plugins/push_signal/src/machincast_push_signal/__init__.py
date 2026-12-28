"""Le plugin « push_signal » : un mode d'envoi de plus pour le plugin « push », en messages Signal
(https://github.com/dascritch/machincast/issues/686).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

import functools

from machincast_push.api import POINT, post

from machincast.plugins import Plugin
from machincast_push_signal.transport import TIMEOUT, Signal


def register(plugin: Plugin) -> None:
	transport = Signal(functools.partial(post, timeout=TIMEOUT))
	plugin.on(POINT, lambda _data: transport)

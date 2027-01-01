"""Le plugin « push_slack » : un mode d'envoi de plus pour le plugin « push », dans un canal Slack
(https://github.com/dascritch/machincast/issues/395).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui.
"""

from machincast_push.api import POINT, post

from machincast.plugins import Plugin
from machincast_push_slack.transport import Slack


def register(plugin: Plugin) -> None:
	transport = Slack(post)
	plugin.on(POINT, lambda _data: transport)

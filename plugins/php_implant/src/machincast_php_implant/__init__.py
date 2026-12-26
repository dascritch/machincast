"""Le plugin « php_implant » : un mode d'envoi de plus pour le plugin « push », par un petit script PHP posé sur un site,
qui y dépose les documents (https://github.com/dascritch/machincast/issues/665,
https://github.com/dascritch/machincast/issues/1138).

Il répond au point « push.transports » de « push », dans Machin cast, où partent les envois, et dans Machin interface, où
la fenêtre de « push » montre ses champs. Il n'a ni fenêtre, ni table à lui : l'implant généré pour une destination est dans
les réglages et les secrets de celle-ci.
"""

from machincast_push.transport import POINT

from machincast.plugins import Plugin
from machincast_php_implant.transport import ImplantTransport


def register(plugin: Plugin) -> None:
	transport = ImplantTransport()
	plugin.on(POINT, lambda _data: transport)

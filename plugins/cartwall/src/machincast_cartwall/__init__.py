"""Le cartouchier : des boutons tactiles dans Machin webserver, qui agissent sur l'antenne, réglés par compte de l'API
dans Machin interface (https://github.com/dascritch/machincast/issues/512, plugin de
https://github.com/dascritch/machincast/issues/348).

- Dans Machin webserver, la page du cartouchier et ses routes d'API (machincast_cartwall.intranet).
- Dans Machin interface, les boutons de chaque compte, dans la fenêtre du plugin, menu « Plugins »
  (machincast_cartwall.settings).
"""

from typing import Any

from machincast.plugins import Plugin
from machincast_cartwall.buttons_postgres import PostgresButtons


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; chacun n'importe que ce qui lui sert : l'intranet n'a pas Qt."""
	open_buttons = plugin.repository(PostgresButtons)
	if plugin.context.executable == "Machin_webserver":
		from machincast_cartwall import intranet

		plugin.on("intranet.extensions", lambda data: intranet.extension(open_buttons))
	if plugin.context.executable == "Machin_interface":
		from machincast_cartwall import settings

		def window(data: Any) -> object:
			return settings.ButtonsSettings(open_buttons, data.get("parent"))

		plugin.on("interface.plugin_window", window)

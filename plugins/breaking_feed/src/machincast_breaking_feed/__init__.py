"""L'imprévu vers un feed : couper aussitôt l'antenne vers un feed extérieur, pour démarrer au plus vite une émission
imprévue (https://github.com/dascritch/machincast/issues/473).

Dans Machin interface, le plugin ajoute « vers un feed… » au sous-menu « Couper » de l'antenne (point
« interface.cut_menu »), du menu « Diffusion » comme du clic droit sur un sonore de l'onglet Antenne. L'entrée ouvre sa
fenêtre (machincast_breaking_feed.window), qui crée un imprévu, un événement de priorité breaking dont la liste est le
stream du feed, puis fait relire la grille à Machin player.
"""

from typing import Any

from PySide6.QtWidgets import QMenu

from machincast.clock import Clock, SystemClock
from machincast.configuration import Audio
from machincast.plugins import Plugin


def cut_entry(data: Any, clock: Clock, audio: Audio) -> None:
	"""« vers un feed… », dans le sous-menu « Couper » ; choisie, elle ouvre la fenêtre de l'imprévu."""
	from machincast_breaking_feed.texts import t
	from machincast_breaking_feed.window import BreakingWindow

	menu = data["menu"]
	assert isinstance(menu, QMenu)

	def open_window() -> None:
		# Au clic droit, le parent est le menu, qui se ferme : la fenêtre prend le widget qui l'a ouvert.
		parent = data["parent"]
		while isinstance(parent, QMenu):
			parent = parent.parentWidget()
		requests = (data["modified_grid"], data["announce"], data["preview"])
		window = BreakingWindow(data["connection"], clock, audio, requests, parent)
		window.exec()
		window.deleteLater()

	menu.addAction(t("towards a feed…")).triggered.connect(lambda _ticked=False: open_window())


def register(plugin: Plugin) -> None:
	"""S'abonne au point de Machin interface, seul binaire qui le charge."""
	if plugin.context.executable != "Machin_interface":
		return
	clock = SystemClock()
	audio = plugin.context.configuration.audio
	plugin.on("interface.cut_menu", lambda data: cut_entry(data, clock, audio))

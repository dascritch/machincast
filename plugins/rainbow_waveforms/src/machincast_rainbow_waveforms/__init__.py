"""Les formes d'onde arc-en-ciel : chaque colonne de la forme d'onde d'un sonore prend la couleur de ses fréquences,
les graves en rouge, les médiums en vert et les aigus en bleu (https://github.com/dascritch/machincast/issues/807).

Dans Machin interface, la réponse au point « interface.wave_tint » : trois bandes de fréquences, de 0 à 250 Hz, de
250 Hz à 4 kHz et de 4 à 20 kHz, que la forme d'onde mesure par FFT, et la couleur de chaque colonne
(machincast_rainbow_waveforms.colours). Le plugin n'a ni table, ni colonne, ni réglage.
"""

from typing import Any

from machincast.plugins import Plugin


def register(plugin: Plugin) -> None:
	"""S'abonne au point de la teinte de la forme d'onde, dans Machin interface seulement."""
	if plugin.context.executable == "Machin_interface":
		from machincast_rainbow_waveforms import colours

		def tint(_data: Any) -> object:
			return colours.tint()

		plugin.on("interface.wave_tint", tint)

"""Les périphériques audio du poste et l'adresse d'une entrée audio, sans GStreamer.

À part de machincast.audio, qui les demande à GStreamer : les écrans et les ports du son s'en servent sans lui
(https://github.com/dascritch/machincast/issues/1015).
"""

from dataclasses import dataclass

INPUT_ADDRESS = "input:"
"""Le début de l'adresse d'un feed d'entrée audio, feeds.url, suivi de son périphérique
(https://github.com/dascritch/machincast/issues/623) : ses streams se jouent en captant l'entrée. Seuls les Paramètres
du service donnent une telle adresse ; la fiche d'un feed la refuse."""


def input_device(address: object) -> str | None:
	"""Le périphérique d'une adresse d'entrée audio ; None pour une autre adresse, ou un fichier."""
	if (not isinstance(address, str)) or (not address.startswith(INPUT_ADDRESS)):
		return None
	return address.removeprefix(INPUT_ADDRESS)


@dataclass(frozen=True)
class Device:
	"""Un périphérique de sortie du poste (https://github.com/dascritch/machincast/issues/116)."""

	identifier: str
	"""Ce qu'écrivent audio.device et audio.preview : le nom du nœud PipeWire, le nom interne du périphérique
	PulseAudio ou ALSA."""
	name: str
	"""Ce que le poste en montre."""
	reserved: bool = True
	"""Faux pour une entrée audio que la session du poste a seule, le service de diffusion en marche : Machin player ne la
	voit pas (https://github.com/dascritch/machincast/issues/1250)."""

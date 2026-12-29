"""Ce qui empêche d'écouter l'antenne ou une entrée audio, et pourquoi.

À part de machincast.antenna_port, qui importe GStreamer : les écrans et les ports du son s'en servent sans lui
(https://github.com/dascritch/machincast/issues/1015).
"""

from machincast.configuration import Audio
from machincast.i18n import _

WITHOUT_ALSA = _("Unavailable with the ALSA output, which has no monitoring port.")
WITHOUT_ON_AIR = _("Unavailable: on-air device to fill in.")
INPUT_NOT_FOUND = _("Not found: this computer does not see this audio input.")
"""Une entrée audio que le poste ne voit pas (https://github.com/dascritch/machincast/issues/624)."""
INPUT_NOT_RESERVED = _("Not reserved for the broadcast service yet: it can neither be listened to nor go on air.")
"""Une entrée audio que la session du poste a seule (https://github.com/dascritch/machincast/issues/1250)."""


class Unavailable(Exception):
	"""Le port de monitoring ne peut pas s'ouvrir : le message dit pourquoi. action : la raison demande une action de
	l'équipe ou de l'administrateur, que la barre d'état annonce (https://github.com/dascritch/machincast/issues/497)."""

	def __init__(self, message: str, *, action: bool = False) -> None:
		super().__init__(message)
		self.action = action


def check(audio: Audio) -> None:
	"""Lève Indisponible si l'antenne n'a pas de port de monitoring."""
	if audio.on_air()[0] == "alsa":
		raise Unavailable(WITHOUT_ALSA, action=True)
	if audio.to_fill_in_on_air():
		raise Unavailable(WITHOUT_ON_AIR, action=True)

"""Ce qui s'enregistre, où et comment (https://github.com/dascritch/machincast/issues/733) : des réglages en clair, un
paramètre de la table parameters du cœur, sans table ni colonne de plus.
"""

import re
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from typing import Any

from machincast.shared.sound_formats import DEFAULT_RATE, RATES, encoder, estimated_size

SCOPE, NAME = "live_recording", "recorder"
"""La portée et le nom du paramètre."""
FLAC = ".flac"
FORMATS = (FLAC, ".ogg", ".mp3")
"""Sans perte, pour remonter ; ou plus petits. Pas de M4A : coupé par une panne, il serait illisible."""
FLAC_RATE = 850
"""Le débit d'un FLAC stéréo, en kb/s, pour estimer sa taille : environ 60 % du son brut."""
FORBIDDEN = re.compile(r'[\x00-\x1f/\\:*?"<>|\s]+')
"""Ce qu'un nom de fichier ne peut pas contenir, sur un disque de Linux ou une clé USB, et les espaces qui se suivent."""
LONGEST_TITLE = 100


@dataclass(frozen=True)
class Source:
	"""Un feed, ou une entrée audio, qui peut s'enregistrer."""

	identifier: int
	name: str
	protected: bool = False
	"""Il demande un mot de passe, que Machin cast n'a pas le droit de lire : il ne s'enregistre pas."""


@dataclass(frozen=True)
class Settings:
	feeds: tuple[int, ...] = ()
	"""Les feeds à enregistrer ; aucun au départ : rien ne s'écrit sans qu'on l'ait choisi."""
	directory: str = ""
	extension: str = FLAC
	rate: int = DEFAULT_RATE
	"""Le débit moyen, en kb/s ; sans effet en FLAC."""

	def public(self) -> dict[str, Any]:
		return {**asdict(self), "feeds": list(self.feeds)}

	def encoder(self) -> str:
		"""La description GStreamer de l'encodeur."""
		if self.extension == FLAC:
			return "flacenc"
		return encoder(self.extension, self.rate)

	def hourly_size(self) -> int:
		"""La taille estimée d'une heure, en octets."""
		rate = self.rate
		if self.extension == FLAC:
			rate = FLAC_RATE
		return estimated_size(timedelta(hours=1), rate)


def settings_from(public: Mapping[str, Any]) -> Settings:
	"""Les réglages du paramètre ; une valeur que le plugin ne connaît pas laisse celle du départ."""
	default = Settings()
	extension, rate = public.get("extension"), public.get("rate")
	if extension not in FORMATS:
		extension = default.extension
	if rate not in RATES:
		rate = default.rate
	feeds = tuple(int(feed) for feed in public.get("feeds", ()))
	return Settings(feeds, str(public.get("directory", "")), extension, rate)


def file_name(title: str, start: datetime, extension: str) -> str:
	"""« 2026-10-20 20h00m00 Direct studio.flac » : l'heure d'abord, pour que les enregistrements se rangent."""
	name = FORBIDDEN.sub(" ", title).strip()[:LONGEST_TITLE].strip()
	return f"{start:%Y-%m-%d %Hh%Mm%S} {name}".strip() + extension

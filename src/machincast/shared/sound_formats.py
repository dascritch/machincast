"""Les formats des sonores que MachinCast sait écrire, et la taille qu'ils prennent
(https://github.com/dascritch/machincast/issues/107).
"""

from datetime import timedelta

EXTENSIONS = (".ogg", ".mp3", ".m4a")
"""Ogg Vorbis, MP3 et AAC."""
RATES = (96, 128, 160, 192, 256)
"""Les débits moyens proposés, en kb/s."""
DEFAULT_RATE = 192
"""Celui de la qualité 6 d'Ogg Vorbis et d'un MP3 à débit variable de bonne qualité."""

ENCODERS = {
	".ogg": "vorbisenc quality={quality} ! oggmux",
	".mp3": "lamemp3enc target=quality quality={quality} ! xingmux",
	".m4a": "voaacenc bitrate={quality} ! aacparse ! mp4mux",
	".flac": "flacenc",
}
"""FLAC, sans perte, n'a pas de qualité à choisir : l'enregistrement d'une source en direct l'offre
(https://github.com/dascritch/machincast/issues/733), pas l'export d'une simulation."""
QUALITIES: dict[str, dict[int, float]] = {
	".ogg": {96: 0.2, 128: 0.4, 160: 0.5, 192: 0.6, 256: 0.8},
	".mp3": {96: 7, 128: 5, 160: 4, 192: 2, 256: 0},
	".m4a": {96: 96000, 128: 128000, 160: 160000, 192: 192000, 256: 256000},
}
"""Le réglage de chaque encodeur pour un débit moyen : la qualité de Vorbis et de LAME, à débit variable, et le débit d'AAC,
constant."""


def encoder(extension: str, rate: int) -> str:
	"""La description GStreamer de l'encodeur et du conteneur d'un format, à ce débit moyen, en kb/s."""
	return ENCODERS[extension].format(quality=QUALITIES.get(extension, {}).get(rate))


def estimated_size(duration: timedelta, rate: int) -> int:
	"""La taille d'un sonore de cette durée, en octets, à ce débit moyen, en kb/s."""
	return round(duration.total_seconds() * rate * 1000 / 8)

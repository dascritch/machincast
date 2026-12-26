"""Les champs des métadonnées (https://github.com/dascritch/machincast/issues/649).

Chaque champ a un nom interne (« podcast », « facebook », « sponsor »), qui sert dans les modèles du push
(event(0).metadata.podcast), un type (lien, texte, image, adresse e-mail), la valeur de la radio, et s'il la prend
quand une émission n'a pas la sienne.
"""

import re
from dataclasses import dataclass

from machincast_metadata.texts import t

URL = "url"
TEXT = "text"
IMAGE = "image"
EMAIL = "email"
KINDS = {URL: "Link", TEXT: "Text", IMAGE: "Image", EMAIL: "E-mail address"}
"""Les types d'un champ, et leur nom, à traduire."""
NAME = re.compile(r"[a-z][a-z0-9_]*")
"""Un nom interne s'écrit dans un modèle : event(0).metadata.podcast."""
LINK = re.compile(r"https?://\S+")
ADDRESS = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


@dataclass(frozen=True)
class Field:
	name: str
	kind: str = TEXT
	inherit: bool = False
	"""Une émission sans valeur prend celle de la radio."""
	value: str = ""
	"""La valeur de la radio ; pour une image, le chemin de sa copie."""


def refusal(field: Field, value: str) -> str | None:
	"""Pourquoi la valeur ne convient pas au champ, ou None ; une valeur vide convient toujours."""
	if value == "":
		return None
	if (field.kind == URL) and (LINK.fullmatch(value) is None):
		return t("“{value}” is not a link: it starts with http:// or https://.").format(value=value)
	if (field.kind == EMAIL) and (ADDRESS.fullmatch(value) is None):
		return t("“{value}” is not an e-mail address.").format(value=value)
	return None

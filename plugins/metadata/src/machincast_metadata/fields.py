"""Les champs des métadonnées, et le répertoire des documents (https://github.com/dascritch/machincast/issues/649).

Chaque champ a un nom interne (« podcast », « facebook », « sponsor »), qui sert dans les modèles du push
(event(0).metadata.podcast), un type (lien, texte, image, adresse e-mail), la valeur de la radio, et s'il la prend
quand une émission n'a pas la sienne. Ils sont des paramètres de la table parameters, de portée SCOPE, un par champ :
un déploiement par Ansible les écrit dans machincast.toml, [parameters.metadata_field.podcast], que MachinCast importe.
Le répertoire où les images sont copiées est le paramètre DIRECTORY, de portée SETTINGS.
"""

import re
from dataclasses import dataclass
from pathlib import Path

from machincast.shared import parameters
from machincast_metadata import queries
from machincast_metadata.queries import Connection
from machincast_metadata.texts import t

SCOPE = "metadata_field"
SETTINGS = "metadata_settings"
DIRECTORY = "directory"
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
	position: int = 0


def read_fields(connection: Connection) -> list[Field]:
	"""Les champs, dans leur ordre ; un champ d'un type inconnu est un texte."""
	found = []
	for parameter in parameters.read_scope(connection, SCOPE, None):
		public = parameter.public
		kind = str(public.get("kind", TEXT))
		if kind not in KINDS:
			kind = TEXT
		position = public.get("position", 0)
		if not isinstance(position, int):
			position = 0
		value = public.get("value")
		if not isinstance(value, str):
			value = ""
		found.append(Field(parameter.name, kind, public.get("inherit") is True, value, position))
	found.sort(key=_order)
	return found


def _order(field: Field) -> tuple[int, str]:
	return (field.position, field.name)


def write_fields(connection: Connection, fields: list[Field]) -> None:
	"""Les champs tels qu'ils sont réglés ; ceux qui manquent partent, et quittent les événements qui les avaient. À
	appeler dans une transaction."""
	kept = set()
	for position, field in enumerate(fields):
		kept.add(field.name)
		public = {"kind": field.kind, "inherit": field.inherit, "value": field.value, "position": position}
		parameters.write(connection, (SCOPE, field.name), public, {}, None)
	for parameter in parameters.read_scope(connection, SCOPE, None):
		if parameter.name not in kept:
			parameters.delete(connection, SCOPE, parameter.name)
			queries.forget_field(connection, parameter.name)


def read_directory(connection: Connection) -> Path | None:
	"""Le répertoire des documents, ou None tant qu'il n'est pas choisi."""
	found = parameters.read(connection, SETTINGS, DIRECTORY, None)
	if found is None:
		return None
	path = found.public.get("path")
	if (not isinstance(path, str)) or (path == ""):
		return None
	return Path(path)


def write_directory(connection: Connection, directory: Path | None) -> None:
	if directory is None:
		parameters.delete(connection, SETTINGS, DIRECTORY)
		return
	parameters.write(connection, (SETTINGS, DIRECTORY), {"path": str(directory)}, {}, None)


def refusal(field: Field, value: str) -> str | None:
	"""Pourquoi la valeur ne convient pas au champ, ou None ; une valeur vide convient toujours."""
	if value == "":
		return None
	if (field.kind == URL) and (LINK.fullmatch(value) is None):
		return t("“{value}” is not a link: it starts with http:// or https://.").format(value=value)
	if (field.kind == EMAIL) and (ADDRESS.fullmatch(value) is None):
		return t("“{value}” is not an e-mail address.").format(value=value)
	return None

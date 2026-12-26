"""Adaptateur PostgreSQL du port des métadonnées (https://github.com/dascritch/machincast/issues/915).

Les champs et le répertoire des documents sont des paramètres de la table parameters du cœur
(machincast.shared.parameters), un par champ, de portée SCOPE : un déploiement par Ansible les écrit dans
machincast.toml, [parameters.metadata_field.podcast], que MachinCast importe. Le répertoire est le paramètre DIRECTORY, de
portée SETTINGS. Les valeurs d'un événement sont dans sa colonne properties, sous la clé du plugin, sans toucher aux
autres clés : {"metadata": {"podcast": "https://…"}}.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import psycopg

from machincast.shared import parameters
from machincast_metadata.fields import KINDS, TEXT, Field

Connection = psycopg.Connection[Any]
KEY = "metadata"
"""La clé du plugin, dans la colonne properties des événements."""
SCOPE = "metadata_field"
SETTINGS = "metadata_settings"
DIRECTORY = "directory"


def _texts(value: object) -> dict[str, str]:
	"""Les valeurs, en texte, d'un objet lu en base ; le reste est ignoré."""
	found: dict[str, str] = {}
	if isinstance(value, Mapping):
		for name, text in value.items():
			if (isinstance(text, str)) and (text != ""):
				found[str(name)] = text
	return found


def _field(name: str, public: Mapping[str, Any]) -> Field:
	"""Le champ d'un paramètre, qu'un déploiement a pu écrire ; d'un type inconnu, c'est un texte."""
	kind = str(public.get("kind", TEXT))
	if kind not in KINDS:
		kind = TEXT
	value = public.get("value")
	if not isinstance(value, str):
		value = ""
	return Field(name, kind, public.get("inherit") is True, value)


def _rank(parameter: parameters.Parameter) -> tuple[int, str]:
	position = parameter.public.get("position")
	if not isinstance(position, int):
		position = 0
	return (position, parameter.name)


class PostgresMetadata:
	"""Le dépôt sur une connexion ouverte, dans la transaction de l'appelant : celle de la fiche, par exemple."""

	def __init__(self, connection: Connection) -> None:
		self._connection = connection

	def fields(self) -> list[Field]:
		found = []
		for parameter in sorted(parameters.read_scope(self._connection, SCOPE, None), key=_rank):
			found.append(_field(parameter.name, parameter.public))
		return found

	def directory(self) -> Path | None:
		found = parameters.read(self._connection, SETTINGS, DIRECTORY, None)
		if found is None:
			return None
		path = found.public.get("path")
		if (not isinstance(path, str)) or (path == ""):
			return None
		return Path(path)

	def save(self, fields: list[Field], directory: Path | None) -> None:
		kept = set()
		for position, field in enumerate(fields):
			kept.add(field.name)
			public = {"kind": field.kind, "inherit": field.inherit, "value": field.value, "position": position}
			parameters.write(self._connection, (SCOPE, field.name), public, {}, None)
		for parameter in parameters.read_scope(self._connection, SCOPE, None):
			if parameter.name not in kept:
				self._forget(parameter.name)
		if directory is None:
			parameters.delete(self._connection, SETTINGS, DIRECTORY)
		else:
			parameters.write(self._connection, (SETTINGS, DIRECTORY), {"path": str(directory)}, {}, None)

	def _forget(self, name: str) -> None:
		"""Un champ retiré quitte les événements qui avaient une valeur pour lui."""
		parameters.delete(self._connection, SCOPE, name)
		self._connection.execute(
			"UPDATE events SET properties = properties #- ARRAY[%s, %s] WHERE properties -> %s ? %s",
			(KEY, name, KEY, name),
		)
		self._connection.execute(
			"UPDATE events SET properties = properties - %s WHERE properties -> %s = '{}'::jsonb", (KEY, KEY)
		)

	def event_values(self) -> dict[int, dict[str, str]]:
		found = {}
		for event, values in self._connection.execute(
			"SELECT id, properties -> %s FROM events WHERE deleted_at IS NULL AND priority IN ('show', 'special')",
			(KEY,),
		).fetchall():
			found[int(event)] = _texts(values)
		return found

	def values(self, event: int) -> dict[str, str]:
		found = self._connection.execute("SELECT properties -> %s FROM events WHERE id = %s", (KEY, event)).fetchone()
		if found is None:
			return {}
		return _texts(found[0])

	def write_values(self, event: int, values: dict[str, str]) -> None:
		if values == {}:
			self._connection.execute("UPDATE events SET properties = properties - %s WHERE id = %s", (KEY, event))
			return
		self._connection.execute(
			"UPDATE events SET properties = properties || jsonb_build_object(%s::text, %s::jsonb) WHERE id = %s",
			(KEY, json.dumps(values), event),
		)

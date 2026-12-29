"""La validation d'une valeur JSON contre un schéma OpenAPI (https://github.com/dascritch/machincast/issues/1176).

Un sous-ensemble du schéma tel que machincast.webserver.openapi l'écrit : types, objets fermés
(`additionalProperties: false`), listes, `anyOf`, `$ref` vers `components.schemas`. Un format (`date-time`, `date`)
ne se vérifie pas, les dates étant déjà sérialisées en ISO 8601 par l'API.
"""

from typing import Any

MISSING = object()
"""Marqueur d'une clé absente, qu'une valeur JSON ne peut pas égaler."""


def _matches(kind: str, value: Any) -> bool:
	"""Vrai quand value relève du type JSON kind ; un booléen n'est ni un entier ni un nombre."""
	if kind == "object":
		return isinstance(value, dict)
	if kind == "array":
		return isinstance(value, list)
	if kind == "string":
		return isinstance(value, str)
	if kind == "boolean":
		return isinstance(value, bool)
	if kind == "integer":
		return (isinstance(value, int)) and (not isinstance(value, bool))
	if kind == "number":
		return (isinstance(value, (int, float))) and (not isinstance(value, bool))
	if kind == "null":
		return value is None
	return False


def _reference(schema: dict[str, Any], document: dict[str, Any]) -> dict[str, Any]:
	"""Le schéma désigné par un `$ref` local, ou le schéma lui-même sans `$ref`."""
	reference = schema.get("$ref")
	if reference is None:
		return schema
	name = reference.removeprefix("#/components/schemas/")
	return document["components"]["schemas"][name]


def _object_faults(value: dict[str, Any], schema: dict[str, Any], document: dict[str, Any], at: str) -> list[str]:
	"""Les écarts d'un objet : un champ requis absent, un champ en trop, un champ mal typé."""
	faults = []
	for name in schema.get("required", []):
		if name not in value:
			faults.append(f"{at} : champ requis absent « {name} »")
	properties = schema.get("properties", {})
	extra = schema.get("additionalProperties", MISSING)
	for name, item in value.items():
		if name in properties:
			faults.extend(faults_of(item, properties[name], document, f"{at}.{name}"))
		if (extra is False) and (name not in properties):
			faults.append(f"{at} : champ en trop « {name} »")
		if (isinstance(extra, dict)) and (name not in properties):
			faults.extend(faults_of(item, extra, document, f"{at}.{name}"))
	return faults


def faults_of(value: Any, schema: dict[str, Any], document: dict[str, Any], at: str = "$") -> list[str]:
	"""Les écarts d'une valeur JSON contre un schéma : vide quand la valeur le respecte."""
	resolved = _reference(schema, document)
	if "anyOf" in resolved:
		for alternative in resolved["anyOf"]:
			if faults_of(value, alternative, document, at) == []:
				return []
		return [f"{at} : aucune des alternatives ne convient"]
	kind = resolved.get("type")
	if (kind is not None) and (not _matches(kind, value)):
		return [f"{at} : type « {kind} » attendu"]
	if "enum" in resolved:
		if value not in resolved["enum"]:
			return [f"{at} : valeur hors de enum"]
		return []
	faults = []
	if (kind == "object") and (isinstance(value, dict)):
		faults.extend(_object_faults(value, resolved, document, at))
	if (kind == "array") and (isinstance(value, list)):
		for index, item in enumerate(value):
			faults.extend(faults_of(item, resolved.get("items", {}), document, f"{at}[{index}]"))
	return faults

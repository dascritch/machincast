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


def open_objects(schema: dict[str, Any], document: dict[str, Any], at: str) -> list[str]:
	"""Les objets ouverts d'un schéma : un objet sans `additionalProperties` laisse entrer n'importe quel champ."""
	resolved = _reference(schema, document)
	faults = []
	if (resolved.get("type") == "object") and ("additionalProperties" not in resolved):
		faults.append(f"{at} : objet ouvert")
	for name, item in resolved.get("properties", {}).items():
		faults.extend(open_objects(item, document, f"{at}.{name}"))
	extra = resolved.get("additionalProperties")
	if isinstance(extra, dict):
		faults.extend(open_objects(extra, document, f"{at}.*"))
	if "items" in resolved:
		faults.extend(open_objects(resolved["items"], document, f"{at}[]"))
	for alternative in resolved.get("anyOf", []):
		faults.extend(open_objects(alternative, document, at))
	return faults


def _anyof_faults(
	old: dict[str, Any], new: dict[str, Any], before_doc: dict[str, Any], after_doc: dict[str, Any], at: str
) -> list[str]:
	"""Les alternatives retirées d'un schéma `anyOf`."""
	faults = []
	for alternative in old["anyOf"]:
		kept = False
		for candidate in new.get("anyOf", []):
			if _schema_faults(alternative, candidate, before_doc, after_doc, at) == []:
				kept = True
		if not kept:
			faults.append(f"{at} : alternative retirée")
	return faults


def _scalar_faults(old: dict[str, Any], new: dict[str, Any], at: str) -> list[str]:
	"""Les changements incompatibles d'un schéma simple : type, format, valeurs enum."""
	faults = []
	if (old.get("type") is not None) and (old.get("type") != new.get("type")):
		faults.append(f"{at} : type changé")
	if (old.get("format") is not None) and (old.get("format") != new.get("format")):
		faults.append(f"{at} : format changé")
	for value in old.get("enum", []):
		if value not in new.get("enum", []):
			faults.append(f"{at} : valeur enum retirée")
	return faults


def _object_breaking(
	old: dict[str, Any], new: dict[str, Any], before_doc: dict[str, Any], after_doc: dict[str, Any], at: str
) -> list[str]:
	"""Les changements incompatibles d'un objet : un champ retiré, un champ devenu requis, un objet rouvert."""
	faults = []
	for name, item in old.get("properties", {}).items():
		if name not in new.get("properties", {}):
			faults.append(f"{at} : champ retiré « {name} »")
		else:
			faults.extend(_schema_faults(item, new["properties"][name], before_doc, after_doc, f"{at}.{name}"))
	for name in new.get("required", []):
		if name not in old.get("required", []):
			faults.append(f"{at} : champ devenu requis « {name} »")
	if (old.get("additionalProperties") is False) and (new.get("additionalProperties") is not False):
		faults.append(f"{at} : objet rouvert")
	return faults


def _schema_faults(
	before: dict[str, Any], after: dict[str, Any], before_doc: dict[str, Any], after_doc: dict[str, Any], at: str
) -> list[str]:
	"""Les évolutions incompatibles d'un schéma de réponse, de l'ancien vers le nouveau."""
	old = _reference(before, before_doc)
	new = _reference(after, after_doc)
	if "anyOf" in old:
		return _anyof_faults(old, new, before_doc, after_doc, at)
	faults = _scalar_faults(old, new, at)
	if old.get("type") == "object":
		faults.extend(_object_breaking(old, new, before_doc, after_doc, at))
	if old.get("type") == "array":
		faults.extend(_schema_faults(old.get("items", {}), new.get("items", {}), before_doc, after_doc, f"{at}[]"))
	return faults


def _operation_faults(
	at: str,
	operation: dict[str, Any],
	current_operation: dict[str, Any],
	before_doc: dict[str, Any],
	after_doc: dict[str, Any],
) -> list[str]:
	"""Les évolutions incompatibles d'une opération : un paramètre ou une réponse retiré, un schéma changé."""
	faults = []
	for parameter in operation.get("parameters", []):
		parameter_fault = _parameter_fault(parameter, current_operation.get("parameters", []), at)
		if parameter_fault is not None:
			faults.append(parameter_fault)
	for code, response in operation.get("responses", {}).items():
		if code not in current_operation.get("responses", {}):
			faults.append(f"{at} {code} : réponse retirée")
		else:
			before_schema = response.get("content", {}).get("application/json", {}).get("schema", {})
			after_schema = (
				current_operation["responses"][code].get("content", {}).get("application/json", {}).get("schema", {})
			)
			faults.extend(_schema_faults(before_schema, after_schema, before_doc, after_doc, f"{at} {code}"))
	return faults


def _path_faults(
	path: str,
	operations: dict[str, Any],
	after_operations: dict[str, Any],
	before_doc: dict[str, Any],
	after_doc: dict[str, Any],
) -> list[str]:
	"""Les évolutions incompatibles des opérations d'un chemin."""
	faults = []
	for method, operation in operations.items():
		at = f"{method.upper()} {path}"
		if method not in after_operations:
			faults.append(f"{at} : opération retirée")
		else:
			faults.extend(_operation_faults(at, operation, after_operations[method], before_doc, after_doc))
	return faults


def breaking_changes(before_doc: dict[str, Any], after_doc: dict[str, Any]) -> list[str]:
	"""Les évolutions incompatibles d'un document OpenAPI v1 : un chemin, une opération, un paramètre, une
	réponse ou un champ retiré, un type changé, un champ devenu requis. Un ajout compatible ne compte pas."""
	faults = []
	for path, operations in before_doc.get("paths", {}).items():
		if path not in after_doc.get("paths", {}):
			faults.append(f"chemin retiré {path}")
		else:
			faults.extend(_path_faults(path, operations, after_doc["paths"][path], before_doc, after_doc))
	return faults


def _parameter_fault(parameter: dict[str, Any], current: list[dict[str, Any]], at: str) -> str | None:
	"""L'évolution incompatible d'un paramètre : retiré, ou devenu requis."""
	for candidate in current:
		if (candidate.get("name") == parameter.get("name")) and (candidate.get("in") == parameter.get("in")):
			if (candidate.get("required") is True) and (parameter.get("required") is not True):
				return f"{at} : paramètre devenu requis « {parameter.get('name')} »"
			return None
	return f"{at} : paramètre retiré « {parameter.get('name')} »"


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

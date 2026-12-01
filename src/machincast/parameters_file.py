"""L'import des paramètres de machincast.toml en base, à l'installation (https://github.com/dascritch/machincast/issues/123).

Les sections [parameters.<portée>.<nom>] du fichier s'écrivent dans la table parameters (machincast.shared.parameters),
au rôle de l'interface : leurs réglages en clair remplacent ceux de la base, leurs secrets, la sous-section secret,
s'y ajoutent, chiffrés par parameters.key. Puis chaque secret importé est retiré du fichier, remplacé par un commentaire
qui dit quand il est parti en base ; les commentaires et les autres sections restent tels quels. Un nouvel import
reprend les réglages en clair du fichier et garde les secrets déjà importés : le fichier fait foi pour ce qu'il donne.

Sans clé dans le fichier, l'import en crée une, au hasard, de KEY_LENGTH caractères, et l'y écrit d'abord.

C'est ainsi qu'un déploiement par Ansible pose ses secrets : il écrit machincast.toml avec eux, lance ./install.sh, qui
les chiffre en base et les retire du fichier. Le fichier ne s'écrit que s'il est de MachinCast (machincast.created_files).
"""

import secrets
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import psycopg
import tomlkit
from psycopg.rows import TupleRow
from tomlkit.container import Container
from tomlkit.items import Table

from machincast import created_files
from machincast.configuration import Configuration, ImportedParameter
from machincast.i18n import _
from machincast.shared import parameters

KEY_LENGTH = 64
"""La longueur de la clé que crée l'import, en caractères (secrets.token_urlsafe de 48 octets)."""

Connection = psycopg.Connection[TupleRow]


@dataclass(frozen=True)
class Imported:
	"""Ce que l'import a fait : les paramètres écrits en base, les secrets retirés du fichier, et la clé créée."""

	count: int
	removed_secrets: int
	created_key: bool


def _new_key() -> str:
	return secrets.token_urlsafe(48)


def _table(document: Any, *names: str) -> Any:
	found = document
	for name in names:
		found = found[name]
	return found


def _without_secrets(secret: Table, day: date) -> Table:
	"""La sous-section secret, chaque secret remplacé à sa place par un commentaire ; ses commentaires gardés."""
	body = Container(True)
	for key, item in secret.value.body:
		if key is None:
			body.append(None, item)
		else:
			body.append(
				None,
				tomlkit.comment(
					_("{key} : stored encrypted in the database on {day}, removed from this file").format(
						key=key.key, day=day.isoformat()
					)
				),
			)
	return Table(body, secret.trivia, is_aot_element=False)


def _remove_secrets(document: tomlkit.TOMLDocument, imported: tuple[ImportedParameter, ...], day: date) -> int:
	removed = 0
	for parameter in imported:
		if parameter.secret != {}:
			entry = _table(document, "parameters", parameter.scope, parameter.name)
			entry["secret"] = _without_secrets(entry["secret"], day)
			removed += len(parameter.secret)
	return removed


def _add_key(document: tomlkit.TOMLDocument, key: str) -> None:
	if "parameters" not in document:
		document.add("parameters", tomlkit.table())
	section = document["parameters"]
	assert isinstance(section, Table)
	section.add(tomlkit.comment(_("The key that encrypts the secrets in the database: keep it, never share it.")))
	section.add("key", key)


def import_parameters(connection: Connection, configuration: Configuration, day: date) -> Imported:
	"""Importe les paramètres du fichier de configuration dans la base de la connexion, dans une transaction, puis
	retire leurs secrets du fichier ; crée d'abord la clé si le fichier n'en a pas. Le fichier n'est écrit qu'une fois
	la base à jour : si elle échoue, il reste tel quel, et l'import peut se relancer."""
	path: Path = configuration.path
	created_files.check(path)
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	key = configuration.parameters.key
	created_key = key is None
	if key is None:
		key = _new_key()
		_add_key(document, key)
	imported = configuration.parameters.imported
	with connection.transaction():
		for parameter in imported:
			parameters.write(connection, (parameter.scope, parameter.name), parameter.public, parameter.secret, key)
	removed = _remove_secrets(document, imported, day)
	if (created_key) or (removed > 0):
		created_files.write_text(path, tomlkit.dumps(document))
	return Imported(count=len(imported), removed_secrets=removed, created_key=created_key)

"""L'import des paramètres de machincast.toml en base, à l'installation et au démarrage de Machin player et de
Machin interface (https://github.com/dascritch/machincast/issues/123).

Les sections [parameters.<portée>.<nom>] du fichier s'écrivent dans la table parameters (machincast.shared.parameters) :
leurs réglages en clair remplacent ceux de la base, leurs secrets, la sous-section secret, s'y ajoutent, chiffrés par
parameters.key. Seul s'importe un paramètre absent de la base, ou dont la ligne est plus ancienne que le fichier : un
canal réglé dans l'interface après la dernière modification du fichier garde ses réglages.

Puis chaque secret du fichier est retiré, remplacé par un commentaire qui dit quand il est parti en base ; les
commentaires et les autres sections restent tels quels. Les paramètres du fichier sont alors marqués à jour en base,
pour que le fichier ainsi réécrit ne les rende pas plus anciens que lui. Un fichier que le programme ne peut pas écrire
garde ses secrets, et le journal dit de lancer ./install.sh.

Sans clé dans le fichier, l'installation en crée une, au hasard, de KEY_LENGTH caractères, et l'y écrit d'abord ; au
démarrage d'un programme, seuls les réglages en clair s'importent, et le journal le dit.

C'est ainsi qu'un déploiement par Ansible pose ses secrets : il écrit machincast.toml avec eux, lance ./install.sh, qui
les chiffre en base et les retire du fichier. Le fichier ne s'écrit que s'il est de MachinCast (machincast.created_files).
"""

import logging
import os
import secrets
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import psycopg
import tomlkit
from psycopg.rows import TupleRow
from tomlkit.container import Container
from tomlkit.items import Table

from machincast import created_files
from machincast.configuration import Configuration, ImportedParameter
from machincast.database import Role, open_connection
from machincast.i18n import _
from machincast.shared import parameters, queries

log = logging.getLogger(__name__)

KEY_LENGTH = 64
"""La longueur de la clé que crée l'import, en caractères (secrets.token_urlsafe de 48 octets)."""

Connection = psycopg.Connection[TupleRow]


@dataclass(frozen=True)
class Imported:
	"""Ce que l'import a fait : les paramètres écrits en base, les secrets retirés du fichier, et la clé créée."""

	count: int
	removed_secrets: int
	created_key: bool
	kept_secrets: int = 0
	"""Les secrets laissés dans le fichier, que le programme ne peut pas écrire, ou sans clé pour les chiffrer."""
	missing_key: bool = False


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


def writable(path: Path) -> bool:
	"""Le programme peut-il réécrire le fichier de configuration ?"""
	try:
		created_files.check(path)
	except created_files.NotCreatedByMachinCast:
		return False
	return os.access(path, os.W_OK)


def _fresh(
	connection: Connection, imported: tuple[ImportedParameter, ...], modified: datetime
) -> list[ImportedParameter]:
	"""Les paramètres du fichier absents de la base, ou dont la ligne est plus ancienne que le fichier."""
	dates = {}
	for scope, name, updated_at in queries.parameter_dates(connection):
		dates[(str(scope), str(name))] = updated_at
	found = []
	for parameter in imported:
		saved = dates.get((parameter.scope, parameter.name))
		if (not isinstance(saved, datetime)) or (modified > saved):
			found.append(parameter)
	return found


def _secret_count(imported: tuple[ImportedParameter, ...]) -> int:
	count = 0
	for parameter in imported:
		count += len(parameter.secret)
	return count


def import_parameters(
	connection: Connection, configuration: Configuration, day: date, *, create_key: bool = True
) -> Imported:
	"""Importe les paramètres du fichier plus récents que la base, dans une transaction, puis retire du fichier les
	secrets, si le programme peut l'écrire ; avec create_key, crée d'abord la clé si le fichier n'en a pas. Le fichier
	n'est écrit qu'une fois la base à jour : si elle échoue, il reste tel quel, et l'import peut se relancer."""
	path: Path = configuration.path
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	modified = datetime.fromtimestamp(path.stat().st_mtime).astimezone()
	can_write = writable(path)
	key = configuration.parameters.key
	created_key = False
	if (key is None) and (create_key) and (can_write):
		key = _new_key()
		_add_key(document, key)
		created_key = True
	imported = configuration.parameters.imported
	with connection.transaction():
		fresh = _fresh(connection, imported, modified)
		for parameter in fresh:
			secret: dict[str, Any] = {}
			if key is not None:
				secret = parameter.secret
			parameters.write(connection, (parameter.scope, parameter.name), parameter.public, secret, key)
	secret_count = _secret_count(imported)
	if (key is None) or (not can_write):
		return Imported(len(fresh), 0, created_key, kept_secrets=secret_count, missing_key=key is None)
	removed = _remove_secrets(document, imported, day)
	if (created_key) or (removed > 0):
		created_files.write_text(path, tomlkit.dumps(document))
		with connection.transaction():
			for parameter in imported:
				queries.touch_parameter(connection, parameter.scope, parameter.name)
	return Imported(count=len(fresh), removed_secrets=removed, created_key=created_key)


def reread(connection: Connection, configuration: Configuration, day: date) -> None:
	"""Au démarrage d'un programme : importe les paramètres du fichier plus récents que la base, sans créer de clé ;
	une erreur est consignée au journal, sans arrêter le programme."""
	if configuration.parameters.imported == ():
		return
	try:
		imported = import_parameters(connection, configuration, day, create_key=False)
	except (psycopg.Error, OSError, parameters.WrongSecretKey) as error:
		log.warning(_("parameters of {path} not reread: {error}").format(path=configuration.path, error=error))
		return
	if imported.count > 0:
		log.info(_("{count} parameters reread from {path}").format(count=imported.count, path=configuration.path))
	warn_kept_secrets(configuration.path, imported)


def warn_kept_secrets(path: Path, imported: Imported) -> None:
	"""Dit au journal pourquoi des secrets restent dans le fichier, et quoi faire."""
	if imported.kept_secrets == 0:
		return
	if imported.missing_key:
		log.warning(
			_(
				"no key parameters.key in {path}: the secrets of the file are not imported; run ./install.sh, which"
				" writes one"
			).format(path=path)
		)
		return
	log.warning(
		_(
			"secrets of the parameters imported, but still in {path}, which this program cannot write: run"
			" ./install.sh to remove them"
		).format(path=path)
	)


def reread_at_start(configuration: Configuration, role: Role, day: date) -> None:
	"""Relit les paramètres du fichier dans la base de production, au rôle du programme qui démarre."""
	if configuration.parameters.imported == ():
		return
	database = configuration.database
	try:
		with open_connection(database.socket, database.production, role) as connection:
			reread(connection, configuration, day)
	except psycopg.Error as error:
		log.warning(_("parameters of {path} not reread: {error}").format(path=configuration.path, error=error))

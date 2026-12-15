"""Les plugins virtuels : des fonctions du cœur que l'on active ou que l'on masque
(https://github.com/dascritch/machincast/issues/374).

Un plugin virtuel est un répertoire de plugins/ dont le manifest.json dit « virtual » : vrai. Il n'a ni src/ ni
register : la fonction reste dans le cœur, qui lit l'état du plugin avant de l'offrir (enabled). Sa documentation reste
liée à la documentation générale, et la structure de la base ne change pas : les tables qu'il utilise restent dans le
schéma du cœur.

Un plugin virtuel est désactivé par défaut. Mais si des entrées en base le concernent, il ne peut pas l'être :
- USAGES donne, pour chaque plugin virtuel, la fonction qui compte ses entrées ; le cœur l'y inscrit (register_usage) ;
- locked rend la raison qui empêche de le désactiver, sinon None ;
- activate_used l'active dans le fichier de configuration quand il a des entrées, à la migration du schéma
  (Machin installation migrate et Machin maintenance-db).
"""

import logging
from collections.abc import Callable

import psycopg
import tomlkit
import tomlkit.items
from psycopg.rows import TupleRow

from machincast import plugins
from machincast.configuration import Configuration
from machincast.i18n import _

log = logging.getLogger(__name__)

Connection = psycopg.Connection[TupleRow]
Count = Callable[[Connection], int]

USAGES: dict[str, Count] = {}
"""Pour chaque plugin virtuel, ce qui compte ses entrées en base."""


def register_usage(name: str, count: Count) -> None:
	"""Inscrit la fonction qui compte les entrées en base du plugin virtuel."""
	USAGES[name] = count


def is_virtual(configuration: Configuration, name: str) -> bool:
	"""Le plugin du répertoire est-il virtuel ?"""
	for found in plugins.discover(plugins.directory(configuration)):
		if (found.name == name) and (found.manifest is not None):
			return found.manifest.virtual
	return False


def enabled(configuration: Configuration, name: str) -> bool:
	"""La fonction est-elle offerte ? Oui si le plugin est dans [plugins] enabled, sans charger quoi que ce soit."""
	return name in configuration.plugins.enabled


def used(connection: Connection, name: str) -> int:
	"""Le nombre d'entrées en base du plugin virtuel ; zéro s'il n'en compte pas."""
	count = USAGES.get(name)
	if count is None:
		return 0
	return count(connection)


def locked(connection: Connection, name: str) -> str | None:
	"""La raison qui empêche de désactiver le plugin virtuel, ou None : des entrées en base le concernent."""
	entries = used(connection, name)
	if entries == 0:
		return None
	return _("entries using it: {count}; it cannot be disabled").format(count=entries)


def to_enable(configuration: Configuration, connection: Connection) -> list[str]:
	"""Les plugins virtuels du répertoire qui ont des entrées en base et ne sont pas dans [plugins] enabled."""
	added = []
	for found in plugins.discover(plugins.directory(configuration)):
		virtual_found = (found.manifest is not None) and (found.manifest.virtual)
		if (virtual_found) and (not enabled(configuration, found.name)) and (used(connection, found.name) > 0):
			added.append(found.name)
	return added


def activate_used(configuration: Configuration, connection: Connection) -> list[str]:
	"""Ajoute à [plugins] enabled du fichier les plugins virtuels du répertoire qui ont des entrées en base et n'y sont
	pas encore ; rend leurs noms. Le reste du fichier reste tel quel, commentaires compris."""
	added = to_enable(configuration, connection)
	if added == []:
		return added
	path = configuration.path
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	if "plugins" not in document:
		document.add("plugins", tomlkit.table())
	section = document["plugins"]
	assert isinstance(section, tomlkit.items.Table)
	names = tomlkit.array()
	names.extend([*configuration.plugins.enabled, *added])
	section["enabled"] = names
	path.write_text(tomlkit.dumps(document), encoding="utf-8")
	for name in added:
		log.info(_("plugin “{name}” enabled: entries use it").format(name=name))
	return added

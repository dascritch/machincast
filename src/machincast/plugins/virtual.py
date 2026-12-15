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


def _no_entry(_connection: Connection) -> int:
	return 0


def used(connection: Connection, name: str) -> int:
	"""Le nombre d'entrées en base du plugin virtuel ; zéro s'il n'en compte pas."""
	return USAGES.get(name, _no_entry)(connection)


def locked(connection: Connection, name: str) -> str | None:
	"""La raison qui empêche de désactiver le plugin virtuel, ou None : des entrées en base le concernent."""
	try:
		entries = used(connection, name)
	except psycopg.Error:
		entries = 0
	if entries == 0:
		return None
	return _("entries using it: {count}; it cannot be disabled").format(count=entries)


def to_enable(configuration: Configuration, connection: Connection) -> list[str]:
	"""Les plugins virtuels du répertoire qui ont des entrées en base et ne sont pas dans [plugins] enabled."""
	present = {found.name for found in plugins.discover(plugins.directory(configuration))}
	wanted = [name for name in USAGES if (name in present) and (name not in configuration.plugins.enabled)]
	return [name for name in wanted if used(connection, name) > 0]


def activate_used(configuration: Configuration, connection: Connection) -> list[str]:
	"""Ajoute à [plugins] enabled du fichier les plugins virtuels du répertoire qui ont des entrées en base et n'y sont
	pas encore ; rend leurs noms. Le reste du fichier reste tel quel, commentaires compris."""
	added = to_enable(configuration, connection)
	if added == []:
		return added
	path = configuration.path
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	section = document.setdefault("plugins", tomlkit.table())
	assert isinstance(section, tomlkit.items.Table)
	names = tomlkit.array()
	names.extend([*configuration.plugins.enabled, *added])
	section["enabled"] = names
	path.write_text(tomlkit.dumps(document), encoding="utf-8")
	log.info(_("plugins enabled, entries use them: {names}").format(names=", ".join(added)))
	return added

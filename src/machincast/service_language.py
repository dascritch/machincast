"""La langue des services (https://github.com/dascritch/machincast/issues/855).

Machin player, Machin cast et Machin webserver tournent sous des comptes de service, dont la session a pu être installée dans une autre
langue que celle de la radio : le technicien n'a pas toujours les compétences pour la changer. La clé service.language de
la configuration, réglée dans « Paramètres du service… » de l'interface, donne la leur. Les textes traduits à l'import
des modules se lisent avant la configuration, dont le chemin ne se connaît qu'après l'analyse des options : le service se
relance donc une fois, avec LANGUAGE, la plus forte des variables de langue (machincast.i18n). Le relancement garde le
même processus, ses arguments et son environnement, et ne se répète jamais.

Machin interface suit la langue de la session de son compte : le technicien la choisit dans son bureau.
"""

import os
import sys
from collections.abc import Callable, Mapping, Sequence

from machincast import i18n
from machincast.configuration import SYSTEM_LANGUAGE

SERVICES = frozenset({"Machin_player", "Machin_cast", "Machin_webserver"})
"""Les binaires qui suivent service.language."""


def relaunch(
	executable: str,
	language: str,
	*,
	environment: Mapping[str, str] = os.environ,
	arguments: Sequence[str] = sys.orig_argv,
	execute: Callable[..., object] = os.execvpe,
) -> bool:
	"""Relance ce processus dans la langue du service, sans retour quand il se relance ; faux, sans rien faire, pour un
	autre binaire, une langue « system », ou celle que sa session parle déjà : le service relancé la trouve dans
	LANGUAGE, et ne se relance donc jamais deux fois."""
	if (executable not in SERVICES) or (language == SYSTEM_LANGUAGE) or (i18n.language(environment) == language):
		return False
	command = list(arguments)
	execute(command[0], command, {**environment, "LANGUAGE": language})
	return True

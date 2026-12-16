"""Point d'entrée de Machin_prepare (https://github.com/dascritch/machincast/issues/372).

Une application graphique, indépendante de l'interface : elle pose les premiers réglages d'une installation neuve dans
machincast.toml (langue des services, nom de la radio, plugins du scénario d'usage). Seuls les scénarios qui ont des banques touchent la base
de production, pour y créer ces banques et leur fil musical. Sans affichage graphique, elle s'arrête avec le code 1.
"""

import argparse
import logging
from collections.abc import Sequence
from typing import TYPE_CHECKING

import psycopg

from machincast import cli, plugins, service
from machincast.configuration import Configuration
from machincast.database import Role, open_connection
from machincast.i18n import _
from machincast.interface.__main__ import available_display
from machincast.prepare import choices, creation
from machincast.prepare.scenarios import SKIP

if TYPE_CHECKING:
	from machincast.prepare.wizard import Setup

EXECUTABLE = "Machin_prepare"
DESCRIPTION = _("MachinCast preparation of a new installation: language, name of the radio and use case.")

FAILURE_CODE = 1

log = logging.getLogger("machincast.prepare")


def run(configuration: Configuration, _options: argparse.Namespace) -> int:
	"""Montre l'assistant, puis écrit ses choix ; le code de sortie."""
	if not available_display():
		log.error(_("no graphical display: Machin prepare cannot show its window"))
		return FAILURE_CODE
	# PySide6 n'est importé qu'ici : l'aide et les erreurs de configuration restent disponibles sans affichage.
	from machincast.interface.application import application
	from machincast.prepare.wizard import PrepareWizard

	qt = application(EXECUTABLE)
	wizard = PrepareWizard(configuration.service.language, configuration.metadata.public_text, setup(configuration))
	code = 0
	if (wizard.exec()) and (wizard.choices().scenario != SKIP):
		code = apply(configuration, wizard.choices())
	qt.quit()
	return code


def setup(configuration: Configuration) -> "Setup":
	"""Ce que l'assistant lit de l'installation : les plugins que l'on peut activer, ceux déjà activés, les sorties son
	du fichier de configuration et l'état du service de diffusion."""
	from machincast.prepare.wizard import PluginInfo, Setup

	manifests = [found.manifest for found in plugins.discover(plugins.directory(configuration)) if found.manifest]
	audio = configuration.audio
	return Setup(
		tuple(PluginInfo(m.name, m.localised("name"), m.virtual_output) for m in manifests),
		configuration.plugins.enabled,
		audio.output,
		audio.device,
		audio.preview,
		service.read_state(),
	)


def apply(configuration: Configuration, chosen: choices.Choices) -> int:
	"""Crée en base ce que le scénario demande, puis écrit machincast.toml : une base injoignable ne laisse rien
	d'écrit, l'installateur relance Machin prepare ; le code de sortie."""
	if chosen.scenario.banks:
		database = configuration.database
		try:
			with open_connection(database.socket, database.production, Role.INTERFACE) as connection:
				creation.create(connection, chosen)
		except psycopg.Error as error:
			log.error(_("database error: {error}").format(error=error))
			return FAILURE_CODE
	choices.write(configuration.path, chosen, configuration.plugins.enabled)
	return 0


def main(arguments: Sequence[str] | None = None) -> int:
	return cli.launch(EXECUTABLE, DESCRIPTION, arguments, run)


if __name__ == "__main__":
	raise SystemExit(main())

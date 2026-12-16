"""Point d'entrée de Machin_prepare (https://github.com/dascritch/machincast/issues/372).

Une application graphique, indépendante de l'interface : elle pose les premiers réglages d'une installation neuve dans
machincast.toml (langue des services, nom de la radio, plugins du scénario d'usage), sans base de données. Sans
affichage graphique, elle s'arrête avec le code 1.
"""

import argparse
import logging
from collections.abc import Sequence

from machincast import cli
from machincast.configuration import Configuration
from machincast.i18n import _
from machincast.interface.__main__ import available_display
from machincast.prepare import choices
from machincast.prepare.scenarios import SKIP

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
	wizard = PrepareWizard(configuration.service.language, configuration.metadata.public_text)
	if (wizard.exec()) and (wizard.choices().scenario != SKIP):
		choices.write(configuration.path, wizard.choices(), configuration.plugins.enabled)
	qt.quit()
	return 0


def main(arguments: Sequence[str] | None = None) -> int:
	return cli.launch(EXECUTABLE, DESCRIPTION, arguments, run)


if __name__ == "__main__":
	raise SystemExit(main())

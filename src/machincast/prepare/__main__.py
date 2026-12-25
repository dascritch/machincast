"""Point d'entrée de Machin_prepare (https://github.com/dascritch/machincast/issues/372).

Une application graphique, indépendante de l'interface : elle pose les premiers réglages d'une installation neuve dans
machincast.toml (langue des services, nom de la radio, plugins du scénario d'usage). Seuls les scénarios qui ont des banques touchent la base
de production, pour y créer ces banques et leur fil musical. Sans affichage graphique, elle s'arrête avec le code 1.
"""

import argparse
import logging
import subprocess
from collections.abc import Sequence
from typing import TYPE_CHECKING

from machincast import cli, created_files, plugins, service
from machincast.configuration import Configuration, load
from machincast.i18n import _
from machincast.interface.__main__ import available_display
from machincast.prepare import choices, creation, recovery
from machincast.prepare.prepare_postgres import PostgresRepository
from machincast.prepare.prepare_repository import RepositoryError
from machincast.prepare.scenarios import RECOVERED, SKIP

if TYPE_CHECKING:
	from machincast.prepare.wizard import Setup

EXECUTABLE = "Machin_prepare"
DESCRIPTION = _("MachinCast preparation of a new installation: language, name of the radio and use case.")

FAILURE_CODE = 1

log = logging.getLogger("machincast.prepare")


def own_options(analyser: argparse.ArgumentParser) -> None:
	"""Les options de Machin prepare : « --reset », « --if-new » et « --test »."""
	analyser.add_argument(
		"--reset",
		action="store_true",
		help=_("empty the database and machincast.toml before the questions (dangerous: nothing is kept)"),
	)

	analyser.add_argument(
		"--if-new",
		action="store_true",
		help=_("do nothing, quietly, unless the installation is new (used by install.sh)"),
	)

	analyser.add_argument(
		"--test",
		action="store_true",
		help=_("try the questions without changing anything: neither the database nor machincast.toml is written"),
	)


def _recovery(configuration: Configuration) -> recovery.Recovery:
	return recovery.Recovery(configuration, PostgresRepository(configuration))


def confirm_password() -> bool:
	"""Le mot de passe de l'installateur, demandé par sudo dans le terminal."""
	return subprocess.run(["sudo", "-k", "-v"], check=False).returncode == 0


def reset(configuration: Configuration) -> int:
	"""Vide la base et machincast.toml, après le mot de passe de l'installateur si le service est installé pour la
	production ; le code de sortie."""
	if (service.read_state().installed) and (not confirm_password()):
		log.error(_("reset refused: the password was not confirmed"))
		return FAILURE_CODE
	try:
		_recovery(configuration).start_over()
		recovery.blank_parameters(configuration.path)
	except (RepositoryError, created_files.NotCreatedByMachinCast) as error:
		log.error(_("reset failed: {error}").format(error=error))
		return FAILURE_CODE
	return 0


def run(configuration: Configuration, options: argparse.Namespace) -> int:
	"""Montre l'assistant, puis écrit ses choix, sauf en mode test ; le code de sortie."""
	if (options.test) and (options.reset):
		log.error(_("--test and --reset do not go together: --reset changes the database"))
		return FAILURE_CODE
	if (options.if_new) and (not _recovery(configuration).fresh()):
		return 0
	if (options.reset) and (reset(configuration) != 0):
		return FAILURE_CODE
	if options.reset:
		configuration = load(configuration.path)
	if not available_display():
		log.error(_("no graphical display: Machin prepare cannot show its window"))
		return FAILURE_CODE
	# PySide6 n'est importé qu'ici : l'aide et les erreurs de configuration restent disponibles sans affichage.
	from machincast.interface.application import application
	from machincast.interface.sound_cards_gstreamer import GStreamerSoundCards
	from machincast.prepare.wizard import PrepareWizard

	qt = application(EXECUTABLE)
	wizard = PrepareWizard(
		configuration.service.language,
		configuration.metadata.public_text,
		setup(configuration, test=options.test),
		sound_cards=GStreamerSoundCards(),
	)
	code = 0
	if (wizard.exec()) and (wizard.choices().scenario != SKIP):
		code = conclude(configuration, wizard.choices(), test=options.test)

	qt.quit()
	return code


def conclude(configuration: Configuration, chosen: choices.Choices, *, test: bool) -> int:
	"""Écrit les choix, ou, en mode test, dit seulement ce qui serait créé ; le code de sortie."""
	if not test:
		return apply(configuration, chosen)
	plan = creation.plan(chosen)
	log.info(
		_("test: nothing written; banks: {banks}; events: {events}").format(
			banks=", ".join(bank.name for bank in plan.banks), events=", ".join(event.name for event in plan.events)
		)
	)
	return 0


def _resumption(configuration: Configuration, *, test: bool) -> recovery.Resumption | None:
	"""La reprise offerte : à blanc en mode test, sinon celle d'une installation neuve."""
	if test:
		return recovery.Rehearsal()
	return _recovery(configuration).offered()


def setup(configuration: Configuration, *, test: bool = False) -> "Setup":
	"""Ce que l'assistant lit de l'installation : les plugins que l'on peut activer, ceux déjà activés, les sorties son
	du fichier de configuration et l'état du service de diffusion."""
	from machincast.prepare.wizard import PluginInfo, Setup

	valid = [
		(found.directory, found.manifest)
		for found in plugins.discover(plugins.directory(configuration))
		if found.manifest is not None
	]
	audio = configuration.audio
	return Setup(
		plugins=tuple(
			PluginInfo(
				name=m.name,
				title=m.localised("name"),
				virtual_output=m.virtual_output,
				version=str(m.version),
				description=m.localised("description"),
				requires=tuple(m.requires.plugins),
				directory=directory,
			)
			for directory, m in valid
		),
		enabled=configuration.plugins.enabled,
		output=audio.output,
		on_air=audio.device,
		preview=audio.preview,
		service=service.read_state(),
		resumption=_resumption(configuration, test=test),
	)


def apply(configuration: Configuration, chosen: choices.Choices) -> int:
	"""Crée en base ce que le scénario demande, puis écrit machincast.toml : une base injoignable ne laisse rien
	d'écrit, l'installateur relance Machin prepare ; le code de sortie."""
	if chosen.scenario.banks:
		try:
			creation.create(PostgresRepository(configuration), chosen)
		except RepositoryError as error:
			log.error(_("database error: {error}").format(error=error))
			return FAILURE_CODE
	enabled = configuration.plugins.enabled
	if chosen.scenario == RECOVERED:
		enabled = load(configuration.path).plugins.enabled
	choices.write(configuration.path, chosen, enabled)
	return 0


def main(arguments: Sequence[str] | None = None) -> int:
	return cli.launch(EXECUTABLE, DESCRIPTION, arguments, run, own_options)


if __name__ == "__main__":
	raise SystemExit(main())

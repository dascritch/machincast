"""Point d'entrée de Machin_indexer.

Parcours des répertoires des banques (https://github.com/dascritch/machincast/issues/9), puis vérification
des sonores (https://github.com/dascritch/machincast/issues/7), en indexation rapide par défaut ou en audit
complet (https://github.com/dascritch/machincast/issues/69). Avec --window, l'indexation montre son journal dans une
fenêtre, ligne par ligne : c'est ainsi que l'interface la lance, dans un processus à part
(https://github.com/dascritch/machincast/issues/120). Avec --sound, seul ce sonore est vérifié, sans parcours des
répertoires, sans verrou et sans document d'audit : c'est ainsi que Machin player fait analyser le prochain sonore
qu'il va jouer (https://github.com/dascritch/machincast/issues/181). Avec --reset-fades, rien n'est indexé : les fondus
réglés sur les sonores s'effacent (https://github.com/dascritch/machincast/issues/1225).
"""

import argparse
import logging
from collections.abc import Callable, Sequence

import psycopg
from psycopg.rows import TupleRow

from machincast import priority
from machincast.cli import INVALID_CONFIGURATION_CODE, launch
from machincast.configuration import Configuration, Database
from machincast.database import Role, open_connection
from machincast.i18n import _, counted
from machincast.indexer import EXECUTABLE, audit, queries
from machincast.indexer.check import report_text
from machincast.indexer.decoding import UnavailableDecoder
from machincast.indexer.indexer import ONGOING_CODE, OngoingIndexing, index, index_sound
from machincast.interface.__main__ import available_display
from machincast.runs import Recording

DESCRIPTION = _("Checks the sounds and indexes the bank directories.")

FAILURE_CODE = 1
RECORDING = Recording(role=Role.INDEXING, when=lambda options: (options.sound is None) and (not options.reset_fades))
"""Le démarrage et la fin de l'indexation, dans le log (https://github.com/dascritch/machincast/issues/341) : pas ceux
de la vérification d'un seul sonore, que Machin player demande avant chaque sonore qu'il va jouer, ni de l'effacement des
fondus, qui n'indexe rien : le statut des indexations se compte depuis le dernier démarrage."""

# Nom explicite : lancé par python -m, ce module s'appelle __main__, hors du journal « machincast ».
log = logging.getLogger("machincast.indexer")

Connection = psycopg.Connection[TupleRow]


def own_options(analyser: argparse.ArgumentParser) -> None:
	"""Les options de Machin indexer : audit complet, --force, --window et --sound."""
	analyser.add_argument(
		"--full-audit",
		action="store_true",
		help=_("decodes all sounds; by default, the quick indexing only decodes the sounds in preview"),
	)
	analyser.add_argument(
		"--force",
		action="store_true",
		help=_(
			"with --full-audit, also decodes the sounds already audited at the same silence threshold, "
			"whose file has not changed since; without it, the full audit skips them"
		),
	)
	analyser.add_argument(
		"--window",
		action="store_true",
		help=_("shows the indexing log in a window, line by line, as the interface launches it"),
	)
	analyser.add_argument(
		"--sound",
		type=int,
		metavar="N",
		help=_(
			"only checks sound N, without scanning the directories nor writing an audit document; with "
			"--full-audit, its file is decoded unless it was already audited, unchanged, at the same "
			"threshold"
		),
	)
	analyser.add_argument(
		"--reset-fades",
		action="store_true",
		help=_(
			"indexes nothing: erases the fades set on the sounds, or only on sound N with --sound, which then "
			"follow their bank and the service settings"
		),
	)


def run(configuration: Configuration, options: argparse.Namespace) -> int:
	"""Lance l'indexation, en une fenêtre (--window), pour un seul sonore (--sound) ou sur toutes les banques, ou efface
	les fondus (--reset-fades) ; le code de sortie."""
	database = configuration.database
	if options.reset_fades:
		return reset_fades(configuration, options)
	if (options.sound is not None) and (options.window):
		log.error(_("--sound is not used with --window"))
		return INVALID_CONFIGURATION_CODE
	if (options.force) and (not options.full_audit):
		log.error(_("--force is only used with --full-audit"))
		return INVALID_CONFIGURATION_CODE
	if options.sound is not None:
		return check_sound(configuration, options.sound, full_audit=options.full_audit, force=options.force)
	if options.window:
		if not available_display():
			log.error(_("--window needs a graphical display: without one, run Machin indexer without --window"))
			return FAILURE_CODE
		# PySide6 n'est importé qu'ici : sans --window, l'indexation ne demande aucun affichage graphique.
		from machincast.interface.indexing_log import launch_window

		return launch_window(
			database.socket,
			database.production,
			full_audit=options.full_audit,
			silence_threshold=configuration.silences.threshold,
			force=options.force,
			blank=configuration.blank_cards,
		)
	start = audit.CLOCK.now()

	def index_all(connection: Connection) -> int:
		report = index(
			connection,
			full_audit=options.full_audit,
			silence_threshold=configuration.silences.threshold,
			force=options.force,
			blank=configuration.blank_cards,
		)
		log.info(report_text(report))
		audit.produce(report.anomalies, report_text(report), start)
		return 0

	return _in_production(database, index_all)


def _in_production(database: Database, work: Callable[[Connection], int]) -> int:
	"""Fait ce travail en base de production, au rôle de l'indexeur ; le code de sortie, une erreur dite au journal."""
	try:
		with open_connection(database.socket, database.production, Role.INDEXING) as connection:
			return work(connection)
	except psycopg.OperationalError as error:
		log.error(
			_("database unreachable ({production} through {socket}): {error}").format(
				production=database.production, socket=database.socket, error=error
			)
		)
		return FAILURE_CODE
	except psycopg.Error as error:
		log.error(_("database error: {error}").format(error=error))
		return FAILURE_CODE
	except UnavailableDecoder as error:
		log.error(_("check interrupted: {error}").format(error=error))
		return FAILURE_CODE
	except OngoingIndexing as error:
		log.error(_("indexing refused: {error}").format(error=error))
		return ONGOING_CODE


def reset_fades(configuration: Configuration, options: argparse.Namespace) -> int:
	"""Efface les fondus réglés sur les sonores, ou sur un seul (https://github.com/dascritch/machincast/issues/1225)."""
	if (options.full_audit) or (options.force) or (options.window):
		log.error(_("--reset-fades is only used alone, or with --sound"))
		return INVALID_CONFIGURATION_CODE

	def reset(connection: Connection) -> int:
		with connection.transaction():
			count = queries.reset_fades(connection, options.sound)
		log.info(counted("fades erased on {count} sound", "fades erased on {count} sounds", count))
		return 0

	return _in_production(configuration.database, reset)


def check_sound(configuration: Configuration, sound: int, *, full_audit: bool, force: bool = False) -> int:
	"""Ce sonore seulement, s'il est un fichier : sans verrou, comme la vérification des fichiers ajoutés depuis
	l'interface, car une indexation en cours peut le vérifier aussi sans dommage. Sans bilan non plus : le verdict du
	sonore a déjà sa ligne (https://github.com/dascritch/machincast/issues/1000)."""

	def check(connection: Connection) -> int:
		with connection.transaction():
			file = queries.is_file(connection, sound)
		if not file:
			log.error(_("sound {sound}: unknown, or not a file").format(sound=sound))
			return FAILURE_CODE
		index_sound(
			connection,
			sound,
			full_audit=full_audit,
			silence_threshold=configuration.silences.threshold,
			force=force,
		)
		return 0

	return _in_production(configuration.database, check)


def main(arguments: Sequence[str] | None = None) -> int:
	"""Lancé en commande, ses arguments lus sur la ligne de commande, Machin indexer passe en tâche de fond : il laisse
	la main à Machin player, même lancé par lui pour l'analyse d'un sonore (https://github.com/dascritch/machincast/issues/514)."""
	if arguments is None:
		priority.to_background()
	return launch(EXECUTABLE, DESCRIPTION, arguments, run, own_options, recording=RECORDING)


if __name__ == "__main__":
	raise SystemExit(main())

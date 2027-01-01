"""L'export d'une simulation en son (https://github.com/dascritch/machincast/issues/107, spec § 5.5) : un fichier Ogg Vorbis,
MP3 ou M4A, à diffuser en secours quand le site émetteur n'a plus le réseau.

L'onglet Simulation de Machin interface le lance dans un processus à part, sur le montage que la simulation a écrit
(machincast.shared.montage) :

	python -m machincast.player.simulation_audio --config machincast.toml simulation.json secours.ogg --rate 192

C'est une tâche de fond, qui s'efface devant la diffusion (machincast.priority) ; sa sortie standard en compte la part
faite, comme --progress pour une simulation.

Un fichier sonore n'est jamais écrit ni remplacé (https://github.com/dascritch/machincast/issues/96) : l'export est un nouveau
fichier, et n'est jamais dans le répertoire d'une banque. Il s'écrit d'abord à côté, sous un nom provisoire, et ne prend
son nom qu'une fois fini : un export arrêté ou en erreur ne laisse rien.
"""

import argparse
import logging
import os
import signal
import sys
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path
from types import FrameType

import psycopg

from machincast import admin_queries, priority
from machincast.cli import launch
from machincast.configuration import Configuration
from machincast.database import Role, open_connection
from machincast.i18n import N_, _
from machincast.player.mixdown import RATE, Mixdown, refusal
from machincast.player.mixdown_gstreamer import GStreamerSounds
from machincast.player.progress import Progress
from machincast.protection import create_sound
from machincast.shared import montage
from machincast.shared.montage import Montage
from machincast.shared.sound_formats import DEFAULT_RATE, RATES, encoder
from machincast.sound_writer import EncodingFailed, SoundWriter

EXECUTABLE = "Machin_simulation_audio"
DESCRIPTION = N_("Exports the sound of a simulation")
FAILURE_CODE = 1
STOPPED_CODE = 128 + signal.SIGTERM

log = logging.getLogger("machincast.player")


def own_options(analyser: argparse.ArgumentParser) -> None:
	analyser.add_argument("montage", type=Path, help=_("the .json output of the simulation"))
	analyser.add_argument("destination", type=Path, help=_("the new .ogg, .mp3 or .m4a file"))
	analyser.add_argument("--rate", type=int, choices=RATES, default=DEFAULT_RATE, help=_("average rate, in kb/s"))


def _bank_directories(configuration: Configuration) -> list[Path]:
	database = configuration.database
	with open_connection(database.socket, database.production, Role.INTERFACE) as connection:
		return [Path(str(directory)) for (directory,) in admin_queries.bank_directories(connection)]


def _stop(_signal: int, _frame: FrameType | None) -> None:
	"""SIGTERM arrête l'export comme une fin ordinaire : le fichier provisoire s'efface."""
	raise SystemExit(STOPPED_CODE)


def export(played: Montage, destination: Path, rate: int, progress: Callable[[datetime], None]) -> int:
	"""Exporte le montage dans ce nouveau fichier ; le nombre de sonores illisibles. Lève EncodingFailed ou OSError."""
	temporary = destination.with_name(f".{destination.name}.{os.getpid()}.partiel")
	temporary.open("xb").close()
	mixdown = Mixdown(played, GStreamerSounds())
	try:
		file = SoundWriter(temporary, encoder(destination.suffix.lower(), rate), RATE)
		try:
			mixdown.into(file, progress)
		finally:
			file.close()
		create_sound(temporary, destination)
	finally:
		# fichier de MachinCast : le fichier provisoire de cet export, qui n'a pas abouti.
		temporary.unlink(missing_ok=True)
	return mixdown.unreadable


def run(configuration: Configuration, options: argparse.Namespace) -> int:
	"""Exporte le montage demandé, en tâche de fond ; le code de sortie."""
	priority.to_background()
	signal.signal(signal.SIGTERM, _stop)
	destination = options.destination.absolute()
	try:
		reason = refusal(destination, _bank_directories(configuration))
		if reason is not None:
			log.error(reason)
			return FAILURE_CODE
		played = montage.read(options.montage.read_text(encoding="utf-8"))
		export(played, destination, options.rate, Progress(played.start, played.end))
	except (psycopg.Error, OSError, EncodingFailed) as error:
		log.error(_("export impossible: {error}").format(error=error))
		return FAILURE_CODE
	log.info(_("output: {path}").format(path=destination))
	return 0


def main(arguments: Sequence[str] | None = None) -> int:
	return launch(EXECUTABLE, DESCRIPTION, arguments, run, own_options)


if __name__ == "__main__":
	sys.exit(main())

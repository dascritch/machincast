"""Point d'entrée de Machin_cast (https://github.com/dascritch/machincast/issues/1120) : il suit l'antenne jusqu'à SIGTERM
ou Ctrl-C."""

import argparse
import os
import signal
import sys
import threading
from collections.abc import Sequence
from functools import partial

from machincast import audio, plugins, runs
from machincast.cast import follow
from machincast.cast.silence import Ear, Silence
from machincast.cli import launch
from machincast.clock import SystemClock
from machincast.configuration import Configuration
from machincast.database import Role
from machincast.i18n import _
from machincast.listening.level_gstreamer import GStreamerLevels
from machincast.runs import Recording

EXECUTABLE = "Machin_cast"
DESCRIPTION = _("Follows the antenna, and tells it to the plugins that send it elsewhere.")
RECORDING = Recording(role=Role.CAST)
LEVEL_INTERVAL = 0.25
"""Secondes entre deux niveaux de l'antenne : quatre par relève suffisent à guetter un blanc."""


def run(outdated: threading.Event, configuration: Configuration, _options: argparse.Namespace) -> int:
	audio.identify(audio.STREAMING, EXECUTABLE)
	stopping = threading.Event()
	for number in (signal.SIGTERM, signal.SIGINT):
		signal.signal(number, lambda *_received: stopping.set())
	active = plugins.active()
	silence = Silence(
		Ear(GStreamerLevels(audio.SILENCE_WATCH, LEVEL_INTERVAL), configuration.audio),
		configuration.dead_air,
		SystemClock(),
		partial(runs.note, configuration.database, Role.CAST),
		active.points.notify,
	)
	return follow(configuration, active.points, active.live, stopping, outdated, silence)


def main(arguments: Sequence[str] | None = None) -> int:
	"""Se relance sur place, avec les mêmes arguments, quand la configuration a changé : le même processus, pour systemd
	comme pour Machin trial."""
	outdated = threading.Event()
	code = launch(EXECUTABLE, DESCRIPTION, arguments, partial(run, outdated), recording=RECORDING)
	if outdated.is_set():
		os.execvp(sys.orig_argv[0], sys.orig_argv)
	return code


if __name__ == "__main__":
	raise SystemExit(main())

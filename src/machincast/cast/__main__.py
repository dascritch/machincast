"""Point d'entrée de Machin_cast (https://github.com/dascritch/machincast/issues/1120) : il suit l'antenne jusqu'à SIGTERM
ou Ctrl-C."""

import argparse
import signal
import threading
from collections.abc import Sequence

from machincast import plugins
from machincast.cast import follow
from machincast.cli import launch
from machincast.configuration import Configuration
from machincast.database import Role
from machincast.i18n import _
from machincast.runs import Recording

EXECUTABLE = "Machin_cast"
DESCRIPTION = _("Follows the antenna, and tells it to the plugins that send it elsewhere.")
RECORDING = Recording(role=Role.PLAYBACK)


def run(configuration: Configuration, _options: argparse.Namespace) -> int:
	stopping = threading.Event()
	for number in (signal.SIGTERM, signal.SIGINT):
		signal.signal(number, lambda *_received: stopping.set())
	active = plugins.active()
	return follow(configuration, active.points, active.live, stopping)


def main(arguments: Sequence[str] | None = None) -> int:
	return launch(EXECUTABLE, DESCRIPTION, arguments, run, recording=RECORDING)


if __name__ == "__main__":
	raise SystemExit(main())

"""La fenêtre du plugin « push », menu « Plugins » de Machin interface (https://github.com/dascritch/machincast/issues/123,
point « interface.plugin_window »).

Deux onglets : les publications (machincast_push.publications_tab), ce qu'on envoie et quand, et les destinations
(machincast_push.destinations_tab), où et comment ; une ligne de résultat, sous les onglets, dit ce que la dernière action
a donné. Les envois d'essai partent dans des fils, sans figer la fenêtre : leur résultat revient par Answers.
"""

import json
import socket
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QLabel, QTabWidget, QVBoxLayout, QWidget

from machincast.clock import Clock, SystemClock
from machincast.configuration import Configuration
from machincast_push.pushing import Connection
from machincast_push.texts import t

NAME = "push"
STATE_TIMEOUT = 1.0
LONGEST_STATE = 1_000_000
"""La plus longue ligne d'état lue de la socket d'état, en octets."""


def read_state(path: Path) -> dict[str, Any] | None:
	"""Le dernier état que publie Machin player, première ligne de sa socket d'état ; None s'il ne diffuse pas."""
	received = b""
	try:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
			client.settimeout(STATE_TIMEOUT)
			client.connect(str(path))
			while (b"\n" not in received) and (len(received) < LONGEST_STATE):
				chunk = client.recv(65536)
				if chunk == b"":
					break
				received += chunk
	except OSError:
		return None
	try:
		found = json.loads(received.split(b"\n", 1)[0])
	except ValueError:
		return None
	if isinstance(found, dict):
		return found
	return None


class Answers(QObject):
	"""Le résultat d'un envoi, rendu à la fenêtre depuis le fil qui l'a fait."""

	sent = Signal(str)


class Shared:
	"""Ce que les deux onglets partagent : la configuration, la base, l'horloge, la clé des secrets, et la ligne de
	résultat."""

	def __init__(
		self, configuration: Configuration, connect: Callable[[], Connection], clock: Clock, result: QLabel
	) -> None:
		self.configuration = configuration
		self.open_base = connect
		self.clock = clock
		self.key = configuration.parameters.key
		self.result = result
		self.answers = Answers(result)
		self.answers.sent.connect(self.tell)

	def tell(self, text: str) -> None:
		self.result.setText(text)


class PushWindow(QWidget):
	def __init__(
		self,
		configuration: Configuration,
		connect: Callable[[], Connection],
		parent: QWidget | None = None,
		clock: Clock | None = None,
	) -> None:
		super().__init__(parent)
		from machincast_push.destinations_tab import DestinationsTab
		from machincast_push.publications_tab import PublicationsTab

		self.setObjectName(NAME)
		explanation = QLabel(
			t(
				"A publication is the documents to push, and when; a destination, where and how to send them. At each"
				" change of event or title, Machin player renders the documents of each enabled publication, and sends"
				" to each of its destinations those that changed. The secrets are encrypted in the database."
			),
			self,
		)
		explanation.setWordWrap(True)
		self.result = QLabel(self)
		self.result.setObjectName("result")
		self.result.setWordWrap(True)
		self.shared = Shared(configuration, connect, (clock) or (SystemClock()), self.result)
		self.tabs = QTabWidget(self)
		self.publications = PublicationsTab(self.shared, self.tabs)
		self.destinations = DestinationsTab(self.shared, self.tabs)
		self.destinations.saved.connect(self.publications.reload_destinations)
		self.tabs.addTab(self.publications, t("Publications"))
		self.tabs.addTab(self.destinations, t("Destinations"))
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(explanation)
		arrangement.addWidget(self.tabs)
		arrangement.addWidget(self.result)

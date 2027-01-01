"""Ce que les onglets de la fenêtre du plugin « push » partagent (machincast_push.window) : la configuration, le dépôt, les
modes d'envoi, les ordres à Machin cast et la ligne de résultat."""

import threading
from collections.abc import Callable, Mapping
from typing import Any

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QLabel, QMessageBox

from machincast.clock import Clock
from machincast.configuration import Configuration, InvalidConfiguration, load
from machincast.plugins.repository import Opener
from machincast.shared.cast_orders import Ask, NotDone
from machincast_push.push_repository import PushRepository
from machincast_push.texts import t
from machincast_push.transports import Transports


class Answers(QObject):
	"""La réponse à un ordre, rendue à la fenêtre depuis le fil qui l'attendait."""

	notified = Signal(str, bool)
	"""Un résultat à ne pas manquer, et s'il est un échec."""


def said(answer: Mapping[str, Any]) -> str:
	"""Ce qu'a donné un envoi, d'après la réponse de Machin cast."""
	if answer["success"]:
		return t("Sent: {reason}").format(reason=answer["reason"])
	return t("Not sent: {reason}").format(reason=answer["reason"])


class Shared:
	"""Ce que les onglets partagent : la configuration, le dépôt, les modes d'envoi, l'horloge, la clé des secrets, et
	la ligne de résultat."""

	def __init__(
		self,
		configuration: Configuration,
		open_push: Opener[PushRepository],
		transports: Transports,
		ask: Ask,
		clock: Clock,
		result: QLabel,
		*,
		popups: bool = True,
	) -> None:
		self.configuration = configuration
		self.open_push = open_push
		self.transports = transports
		self.ask = ask
		self.waiting: list[threading.Thread] = []
		"""Les fils des ordres donnés à Machin cast."""
		self.clock = clock
		self.key = configuration.parameters.key
		self.result = result
		self.popups = popups
		"""Les fenêtres qui disent un résultat important ; aucune dans les scénarios, qui lisent la ligne de résultat."""
		self.answers = Answers(result)
		self.answers.notified.connect(self._notified)

	def tell(self, text: str) -> None:
		self.result.setText(text)

	def order(self, order: Mapping[str, Any], told: Callable[[dict[str, Any]], object]) -> None:
		"""Donne un ordre à Machin cast ; told reçoit sa réponse, dans un fil à part. Un ordre qui n'a pas été suivi, par
		Machin cast ou par « push », se dit dans une fenêtre."""
		self.tell(t("Sending…"))

		def run() -> None:
			try:
				answer = self.ask(order)
				if "error" in answer:
					raise NotDone(answer["error"])
				told(answer)
			except NotDone as error:
				self.answers.notified.emit(t("Not sent: {reason}").format(reason=error), True)

		thread = threading.Thread(target=run, name="push order", daemon=True)
		self.waiting.append(thread)
		thread.start()

	def _notified(self, text: str, failure: bool) -> None:  # noqa: FBT001  # signal de Qt, qui passe ses valeurs par position
		self.notify(text, failure=failure)

	def notify(self, text: str, *, failure: bool) -> None:
		"""Un résultat à ne pas manquer, comme un essai ou un refus : dans la ligne de résultat, et une fenêtre."""
		self.tell(text)
		if not self.popups:
			return
		if failure:
			QMessageBox.warning(self.result.window(), t("Push"), text)
		else:
			QMessageBox.information(self.result.window(), t("Push"), text)

	def current_key(self) -> str | None:
		"""La clé des secrets, relue de machincast.toml : celle que ./install.sh a écrite après l'ouverture de
		l'interface compte aussi."""
		try:
			found = load(self.configuration.path).parameters.key
		except (InvalidConfiguration, OSError):
			return self.key
		if found is not None:
			self.key = found
		return self.key

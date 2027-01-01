"""La fenêtre du plugin « push », menu « Plugins » de Machin interface (https://github.com/dascritch/machincast/issues/123,
point « interface.plugin_window »).

Trois onglets : les alertes (machincast_push.alerts_tab), qui prévenir d'un incident, et quand ; les destinations (machincast_push.destinations_tab), où et comment envoyer, puis les publications
(machincast_push.publications_tab), ce qu'on envoie, quand, et à quelles destinations ; une ligne de résultat, sous les onglets, dit ce que la dernière action
a donné. Elle n'envoie rien : Machin cast fait les essais et les renvois qu'elle ordonne (machincast_push.orders,
https://github.com/dascritch/machincast/issues/1153). Chaque ordre attend sa réponse dans un fil, sans figer la fenêtre.
"""

import threading
from collections.abc import Callable, Mapping
from typing import Any

from PySide6.QtCore import QObject, Qt, Signal
from PySide6.QtWidgets import QDialog, QLabel, QMessageBox, QVBoxLayout, QWidget

from machincast.clock import Clock, SystemClock
from machincast.configuration import Configuration, InvalidConfiguration, load
from machincast.interface import scrolling
from machincast.interface.tab_widget import TabWidget
from machincast.plugins.repository import Opener
from machincast.shared.cast_orders import Ask, NotDone
from machincast_push.push_repository import PushRepository
from machincast_push.texts import t
from machincast_push.transports import Transports

NAME = "push"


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


class PushWindow(QWidget):
	def __init__(
		self,
		configuration: Configuration,
		open_push: Opener[PushRepository],
		transports: Transports,
		ask: Ask,
		parent: QWidget | None = None,
		clock: Clock | None = None,
		*,
		popups: bool = True,
	) -> None:
		super().__init__(parent)
		from machincast_push.alerts_tab import AlertsTab
		from machincast_push.destinations_tab import DestinationsTab
		from machincast_push.publications_tab import PublicationsTab

		self.setObjectName(NAME)
		self.explanation = QLabel(
			t(
				"A destination is where and how to send; a publication, the documents to push, when, and to which"
				" destinations. At each change of event or title, MachinCast renders the documents of each enabled"
				" publication, and sends to each of its destinations those that changed. The secrets are encrypted in"
				" the database."
			),
			self,
		)
		self.explanation.setWordWrap(True)
		self.result = QLabel(self)
		self.result.setObjectName("result")
		self.result.setWordWrap(True)
		# Une adresse ou une empreinte que donne un essai se copie.
		self.result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
		self.shared = Shared(
			configuration, open_push, transports, ask, (clock) or (SystemClock()), self.result, popups=popups
		)
		self.tabs = TabWidget(self)
		self.destinations = DestinationsTab(self.shared, self.tabs)
		self.publications = PublicationsTab(self.shared, self.tabs)
		self.alerts = AlertsTab(self.shared, self.tabs)
		self.awaited = False
		"""Un contact demandé par l'onglet « Alertes » se règle : une fois enregistré, cet onglet revient."""
		self.destinations.saved.connect(self._destination_saved)
		self.alerts.saved.connect(self.publications.take)
		self.alerts.asked.connect(self._new_contact)
		self.alerts.edited.connect(self._edit_contact)
		self.alerts.tested.connect(self._test_contact)
		self.tabs.addTab(self.alerts, t("Alerts"))
		# Puis les destinations, où envoyer, et les publications, qui les choisissent.
		self.tabs.addTab(self.destinations, t("Destinations"))
		self.tabs.addTab(self.publications, t("Publications"))
		self.tabs.currentChanged.connect(self._shown)
		self.explanation.hide()
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.explanation)
		arrangement.addWidget(self.tabs)
		arrangement.addWidget(self.result)

	def _shown(self, index: int) -> None:
		"""L'onglet « Alertes » relit ce que les deux autres ont pu changer, et a sa propre explication."""
		shown = self.tabs.widget(index) is self.alerts
		self.explanation.setHidden(shown)
		if shown:
			self.awaited = False
			self.alerts.reload(self.destinations.current_name())

	def _new_contact(self, mode: str) -> None:
		if self.destinations.ask_name(mode):
			self.awaited = True
			self.tabs.setCurrentWidget(self.destinations)

	def _destination_saved(self) -> None:
		self.publications.reload_destinations()
		if self.awaited:
			self.tabs.setCurrentWidget(self.alerts)

	def _edit_contact(self, name: str) -> None:
		self.destinations.choose(name)
		self.tabs.setCurrentWidget(self.destinations)

	def _test_contact(self, name: str) -> None:
		self.destinations.choose(name)
		self.destinations.test_destination()


def alone(content: PushWindow, parent: QWidget | None) -> QDialog:
	"""La fenêtre du plugin, ouverte d'elle-même, sans passer par le menu « Plugins »."""
	dialog = QDialog(parent)
	dialog.setWindowTitle(t("Push"))
	QVBoxLayout(dialog).addWidget(content)
	scrolling.Fitted(dialog)
	return dialog

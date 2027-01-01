"""La fenêtre du plugin « push », menu « Plugins » de Machin interface (https://github.com/dascritch/machincast/issues/123,
point « interface.plugin_window »).

Trois onglets : les alertes (machincast_push.alerts_tab), qui prévenir d'un incident, et quand ; les destinations
(machincast_push.destinations_tab), où et comment envoyer ; puis les publications (machincast_push.publications_tab), ce qu'on
envoie, quand, et à quelles destinations. Ils partagent machincast_push.sharing, et une ligne de résultat, sous eux, dit ce que
la dernière action a donné. La fenêtre n'envoie rien : Machin cast fait les essais et les renvois qu'elle ordonne
(machincast_push.orders, https://github.com/dascritch/machincast/issues/1153). Chaque ordre attend sa réponse dans un fil, sans
figer la fenêtre.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QLabel, QVBoxLayout, QWidget

from machincast.clock import Clock, SystemClock
from machincast.configuration import Configuration
from machincast.interface import scrolling
from machincast.interface.tab_widget import TabWidget
from machincast.plugins.repository import Opener
from machincast.shared.cast_orders import Ask
from machincast_push.alerts_tab import AlertsTab
from machincast_push.destinations_tab import DestinationsTab
from machincast_push.publications_tab import PublicationsTab
from machincast_push.push_repository import PushRepository
from machincast_push.sharing import Shared
from machincast_push.texts import t
from machincast_push.transports import Transports

NAME = "push"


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

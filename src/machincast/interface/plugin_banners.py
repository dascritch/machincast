"""Le bandeau des plugins, au-dessus des onglets (https://github.com/dascritch/machincast/issues/822).

Un plugin y met un message qui ne peut pas attendre qu'on ouvre sa fenêtre, comme l'échec d'un stream : le point
BANNERS, demandé toutes les POLL millisecondes, lui fait répondre la liste des textes à montrer, un par ligne. Une
réponse qui n'est pas une liste est laissée. Le bandeau disparaît quand aucun plugin n'a rien à dire. Il a le même
liseré orange que celui des connexions à valider (machincast.interface.remote_connections).
"""

import itertools

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from machincast import plugins

BANNERS = "interface.banners"
"""Le point des messages que les plugins montrent au-dessus des onglets."""
POLL = 1000
"""Millisecondes entre deux demandes aux plugins."""
OUTLINE = "QFrame#plugin_banners { border: 2px solid #ef6c00; border-radius: 4px; }"
"""Orange, lisible sur un thème clair comme sombre, comme le bandeau des connexions à valider."""


class PluginBanners(QFrame):
	"""Les messages des plugins."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("plugin_banners")
		self.setStyleSheet(OUTLINE)
		self.text = QLabel(self)
		self.text.setObjectName("plugin_banner_text")
		self.text.setWordWrap(True)
		QVBoxLayout(self).addWidget(self.text)
		self.shown: list[str] = []
		"""Les messages montrés, une ligne chacun."""
		self.setVisible(False)
		self.timer = QTimer(self)
		self.timer.setInterval(POLL)
		self.timer.timeout.connect(self.refresh)
		self.timer.start()

	def _asked(self) -> list[str]:
		"""Les messages de chaque plugin abonné ; une réponse qui n'est pas une liste est laissée."""
		answers = [answer for _plugin, answer in plugins.active().points.collect(BANNERS, {})]
		lists = [answer for answer in answers if isinstance(answer, list)]
		return [str(text) for text in itertools.chain.from_iterable(lists)]

	def refresh(self) -> None:
		"""Redemande les messages aux plugins."""
		self.shown = self._asked()
		self.text.setText("\n".join(self.shown))
		self.setVisible(self.shown != [])

"""Le bandeau des plugins, au-dessus des onglets (https://github.com/dascritch/machincast/issues/822).

Un plugin y met un message qui ne peut pas attendre qu'on ouvre sa fenêtre, comme l'échec d'un stream : le point
BANNERS, demandé toutes les POLL millisecondes, lui fait répondre la liste des textes à montrer, un par ligne. Le
bandeau disparaît quand aucun plugin n'a rien à dire. Il a le même liseré orange que celui des connexions à valider
(machincast.interface.remote_connections), et une réponse d'un autre type est consignée, et laissée.
"""

import logging

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget

from machincast import plugins
from machincast.i18n import _

log = logging.getLogger(__name__)

BANNERS = "interface.banners"
"""Le point des messages que les plugins montrent au-dessus des onglets."""
POLL = 1000
"""Millisecondes entre deux demandes aux plugins."""
OUTLINE = "QFrame#plugin_banners { border: 2px solid #ef6c00; border-radius: 4px; }"
"""Orange, lisible sur un thème clair comme sombre, comme le bandeau des connexions à valider."""


def _texts(answer: object) -> list[str] | None:
	"""Les textes de la réponse d'un plugin, ou None si ce n'est pas une liste de textes."""
	if not isinstance(answer, list):
		return None
	texts = []
	for text in answer:
		if not isinstance(text, str):
			return None
		texts.append(text)
	return texts


class PluginBanners(QFrame):
	"""Les messages des plugins."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("plugin_banners")
		self.setStyleSheet(OUTLINE)
		self.arrangement = QVBoxLayout(self)
		self.labels: list[QLabel] = []
		self.shown: list[str] = []
		self.setVisible(False)
		self.timer = QTimer(self)
		self.timer.setInterval(POLL)
		self.timer.timeout.connect(self.refresh)
		self.timer.start()

	def _asked(self) -> list[str]:
		"""Les messages de chaque plugin abonné."""
		found = []
		for plugin, answer in plugins.active().points.collect(BANNERS, {}):
			texts = _texts(answer)
			if texts is None:
				log.error(_("plugin “{plugin}”: a list of texts is expected for the banner").format(plugin=plugin))
			else:
				found.extend(texts)
		return found

	def refresh(self) -> None:
		"""Redemande les messages aux plugins ; le bandeau ne bouge que s'ils ont changé."""
		found = self._asked()
		if found == self.shown:
			return
		self.shown = found
		for label in self.labels:
			label.deleteLater()
		self.labels = []
		for text in found:
			label = QLabel(text, self)
			label.setObjectName("plugin_banner_text")
			label.setWordWrap(True)
			self.arrangement.addWidget(label)
			self.labels.append(label)
		self.setVisible(found != [])

	def texts(self) -> list[str]:
		"""Les messages montrés, pour les scénarios."""
		return list(self.shown)

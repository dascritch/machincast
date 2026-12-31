"""Le bandeau des plugins, au-dessus des onglets (https://github.com/dascritch/machincast/issues/822).

Un plugin y met un message qui ne peut pas attendre qu'on ouvre sa fenêtre, comme l'échec d'un stream : le point
BANNERS, demandé toutes les POLL millisecondes, lui fait répondre la liste des messages à montrer, un par ligne : un
texte, ou un Banner, qui porte aussi des boutons (https://github.com/dascritch/machincast/issues/828). Une réponse qui n'est
pas une liste est laissée. Le bandeau disparaît quand aucun plugin n'a rien à dire. Il a le même liseré orange que celui
des connexions à valider (machincast.interface.remote_connections).
"""

import itertools
from collections.abc import Callable
from dataclasses import dataclass

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from machincast import plugins

BANNERS = "interface.banners"
"""Le point des messages que les plugins montrent au-dessus des onglets."""
POLL = 1000
"""Millisecondes entre deux demandes aux plugins."""
OUTLINE = "QFrame#plugin_banners { border: 2px solid #ef6c00; border-radius: 4px; }"
"""Orange, lisible sur un thème clair comme sombre, comme le bandeau des connexions à valider."""


@dataclass(frozen=True)
class Banner:
	"""Un message, et ses boutons : leur texte, et ce que fait leur clic. Le plugin répond les mêmes fonctions tant que le
	message reste : un message qui change se redessine, et perdrait un clic en cours."""

	text: str
	buttons: tuple[tuple[str, Callable[[], None]], ...] = ()


def _banner(answer: object) -> Banner:
	if isinstance(answer, Banner):
		return answer
	return Banner(str(answer))


class PluginBanners(QFrame):
	"""Les messages des plugins."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("plugin_banners")
		self.setStyleSheet(OUTLINE)
		self.arrangement = QVBoxLayout(self)
		self.shown: list[Banner] = []
		"""Les messages montrés, une ligne chacun."""
		self.lines: list[QWidget] = []
		self.setVisible(False)
		self.timer = QTimer(self)
		self.timer.setInterval(POLL)
		self.timer.timeout.connect(self.refresh)
		self.timer.start()

	def _asked(self) -> list[Banner]:
		"""Les messages de chaque plugin abonné ; une réponse qui n'est pas une liste est laissée."""
		answers = [answer for _plugin, answer in plugins.active().points.collect(BANNERS, {})]
		lists = [answer for answer in answers if isinstance(answer, list)]
		return [_banner(answer) for answer in itertools.chain.from_iterable(lists)]

	def refresh(self) -> None:
		"""Redemande les messages aux plugins ; les mêmes ne se redessinent pas."""
		asked = self._asked()
		if asked == self.shown:
			return
		self.shown = asked
		for line in self.lines:
			line.hide()
			line.deleteLater()
		self.lines = [self._line(banner) for banner in asked]
		self.setVisible(asked != [])

	def _line(self, banner: Banner) -> QWidget:
		line = QWidget(self)
		row = QHBoxLayout(line)
		row.setContentsMargins(0, 0, 0, 0)
		text = QLabel(banner.text, line)
		text.setObjectName("plugin_banner_text")
		text.setWordWrap(True)
		row.addWidget(text, 1)
		for label, act in banner.buttons:
			button = QPushButton(label, line)
			button.clicked.connect(act)
			button.clicked.connect(self.refresh)
			row.addWidget(button)
		self.arrangement.addWidget(line)
		return line

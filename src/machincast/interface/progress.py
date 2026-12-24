"""La progression d'un travail long, sur l'onglet qui le fait (https://github.com/dascritch/machincast/issues/780).

ProgressFrame est l'encadré : le traitement en cours, et la barre qui en montre la part faite. L'onglet Simulation le
pose sur sa table (machincast.interface.simulation).

SavingProgress suit l'enregistrement d'une fiche (machincast.interface.card), qui tient le fil de l'interface : grisée, la
fiche ne se redessine plus. Au-delà de PATIENCE, l'encadré se montre au milieu d'elle, et se dessine chaque fois que
l'enregistrement dit où il en est (follow), entre deux requêtes. Une écriture de milliers de lignes se fait donc par
tranches (slices), assez grandes pour ne pas la ralentir.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime, timedelta

from PySide6.QtCore import QEventLoop, Qt
from PySide6.QtWidgets import QApplication, QFrame, QLabel, QProgressBar, QVBoxLayout, QWidget

from machincast.clock import Clock

FRAME = "QFrame#progress { background: palette(base); border: 1px solid palette(mid); border-radius: 4px; }"
"""Le style de KDE ne dessine pas les cadres simples : celui de l'encadré vient d'ici, aux couleurs du thème."""
BAR_CHARACTERS = 40
"""Largeur de la barre de progression, en caractères moyens."""
PATIENCE = timedelta(seconds=1)
"""Un enregistrement plus court ne montre rien."""
SLICE = 5000
"""Les lignes écrites entre deux dessins de la barre."""
DRAWING = (
	QEventLoop.ProcessEventsFlag.ExcludeUserInputEvents
	| QEventLoop.ProcessEventsFlag.ExcludeSocketNotifiers
	| QEventLoop.ProcessEventsFlag.X11ExcludeTimers
)
"""Dessiner, sous X11 comme sous Wayland, et rien d'autre : ni clavier, ni souris, ni message de Machin player, ni
minuterie, qui liraient la base au milieu de l'enregistrement."""


class ProgressFrame(QFrame):
	"""Un encadré au milieu d'un onglet : ce que l'interface fait, et une barre qui en montre la progression."""

	def __init__(self, text: str, parent: QWidget) -> None:
		super().__init__(parent)
		self.setObjectName("progress")
		self.setStyleSheet(FRAME)
		self.caption = QLabel(text, self)
		self.bar = QProgressBar(self)
		# « 42 % », et non « 42% ».
		self.bar.setFormat(self.bar.format().replace("p", "p "))
		self.bar.setMinimumWidth(BAR_CHARACTERS * self.fontMetrics().averageCharWidth())
		arrangement = QVBoxLayout(self)
		margin = self.fontMetrics().height()
		arrangement.setContentsMargins(margin, margin, margin, margin)
		arrangement.addWidget(self.caption, alignment=Qt.AlignmentFlag.AlignHCenter)
		arrangement.addWidget(self.bar)
		self.hide()

	def show_over(self, tab: QWidget, text: str, done: int, total: int) -> None:
		"""Sur la fenêtre, au milieu de cet onglet, avec ce traitement et sa part faite."""
		self.caption.setText(text)
		self.bar.setRange(0, total)
		self.bar.setValue(done)
		self.adjustSize()
		self.move(tab.mapTo(tab.window(), tab.rect().center()) - self.rect().center())
		self.show()
		self.raise_()


class SavingProgress:
	def __init__(self, card: QWidget, clock: Clock) -> None:
		self.card = card
		self.clock = clock
		self._since: datetime | None = None
		self._frame: ProgressFrame | None = None

	@property
	def ongoing(self) -> bool:
		"""Un enregistrement est en cours."""
		return self._since is not None

	@contextmanager
	def saving(self) -> Iterator[None]:
		"""Le temps d'un enregistrement, réussi ou refusé."""
		self._since = self.clock.now()
		try:
			yield
		finally:
			self._since = None
			if self._frame is not None:
				self._frame.hide()
				self._frame.deleteLater()
				self._frame = None

	def follow(self, text: str, done: int = 1, total: int = 1) -> None:
		"""Le traitement qui commence, et les lignes qu'il a déjà écrites. Jamais au milieu d'une requête : la connexion
		sert à d'autres écrans, que le dessin de la fenêtre peut réveiller."""
		if (self._since is None) or (self.clock.now() - self._since <= PATIENCE):
			return
		if self._frame is None:
			# Sur la fenêtre, et non dans la fiche, qui le griserait avec elle.
			self._frame = ProgressFrame(text, self.card.window())
		self._frame.show_over(self.card, text, done, total)
		QApplication.processEvents(DRAWING)

	def slices[Item](self, text: str, items: list[Item]) -> Iterator[list[Item]]:
		"""Ces éléments par tranches de SLICE ; avant chacune, la barre dit la part déjà faite du traitement."""
		for start in range(0, len(items), SLICE):
			self.follow(text, start, len(items))
			yield items[start : start + SLICE]

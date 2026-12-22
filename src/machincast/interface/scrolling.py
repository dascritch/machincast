"""Un écran plus grand que sa fenêtre défile, plutôt que de couper ses textes
(https://github.com/dascritch/machincast/issues/978).

Qt écrase les textes sur plusieurs lignes et les tableaux d'une fenêtre trop basse, et refuse une fenêtre plus étroite
que ses contrôles, qui sort alors d'un petit écran. scroll() met le contenu d'une page, ou d'une fiche au-dessus de ses
boutons, dans un Scrolling :

- il a toujours la hauteur de ses textes entiers, et défile au-delà de celle de la fenêtre ;
- ses encarts côte à côte passent l'un sous l'autre dans une fenêtre trop étroite pour eux ;
- la molette y fait défiler : elle ne change un champ, une liste ou un curseur que s'il a le focus, pour ne pas régler
  l'antenne en parcourant une fiche.

opening_size() ouvre une fenêtre à la taille de son contenu, dans les limites de l'écran.
"""

from collections.abc import Iterator

from PySide6.QtCore import QEvent, QObject, QSize, Qt, Signal
from PySide6.QtGui import QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
	QAbstractSpinBox,
	QBoxLayout,
	QComboBox,
	QFrame,
	QHBoxLayout,
	QLayoutItem,
	QListView,
	QScrollArea,
	QSlider,
	QStyle,
	QTableView,
	QTreeView,
	QVBoxLayout,
	QWidget,
)

SCREEN_SHARE = 0.95
"""La part de l'écran, au plus, que prend une fenêtre à son ouverture : le bureau garde ses barres."""
TURNED_BY_WHEEL = (QAbstractSpinBox, QComboBox, QSlider)
TABLES = (QListView, QTableView, QTreeView)
TABLE_LINES = 6
"""Les lignes d'un tableau, au moins, titres compris."""


class WheelGuard(QObject):
	"""Laisse la molette aux champs qui ont le focus : sur les autres, elle passe à la zone qui défile. Sans attribut :
	Qt lui passe encore des événements pendant que sa zone se détruit, quand Python a déjà vidé l'objet."""

	def __init__(self, area: QWidget) -> None:
		super().__init__(area)
		area.installEventFilter(self)

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if (event.type() == QEvent.Type.Show) and (watched == self.parent()):
			# À l'affichage : une fiche ajoute des champs après sa construction.
			for field in watched.findChildren(QWidget):
				if isinstance(field, TURNED_BY_WHEEL):
					self._keep(field)
		if (event.type() == QEvent.Type.Wheel) and (isinstance(watched, TURNED_BY_WHEEL)) and (not watched.hasFocus()):
			# Refusé, l'événement passe au parent, jusqu'à la zone qui défile.
			event.ignore()
			return True
		return super().eventFilter(watched, event)

	def _keep(self, field: QWidget) -> None:
		if field.focusPolicy() == Qt.FocusPolicy.WheelFocus:
			field.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
		field.installEventFilter(self)


class Scrolling(QScrollArea):
	rearranged = Signal()
	"""Le contenu a changé : un texte, un encart montré ou caché."""

	def __init__(self, arrangement: QVBoxLayout, parent: QWidget) -> None:
		super().__init__(parent)
		self.setObjectName("scrolling")
		self.setWidgetResizable(True)
		self.setFrameShape(QFrame.Shape.NoFrame)
		# Tab passe d'un champ à l'autre, sans s'arrêter sur la zone elle-même.
		self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
		# Enfant de la page dès sa création, et avant les boutons d'une fiche : Tab et un lecteur d'écran parcourent les
		# champs dans leur ordre, puis les boutons.
		self.content = QWidget(self)
		self.lower()
		self.arrangement = arrangement
		self.content.setLayout(arrangement)
		self.setWidget(self.content)
		self.guard = WheelGuard(self.content)
		# Le fond reste celui de la page.
		self.content.setAutoFillBackground(False)
		self.viewport().setAutoFillBackground(False)

	def _bar_width(self) -> int:
		return self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)

	def sizeHint(self) -> QSize:
		"""La place du contenu entier, barre de défilement comprise : une fenêtre s'ouvre à cette taille."""
		return self.content.sizeHint() + QSize(self._bar_width(), 0)

	def _room(self) -> int:
		"""La largeur du contenu, la barre de défilement montrée ou non : elle ne fait pas changer les encarts de place."""
		margins = self.arrangement.contentsMargins()
		return self.width() - self._bar_width() - margins.left() - margins.right()

	def resizeEvent(self, event: QResizeEvent) -> None:
		self.turn_rows(self._room())
		super().resizeEvent(event)

	def turn_rows(self, room: int) -> None:
		"""Met les encarts de chaque ligne côte à côte si cette largeur suffit à tous, l'un sous l'autre sinon."""
		for item in _items(self.arrangement):
			row = item.layout()
			if isinstance(row, QHBoxLayout):
				_turn(row, room)

	def showEvent(self, event: QShowEvent) -> None:
		"""Les tableaux se préparent à l'affichage : une fiche en ajoute après sa construction."""
		for widget in self.content.findChildren(QWidget):
			# Pas la liste d'un choix, une fenêtre à part.
			if (isinstance(widget, TABLES)) and (widget.window() == self.window()):
				_shrink(widget)
		super().showEvent(event)

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if (event.type() == QEvent.Type.LayoutRequest) and (watched is self.content):
			# Un texte ou un encart a changé : ce qui tenait côte à côte n'y tient peut-être plus.
			self.turn_rows(self._room())
			self.updateGeometry()
			self.rearranged.emit()
		return super().eventFilter(watched, event)


def _shrink(table: QWidget) -> None:
	"""Un tableau, qui défile lui-même, laisse la place aux textes, jusqu'à TABLE_LINES lignes, et prend celle qui
	reste : l'écran ne défile pas pour lui tant qu'il le peut. Sa hauteur, dite dépendre de sa largeur, est pour Qt sa
	hauteur minimale, et non plus les 192 pixels qu'il demande sinon à toute largeur."""
	policy = table.sizePolicy()
	policy.setHeightForWidth(True)
	table.setSizePolicy(policy)
	table.setMinimumHeight(max(table.minimumHeight(), TABLE_LINES * table.fontMetrics().lineSpacing()))


def _items(arrangement: QBoxLayout) -> Iterator[QLayoutItem]:
	for index in range(arrangement.count()):
		item = arrangement.itemAt(index)
		if item is not None:
			yield item


def _turn(row: QHBoxLayout, room: int) -> None:
	needed = -row.spacing()
	for item in _items(row):
		if not item.isEmpty():
			needed += item.sizeHint().width() + row.spacing()
	direction = QBoxLayout.Direction.LeftToRight
	if needed > room:
		direction = QBoxLayout.Direction.TopToBottom
	if row.direction() != direction:
		row.setDirection(direction)


def scroll(page: QWidget, *, foot: bool = False) -> Scrolling:
	"""Fait défiler le contenu de la page ; foot : sauf sa dernière ligne, celle des boutons d'une fiche."""
	arrangement = page.layout()
	assert isinstance(arrangement, QVBoxLayout)
	last = None
	if foot:
		*_, last_item = _items(arrangement)
		last = last_item.layout()
		arrangement.removeItem(last_item)
	scrolling = Scrolling(arrangement, page)
	outer = QVBoxLayout(page)
	if last is None:
		outer.setContentsMargins(0, 0, 0, 0)
		outer.addWidget(scrolling)
		return scrolling
	arrangement.setContentsMargins(0, 0, 0, 0)
	outer.addWidget(scrolling, 1)
	outer.addLayout(last)
	return scrolling


def freeze(page: QWidget) -> None:
	"""La page se lit sans se régler : son contenu est grisé, et défile encore."""
	frozen: QWidget | None = page
	scrolling = page.findChild(QScrollArea)
	if scrolling is not None:
		frozen = scrolling.widget()
	assert frozen is not None
	frozen.setEnabled(False)


def opening_size(window: QWidget) -> QSize:
	"""La taille du contenu entier de la fenêtre, ses encarts côte à côte, sans déborder de l'écran."""
	for scrolling in window.findChildren(Scrolling):
		scrolling.turn_rows(window.screen().availableSize().width())
	return wanted_size(window)


def wanted_size(window: QWidget) -> QSize:
	"""La taille que demande la fenêtre telle qu'elle est, sans déborder de l'écran."""
	return window.sizeHint().boundedTo(window.screen().availableSize() * SCREEN_SHARE)

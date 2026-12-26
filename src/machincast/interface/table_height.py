"""La hauteur d'un tableau : au moins 5 lignes, et une poignée pour l'agrandir
(https://github.com/dascritch/machincast/issues/1032).

Un tableau réduit à une ligne ou deux ne dit pas qu'il en a d'autres. scrolling.prepare donne une poignée à chaque
tableau, arbre ou liste d'un écran qui défile. Elle lui garde la place de LINES lignes entières, en plus de ses titres et
de sa barre de défilement, selon son style et sa police. Tirée, elle change sa hauteur, et la page s'allonge d'autant ; un
double-clic rend la hauteur d'origine. Le tableau ne descend pas sous la place que la page lui laisse. La hauteur choisie
est gardée dans les réglages du compte, avec les colonnes (machincast.interface.columns).

Un tableau seul dans son onglet ou sa fenêtre en suit la taille, sans poignée.
"""

from typing import cast

from PySide6.QtCore import QEvent, QModelIndex, QObject, QRect, Qt
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent, QPalette
from PySide6.QtWidgets import QAbstractItemView, QStyleOptionViewItem, QTableView, QWidget

from machincast.i18n import _
from machincast.interface import columns

LINES = 5
"""Les lignes d'un tableau, au moins."""
THICKNESS = 6
"""Pixels de la poignée, dans l'espace sous le tableau."""
GRIP_WIDTH, GRIP_HEIGHT = 32, 2
"""Pixels du trait qui la montre, en son milieu."""
TIP = _("Drag to change the height of the table; double-click for the original height")
FOLLOWED = (
	QEvent.Type.Show,
	QEvent.Type.Hide,
	QEvent.Type.Move,
	QEvent.Type.Resize,
	QEvent.Type.FontChange,
	QEvent.Type.StyleChange,
)
"""Ce qui change la place du tableau, ou la hauteur de ses lignes."""


def row_height(view: QAbstractItemView) -> int:
	"""La hauteur d'une ligne, même d'un tableau vide."""
	if isinstance(view, QTableView):
		return view.verticalHeader().defaultSectionSize()
	option = QStyleOptionViewItem()
	view.initViewItemOption(option)
	return max(view.itemDelegate().sizeHint(option, QModelIndex()).height(), view.sizeHintForRow(0))


def floor(view: QAbstractItemView) -> int:
	"""La hauteur qui montre LINES lignes entières, sous les titres, qui décalent les lignes ; la barre de défilement
	compte toujours, montrée ou non."""
	titles = view.viewport().y()
	return titles + LINES * row_height(view) + view.horizontalScrollBar().sizeHint().height() + view.frameWidth()


class Handle(QWidget):
	"""La poignée d'un tableau, qui tient sa hauteur et le suit : posée sur la page, elle ne change rien à sa
	disposition."""

	def __init__(self, view: QAbstractItemView, screen: str) -> None:
		"""screen : le nom de l'écran, sous lequel la hauteur est gardée."""
		super().__init__(view.parentWidget())
		self.view = view
		self.page = cast(QWidget, view.parentWidget())
		self.ceiling = view.maximumHeight()
		self.key = f"hauteurs/{screen}/{view.objectName()}"
		self.chosen = int(str(columns.settings().value(self.key, 0)))
		"""La hauteur qu'a voulue l'utilisateur ; 0 sans choix."""
		self._grasp = 0
		"""La hauteur du tableau, moins la place de la souris, quand elle a pris la poignée."""
		self.setCursor(Qt.CursorShape.SplitVCursor)
		self.setToolTip(TIP)
		# Ses titres décalent la zone de ses lignes, un peu après qu'il se montre.
		view.viewport().installEventFilter(self)
		view.installEventFilter(self)
		self.choose(self.chosen)

	def choose(self, height: int) -> None:
		"""Tient la hauteur du tableau, et se place dessous."""
		self.chosen = height
		held = max(floor(self.view), height)
		self.view.setMaximumHeight(max(self.ceiling, held))
		self.view.setMinimumHeight(held)
		place = self.view.geometry()
		top = min(place.bottom() + 1, self.page.height() - THICKNESS)
		self.setGeometry(place.left(), top, place.width(), THICKNESS)
		self.setVisible(not self.view.isHidden())
		self.raise_()

	def eventFilter(self, _watched: QObject, event: QEvent) -> bool:
		if event.type() in FOLLOWED:
			self.choose(self.chosen)
		return False

	def mousePressEvent(self, event: QMouseEvent) -> None:
		self._grasp = self.view.height() - round(event.globalPosition().y())

	def mouseMoveEvent(self, event: QMouseEvent) -> None:
		self.choose(self._grasp + round(event.globalPosition().y()))

	def mouseDoubleClickEvent(self, _event: QMouseEvent) -> None:
		self.choose(0)

	def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
		columns.settings().setValue(self.key, self.chosen)

	def paintEvent(self, _event: QPaintEvent) -> None:
		grip = QRect(0, 0, GRIP_WIDTH, GRIP_HEIGHT)
		grip.moveCenter(self.rect().center())
		with QPainter(self) as painter:
			painter.fillRect(grip, self.palette().color(QPalette.ColorRole.PlaceholderText))

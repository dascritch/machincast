"""La poignée sous un tableau, qui l'agrandit (https://github.com/dascritch/machincast/issues/1032).

Elle est sous chaque tableau d'un écran qui défile (scrolling.prepare) : tirée, elle change la hauteur du tableau, et la
page s'allonge d'autant ; un double-clic rend la hauteur d'origine. Le tableau ne descend pas sous
table_height.LINES lignes, ni sous la place que la page lui laisse. La hauteur choisie est gardée dans les réglages du
compte, avec les colonnes (machincast.interface.columns), sous le nom de la vue ou, sans Columns, celui du tableau.
"""

from PySide6.QtCore import QEvent, QObject, QRect, Qt
from PySide6.QtGui import QMouseEvent, QPainter, QPaintEvent, QPalette
from PySide6.QtWidgets import QAbstractItemView, QListView, QWidget

from machincast.i18n import _
from machincast.interface import columns, table_height

THICKNESS = 6
"""Pixels de la poignée, dans l'espace sous le tableau."""
GRIP_WIDTH, GRIP_HEIGHT = 32, 2
"""Pixels du trait qui la montre, en son milieu."""
GROUP = "hauteurs"
"""Le groupe des hauteurs, dans les réglages des vues."""
TIP = _("Drag to change the height of the table; double-click for the original height")
MOVED = (QEvent.Type.Show, QEvent.Type.Hide, QEvent.Type.Move, QEvent.Type.Resize)


def _name(view: QAbstractItemView) -> str:
	"""Le nom de sa vue, celui du tableau, ou, sans l'un ni l'autre, celui de la classe de son écran."""
	name = view.objectName()
	if not isinstance(view, QListView):
		name = str((columns.header(view).property(columns.PROPERTY)) or (name))
	return (name) or (type(view.window()).__name__)


class Handle(QWidget):
	"""La poignée d'un tableau, qui le suit : posée sur la page, elle ne change rien à sa disposition."""

	def __init__(self, view: QAbstractItemView) -> None:
		super().__init__(view.parentWidget())
		self.view = view
		self.height_ = table_height.hold(view)
		self._grasp = 0
		"""La hauteur du tableau, moins la place de la souris, quand elle a pris la poignée."""
		self.setCursor(Qt.CursorShape.SplitVCursor)
		self.setToolTip(TIP)
		view.installEventFilter(self)
		self.key = f"{GROUP}/{_name(view)}"
		self.height_.choose(int(str(columns.settings().value(self.key, 0))))
		self._follow()

	def eventFilter(self, _watched: QObject, event: QEvent) -> bool:
		if event.type() in MOVED:
			self._follow()
		return False

	def _follow(self) -> None:
		"""Sous le tableau, dans son parent, qui change quand l'écran se met à défiler."""
		page = self.view.parentWidget()
		assert page is not None
		if self.parentWidget() is not page:
			self.setParent(page)
		place = self.view.geometry()
		top = min(place.bottom() + 1, page.height() - THICKNESS)
		self.setGeometry(place.left(), top, place.width(), THICKNESS)
		self.setVisible(not self.view.isHidden())
		self.raise_()

	def _keep(self) -> None:
		columns.settings().setValue(self.key, self.height_.chosen)

	def mousePressEvent(self, event: QMouseEvent) -> None:
		self._grasp = self.view.height() - round(event.globalPosition().y())

	def mouseMoveEvent(self, event: QMouseEvent) -> None:
		self.height_.choose(self._grasp + round(event.globalPosition().y()))

	def mouseReleaseEvent(self, _event: QMouseEvent) -> None:
		self._keep()

	def mouseDoubleClickEvent(self, _event: QMouseEvent) -> None:
		self.height_.choose(0)

	def paintEvent(self, _event: QPaintEvent) -> None:
		grip = QRect(0, 0, GRIP_WIDTH, GRIP_HEIGHT)
		grip.moveCenter(self.rect().center())
		with QPainter(self) as painter:
			painter.fillRect(grip, self.palette().color(QPalette.ColorRole.PlaceholderText))

"""Un écran plus grand que sa fenêtre défile, plutôt que de couper ses textes
(https://github.com/dascritch/machincast/issues/978).

Qt écrase les textes sur plusieurs lignes et les tableaux d'une fenêtre trop basse, et refuse une fenêtre plus étroite
que ses contrôles, qui sort alors d'un petit écran. Scrolling fait défiler le contenu d'une page, ou d'une fiche au-dessus
de ses boutons : il a toujours la hauteur de ses textes entiers, et ses encarts côte à côte passent l'un sous l'autre dans
une fenêtre trop étroite pour eux.

prepare(), une fois l'écran construit, y garde les champs de la molette et laisse aux textes la place des tableaux.
wanted_size() est la taille où ouvrir une fenêtre, celle de son contenu dans les limites de l'écran. Fitted l'y ouvre, et
l'agrandit avec son contenu.
"""

from PySide6.QtCore import QEvent, QObject, QSize, Qt, Signal
from PySide6.QtWidgets import (
	QAbstractSpinBox,
	QApplication,
	QBoxLayout,
	QComboBox,
	QFrame,
	QHBoxLayout,
	QListView,
	QScrollArea,
	QSlider,
	QTableView,
	QTreeView,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import forms

SCREEN_SHARE = 0.95
"""La part de l'écran, au plus, que prend une fenêtre à son ouverture : le bureau garde ses barres."""
TABLE_LINES = 6
"""Les lignes d'un tableau, au moins, titres compris."""
DIRECT = Qt.FindChildOption.FindDirectChildrenOnly
"""Les lignes du contenu, sans celles de ses encarts."""
REARRANGING = (QEvent.Type.Resize, QEvent.Type.LayoutRequest)
"""Ce que Qt envoie au contenu quand sa largeur change, ou un de ses textes ou encarts."""


class WheelGuard(QObject):
	"""La molette ne change un champ que s'il a le focus, pour ne pas régler l'antenne en parcourant une fiche ; sinon,
	refusée, elle passe au parent du champ, jusqu'à la zone qui défile."""

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if (event.type() == QEvent.Type.Wheel) and (watched != QApplication.focusWidget()):
			event.ignore()
			return True
		return False


GUARD = WheelGuard()
"""Un seul pour tous les champs, sans parent : il dure autant que le programme."""


class Scrolling(QScrollArea):
	"""Fait défiler tout le contenu de la page, qui le garde pour seul élément de sa nouvelle disposition, outer."""

	rearranged = Signal()
	"""Le contenu a changé : un texte, un encart montré ou caché."""

	def __init__(self, page: QWidget) -> None:
		super().__init__(page)
		arrangement = page.layout()
		assert isinstance(arrangement, QVBoxLayout)
		self.arrangement = arrangement
		self.setObjectName("scrolling")
		self.setWidgetResizable(True)
		self.setFrameShape(QFrame.Shape.NoFrame)
		# Tab passe d'un champ à l'autre, sans s'arrêter sur la zone elle-même.
		self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
		# Enfant de la page dès sa création : Tab parcourt ses champs dans leur ordre d'avant.
		self.content = QWidget(self)
		self.content.setLayout(arrangement)
		self.setWidget(self.content)
		# Le fond reste celui de la page.
		self.content.setAutoFillBackground(False)
		self.viewport().setAutoFillBackground(False)
		self.outer = QVBoxLayout(page)
		self.outer.setContentsMargins(0, 0, 0, 0)
		self.outer.addWidget(self)

	def leave_foot(self) -> None:
		"""Laisse sous ce qui défile la dernière ligne du contenu, celle des boutons d'une fiche."""
		foot = self.arrangement.findChildren(QHBoxLayout, options=DIRECT)[-1]
		self.arrangement.removeItem(foot)
		self.outer.setContentsMargins(self.arrangement.contentsMargins())
		self.arrangement.setContentsMargins(0, 0, 0, 0)
		self.outer.addLayout(foot)

	def sizeHint(self) -> QSize:
		"""La place du contenu entier, barre de défilement comprise : une fenêtre s'ouvre à cette taille."""
		return self.content.sizeHint() + QSize(self.verticalScrollBar().sizeHint().width(), 0)

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if event.type() in REARRANGING:
			self._turn_rows()
			self.updateGeometry()
			self.rearranged.emit()
		return super().eventFilter(watched, event)

	def _turn_rows(self) -> None:
		"""La barre de défilement compte toujours : la montrer ou la cacher ne fait pas changer les encarts de place."""
		margins = self.arrangement.contentsMargins()
		room = self.width() - self.verticalScrollBar().sizeHint().width() - margins.left() - margins.right()
		for row in self.arrangement.findChildren(QHBoxLayout, options=DIRECT):
			_turn(row, room)


def _turn(row: QHBoxLayout, room: int) -> None:
	"""Met les encarts de la ligne côte à côte si cette largeur suffit à tous, l'un sous l'autre sinon."""
	items = filter(None, map(row.itemAt, range(row.count())))
	widths = [item.sizeHint().width() for item in items if not item.isEmpty()]
	direction = QBoxLayout.Direction.LeftToRight
	if sum(widths) + (len(widths) - 1) * row.spacing() > room:
		direction = QBoxLayout.Direction.TopToBottom
	row.setDirection(direction)


def prepare(screen: QWidget) -> None:
	"""Prépare les champs, les formulaires et les tableaux d'un écran qui défile, une fois qu'il est construit."""
	for field in (
		*screen.findChildren(QAbstractSpinBox),
		*screen.findChildren(QComboBox),
		*screen.findChildren(QSlider),
	):
		field.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
		field.installEventFilter(GUARD)
	for table in (*screen.findChildren(QListView), *screen.findChildren(QTableView), *screen.findChildren(QTreeView)):
		_shrink(table)
	forms.align(screen)


def _shrink(table: QWidget) -> None:
	"""Un tableau, qui défile lui-même, laisse la place aux textes, jusqu'à TABLE_LINES lignes, et prend celle qui
	reste : l'écran ne défile pas pour lui tant qu'il le peut. Sa hauteur, dite dépendre de sa largeur, est pour Qt sa
	hauteur minimale, et non plus les 192 pixels qu'il demande sinon à toute largeur."""
	policy = table.sizePolicy()
	policy.setHeightForWidth(True)
	table.setSizePolicy(policy)
	table.setMinimumHeight(max(table.minimumHeight(), TABLE_LINES * table.fontMetrics().lineSpacing()))


def wanted_size(window: QWidget) -> QSize:
	"""La taille que demande le contenu entier de la fenêtre, sans déborder de l'écran."""
	return window.sizeHint().boundedTo(window.screen().availableSize() * SCREEN_SHARE)


class Fitted(QObject):
	"""Fait défiler toute une fenêtre, une fois construite, ouverte à la taille de son contenu. Un contenu qui grandit
	l'agrandit, tant que l'écran le permet ; elle ne reprend pas ce que l'utilisateur en a réduit sans que son contenu ait
	grandi."""

	def __init__(self, window: QWidget) -> None:
		super().__init__(window)
		self.window = window
		Scrolling(window).rearranged.connect(self._grow)
		prepare(window)
		self._wanted = wanted_size(window)
		window.resize(self._wanted)

	def _grow(self) -> None:
		wanted = wanted_size(self.window)
		if wanted.expandedTo(self._wanted) != self._wanted:
			self.window.resize(self.window.size().expandedTo(wanted))
		self._wanted = wanted

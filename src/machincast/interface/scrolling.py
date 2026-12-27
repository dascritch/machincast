"""Un écran plus grand que sa fenêtre défile, plutôt que de couper ses textes
(https://github.com/dascritch/machincast/issues/978).

Qt écrase les textes sur plusieurs lignes et les tableaux d'une fenêtre trop basse, et refuse une fenêtre plus étroite
que ses contrôles, qui sort alors d'un petit écran. Scrolling fait défiler le contenu d'une page, ou d'une fiche au-dessus
de ses boutons : il a toujours la hauteur de ses textes entiers, et ses encarts côte à côte passent l'un sous l'autre dans
une fenêtre trop étroite pour eux. separate() met un trait vertical entre ceux d'une ligne, tant qu'ils sont côte à côte
(https://github.com/dascritch/machincast/issues/996).

prepare(), une fois l'écran construit, y garde les champs de la molette et laisse aux textes la place des tableaux.
wanted_size() est la taille où ouvrir une fenêtre, celle de son contenu dans les limites de l'écran. Fitted l'y ouvre, et
l'agrandit avec son contenu.
"""

from itertools import pairwise

from PySide6.QtCore import QEvent, QObject, QRect, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QPainter, QScreen
from PySide6.QtWidgets import (
	QAbstractItemView,
	QAbstractSpinBox,
	QApplication,
	QBoxLayout,
	QComboBox,
	QFrame,
	QHBoxLayout,
	QLayout,
	QLayoutItem,
	QListView,
	QScrollArea,
	QSlider,
	QTableView,
	QTreeView,
	QVBoxLayout,
	QWidget,
)

from machincast.interface import forms, sections, table_height

SCREEN_SHARE = 0.95
"""La part de l'écran, au plus, que prend une fenêtre à son ouverture : le bureau garde ses barres."""
SETTLING = 250
"""Millisecondes laissées au bureau après un agrandissement : KWin, qui active la fenêtre au même moment, peut lui rendre
la taille qu'il connaissait (https://github.com/dascritch/machincast/issues/1150)."""
SCREENS: dict[str, QScreen] = {}
"""Les écrans déjà demandés, par nom : screen_of dit pourquoi les garder."""
DIRECT = Qt.FindChildOption.FindDirectChildrenOnly
"""Les lignes du contenu, sans celles de ses encarts."""
COLUMN_GAP = 2 * sections.LINE_GAP + 1
"""Pixels entre deux colonnes, leur trait au milieu."""
SEPARATED = "separated"
"""Propriété d'une ligne dont un trait vertical sépare les encarts."""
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
		# La zone voit aussi passer les dessins de ses barres de défilement.
		if (event.type() == QEvent.Type.Paint) and (watched is self.content):
			self._draw_separators()
		return super().eventFilter(watched, event)

	def _turn_rows(self) -> None:
		"""La barre de défilement compte toujours : la montrer ou la cacher ne fait pas changer les encarts de place."""
		margins = self.arrangement.contentsMargins()
		room = self.width() - self.verticalScrollBar().sizeHint().width() - margins.left() - margins.right()
		for row in self.arrangement.findChildren(QHBoxLayout, options=DIRECT):
			_turn(row, room)

	def _draw_separators(self) -> None:
		with QPainter(self.content) as painter:
			for row in self.arrangement.findChildren(QHBoxLayout, options=DIRECT):
				for place in _separators(row):
					sections.draw_line(self.content, painter, QFrame.Shape.VLine, place)


def separate(*rows: QHBoxLayout) -> None:
	"""Un trait vertical entre les encarts de ces lignes, tant qu'ils sont côte à côte."""
	for row in rows:
		for column in row.findChildren(QLayout, options=DIRECT):
			# Sans espacement à elle, une disposition prendrait celui de sa ligne.
			column.setSpacing(column.spacing())
		row.setSpacing(COLUMN_GAP)
		row.setProperty(SEPARATED, True)


def _separators(row: QHBoxLayout) -> list[QRect]:
	"""La place du trait entre chaque encart montré et le suivant, de la hauteur de la ligne."""
	places = []
	if (row.property(SEPARATED)) and (row.direction() == QBoxLayout.Direction.LeftToRight):
		for left, right in pairwise(_shown(row)):
			gap = QRect(left.geometry().topRight(), right.geometry().bottomLeft())
			places.append(QRect(gap.center().x(), row.geometry().top(), 1, row.geometry().height()))
	return places


def _shown(row: QHBoxLayout) -> list[QLayoutItem]:
	"""Les encarts de la ligne, sans ceux qui sont cachés."""
	return [item for item in filter(None, map(row.itemAt, range(row.count()))) if not item.isEmpty()]


def _turn(row: QHBoxLayout, room: int) -> None:
	"""Met les encarts de la ligne côte à côte si cette largeur suffit à tous, l'un sous l'autre sinon."""
	widths = [item.sizeHint().width() for item in _shown(row)]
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
		# La liste de suggestions d'un champ est une fenêtre à part.
		if table.window() is screen.window():
			_shrink(table, type(screen).__name__)
	forms.align(screen)


def _shrink(table: QAbstractItemView, screen: str) -> None:
	"""Un tableau, qui défile lui-même, laisse la place aux textes, jusqu'à table_height.LINES lignes, et prend celle qui
	reste : l'écran ne défile pas pour lui tant qu'il le peut. Sa poignée l'agrandit
	(https://github.com/dascritch/machincast/issues/1032). Sa hauteur, dite dépendre de sa largeur, est pour Qt sa
	hauteur minimale, et non plus les 192 pixels qu'il demande sinon à toute largeur."""
	policy = table.sizePolicy()
	policy.setHeightForWidth(True)
	table.setSizePolicy(policy)
	table_height.Handle(table, screen)


def wanted_size(window: QWidget, width: int = 0) -> QSize:
	"""La taille que demande le contenu entier de la fenêtre, de cette largeur au moins, sans déborder de l'écran."""
	return window.sizeHint().expandedTo(QSize(width, 0)).boundedTo(screen_of(window).availableSize() * SCREEN_SHARE)


def screen_of(window: QWidget) -> QScreen:
	"""L'écran où est la fenêtre : le seul endroit qui appelle QWidget.screen().

	PySide fait de l'écran un enfant de la fenêtre qui le demande. Quand le ramasse-miettes efface ensemble deux de ces
	fenêtres, il croit l'écran à lui et le détruit : la fenêtre suivante plante l'interface
	(https://github.com/dascritch/machincast/issues/1029). Une référence gardée sur l'écran l'en empêche."""
	screen = window.screen()
	SCREENS[screen.name()] = screen
	return screen


class Fitted(QObject):
	"""Fait défiler toute une fenêtre, une fois construite, ouverte à la taille de son contenu. Un contenu qui grandit
	l'agrandit, tant que l'écran le permet ; elle ne reprend pas ce que l'utilisateur en a réduit sans que son contenu ait
	grandi."""

	def __init__(self, window: QWidget, width: int = 0) -> None:
		"""width : la largeur où l'ouvrir, si son contenu en demande moins."""
		super().__init__(window)
		self.window = window
		self._settled = QTimer(self)
		self._settled.setSingleShot(True)
		self._settled.setInterval(SETTLING)
		self._settled.timeout.connect(self._enlarge)
		Scrolling(window).rearranged.connect(self._grow)
		prepare(window)
		self._wanted = wanted_size(window)
		window.resize(wanted_size(window, width))

	def _grow(self) -> None:
		wanted = wanted_size(self.window)
		larger = wanted.expandedTo(self._wanted) != self._wanted
		self._wanted = wanted
		if larger:
			self._enlarge()
			self._settled.start()

	def _enlarge(self) -> None:
		self.window.resize(self.window.size().expandedTo(self._wanted))

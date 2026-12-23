"""Les blocs titrés des écrans (QGroupBox), comme les sections des applications de KDE
(https://github.com/dascritch/machincast/issues/728).

Un bloc n'a pas de cadre : son titre, à gauche, dans la police des autres textes, puis un trait jusqu'au bord. Breeze, le
style de KDE, centrerait ce titre, et le grossirait sans cadre, sans réglage pour s'en passer : il se dessine donc ici, sous
tout style. Le trait reste celui du style, et les couleurs, celles du thème.
"""

from PySide6.QtCore import QEvent, QObject, QRect
from PySide6.QtGui import QPainter, QPalette
from PySide6.QtWidgets import QFrame, QGroupBox, QStyle, QStyleOptionFrame, QWidget

TITLE_LEFT = 2
"""Pixels entre le bord du bloc et son titre."""
LINE_GAP = 6
"""Pixels entre le titre et son trait."""
TITLE_MARGIN = 6
"""Pixels au-dessus et au-dessous du texte du titre, à eux deux."""
UNTRACED = "untraced"
"""Propriété, dans un écran .ui, d'un bloc au titre sans trait : des lignes verticales le séparent de ses voisins."""


class _Painter(QObject):
	"""Dessine les blocs à la place de leur style."""

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if (event.type() == QEvent.Type.Paint) and (isinstance(watched, QGroupBox)):
			_draw(watched)
			return True
		return False


PAINTER = _Painter()
"""Un seul pour tous les blocs, sans parent : il dure autant que le programme."""


def install(screen: QWidget) -> None:
	"""Met en sections tous les blocs d'un écran, une fois qu'il est construit."""
	for group in screen.findChildren(QGroupBox):
		make_section(group)


def title_height(group: QGroupBox) -> int:
	return group.fontMetrics().height() + TITLE_MARGIN


def make_section(group: QGroupBox) -> None:
	# Sans cadre, le contenu n'en a pas les marges.
	group.setFlat(True)
	group.installEventFilter(PAINTER)


def _draw(group: QGroupBox) -> None:
	"""Le titre, souligné s'il a le focus, puis un trait jusqu'au bord, sauf pour un bloc UNTRACED."""
	metrics = group.fontMetrics()
	title = QRect(TITLE_LEFT, 0, metrics.horizontalAdvance(group.title()), title_height(group))
	line = QStyleOptionFrame()
	line.initFrom(group)
	# Le trait discret des séparateurs de Qt : sans State_Sunken, Fusion le tracerait en noir.
	line.state |= QStyle.StateFlag.State_Sunken
	line.frameShape = QFrame.Shape.HLine
	line.lineWidth = 1
	line.rect = QRect(title.right() + LINE_GAP, title.center().y(), group.width() - title.right() - LINE_GAP, 1)
	with QPainter(group) as painter:
		painter.setPen(group.palette().color(QPalette.ColorRole.WindowText))
		# Par sa ligne de base : un emoji, d'une autre police, ne coupe pas le titre, et ne le décale pas de ses voisins.
		painter.drawText(TITLE_LEFT, TITLE_MARGIN // 2 + metrics.ascent(), group.title())
		if not group.property(UNTRACED):
			group.style().drawControl(QStyle.ControlElement.CE_ShapedFrame, line, painter, group)
		if group.hasFocus():
			painter.fillRect(title.left(), title.bottom(), title.width(), 1, group.palette().highlight())

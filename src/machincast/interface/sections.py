"""Les blocs titrés des écrans (QGroupBox), comme les sections des applications de KDE
(https://github.com/dascritch/machincast/issues/728).

Un bloc n'a pas de cadre : son titre, à gauche, en gras (https://github.com/dascritch/machincast/issues/996), puis un trait
jusqu'au bord ; replié, le résumé d'un bloc dépliable suit son titre, en maigre. Breeze, le style de KDE, centrerait ce
titre, et le grossirait sans cadre, sans réglage pour s'en passer : il se dessine donc ici, sous tout style. Le trait et la
flèche d'un bloc dépliable restent ceux du style, et les couleurs, celles du thème.
"""

from typing import cast

from PySide6.QtCore import QEvent, QObject, QRect, Qt
from PySide6.QtGui import QFont, QFontMetrics, QPainter, QPalette
from PySide6.QtWidgets import QFrame, QGroupBox, QStyle, QStyleOption, QStyleOptionFrame, QWidget

from machincast.i18n import _

TITLE_LEFT = 2
"""Pixels entre le bord du bloc et son titre."""
LINE_GAP = 6
"""Pixels entre le titre et son trait."""
TITLE_MARGIN = 6
"""Pixels au-dessus et au-dessous du texte du titre, à eux deux."""
ARROW = 16
"""Largeur, en pixels, de la flèche d'un bloc dépliable."""
ARROW_GAP = 4
"""Pixels entre cette flèche et le titre."""
EXPANDED = "expanded"
"""Propriété d'un bloc dépliable : vrai déplié, faux replié."""
SUMMARY = "summary"
"""Propriété d'un bloc dépliable : ce qu'il dit, replié, à la suite de son titre."""
ARROWS = {
	True: QStyle.PrimitiveElement.PE_IndicatorArrowDown,
	False: QStyle.PrimitiveElement.PE_IndicatorArrowRight,
}
"""Les flèches du style, celles de ses arbres et de ses listes."""
UNTRACED = "untraced"
"""Propriété, dans un écran .ui, d'un bloc au titre sans trait : des lignes verticales le séparent de ses voisins."""


class _Painter(QObject):
	"""Dessine les blocs à la place de leur style."""

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if event.type() != QEvent.Type.Paint:
			return False
		_draw(cast(QGroupBox, watched))
		return True


PAINTER = _Painter()
"""Un seul pour tous les blocs, sans parent : il dure autant que le programme."""


def install(screen: QWidget) -> None:
	"""Met en sections tous les blocs d'un écran, une fois qu'il est construit."""
	for group in screen.findChildren(QGroupBox):
		make_section(group)


def title_height(group: QGroupBox) -> int:
	return group.fontMetrics().height() + TITLE_MARGIN


def title_left(group: QGroupBox) -> int:
	"""Le début du texte du titre, après la flèche d'un bloc dépliable."""
	if group.property(EXPANDED) is None:
		return TITLE_LEFT
	return TITLE_LEFT + ARROW + ARROW_GAP


def title_font(group: QGroupBox) -> QFont:
	"""Celle des autres textes, en gras."""
	font = QFont(group.font())
	font.setBold(True)
	return font


def title_width(group: QGroupBox) -> int:
	return QFontMetrics(title_font(group)).horizontalAdvance(group.title())


def heading_end(group: QGroupBox) -> str:
	"""Ce qui suit le titre d'un bloc replié : son résumé, s'il en a un."""
	summary = group.property(SUMMARY)
	if (summary) and (group.property(EXPANDED) is False):
		return _(": {summary}").format(summary=summary)
	return ""


def shown_end(group: QGroupBox) -> str:
	"""Un long résumé se coupe à la largeur du bloc, sans élargir l'écran."""
	room = group.width() - title_left(group) - title_width(group)
	return group.fontMetrics().elidedText(heading_end(group), Qt.TextElideMode.ElideRight, room)


def make_section(group: QGroupBox) -> None:
	# Sans cadre, le contenu n'en a pas les marges.
	group.setFlat(True)
	group.installEventFilter(PAINTER)


def _draw(group: QGroupBox) -> None:
	"""La flèche d'un bloc dépliable, le titre et son résumé, soulignés s'il a le focus, puis un trait jusqu'au bord."""
	metrics, left, width, end = group.fontMetrics(), title_left(group), title_width(group), shown_end(group)
	heading = QRect(left, 0, width + metrics.horizontalAdvance(end), title_height(group))
	# Par sa ligne de base : un emoji, d'une autre police, ne coupe pas le titre, et ne le décale pas de ses voisins.
	baseline = TITLE_MARGIN // 2 + metrics.ascent()
	with QPainter(group) as painter:
		painter.setPen(group.palette().color(QPalette.ColorRole.WindowText))
		painter.drawText(left + width, baseline, end)
		painter.setFont(title_font(group))
		painter.drawText(left, baseline, group.title())
		if group.hasFocus():
			painter.fillRect(heading.left(), heading.bottom(), heading.width(), 1, group.palette().highlight())
		_draw_arrow(group, painter)
		_draw_line(group, painter, heading)


def _draw_arrow(group: QGroupBox, painter: QPainter) -> None:
	arrow = ARROWS.get(group.property(EXPANDED))
	if arrow is not None:
		option = QStyleOption()
		option.initFrom(group)
		option.rect = QRect(TITLE_LEFT, 0, ARROW, title_height(group))
		group.style().drawPrimitive(arrow, option, painter, group)


def _draw_line(group: QGroupBox, painter: QPainter, heading: QRect) -> None:
	if not group.property(UNTRACED):
		left = heading.right() + LINE_GAP
		draw_line(group, painter, QFrame.Shape.HLine, QRect(left, heading.center().y(), group.width() - left, 1))


def vertical_line(parent: QWidget) -> QFrame:
	"""Le même trait que draw_line, entre deux colonnes qui restent côte à côte."""
	line = QFrame(parent)
	line.setFrameShape(QFrame.Shape.VLine)
	line.setFrameShadow(QFrame.Shadow.Sunken)
	return line


def draw_line(widget: QWidget, painter: QPainter, shape: QFrame.Shape, place: QRect) -> None:
	"""Le trait discret des séparateurs du style, horizontal ou vertical."""
	line = QStyleOptionFrame()
	line.initFrom(widget)
	# Sans State_Sunken, Fusion le tracerait en noir.
	line.state |= QStyle.StateFlag.State_Sunken
	line.frameShape = shape
	line.lineWidth = 1
	line.rect = place
	widget.style().drawControl(QStyle.ControlElement.CE_ShapedFrame, line, painter, widget)

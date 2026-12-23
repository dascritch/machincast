"""Les blocs titrés des écrans (QGroupBox), comme les sections des applications de KDE
(https://github.com/dascritch/machincast/issues/728).

Un bloc n'a pas de cadre : son titre, à gauche, dans la police des autres textes, puis un trait jusqu'au bord. Breeze, le
style de KDE, centrerait ce titre, et le grossirait sans cadre, sans réglage pour s'en passer : il se dessine donc ici, sous
tout style. Le trait et la flèche d'un bloc dépliable restent ceux du style, et les couleurs, celles du thème.
"""

from typing import cast

from PySide6.QtCore import QEvent, QObject, QRect, Qt
from PySide6.QtGui import QPainter, QPalette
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


def heading(group: QGroupBox) -> str:
	"""Le titre, puis, replié, le résumé du bloc s'il en a un."""
	summary = group.property(SUMMARY)
	if (summary) and (group.property(EXPANDED) is False):
		return _("{title}: {summary}").format(title=group.title(), summary=summary)
	return group.title()


def shown_heading(group: QGroupBox) -> str:
	"""Un long résumé se coupe à la largeur du bloc, sans élargir l'écran."""
	room = group.width() - title_left(group)
	return group.fontMetrics().elidedText(heading(group), Qt.TextElideMode.ElideRight, room)


def make_section(group: QGroupBox) -> None:
	# Sans cadre, le contenu n'en a pas les marges.
	group.setFlat(True)
	group.installEventFilter(PAINTER)


def _draw(group: QGroupBox) -> None:
	"""La flèche d'un bloc dépliable, le titre, souligné s'il a le focus, puis un trait jusqu'au bord."""
	metrics, left, text = group.fontMetrics(), title_left(group), shown_heading(group)
	title = QRect(left, 0, metrics.horizontalAdvance(text), title_height(group))
	with QPainter(group) as painter:
		painter.setPen(group.palette().color(QPalette.ColorRole.WindowText))
		# Par sa ligne de base : un emoji, d'une autre police, ne coupe pas le titre, et ne le décale pas de ses voisins.
		painter.drawText(left, TITLE_MARGIN // 2 + metrics.ascent(), text)
		if group.hasFocus():
			painter.fillRect(title.left(), title.bottom(), title.width(), 1, group.palette().highlight())
		_draw_arrow(group, painter)
		_draw_line(group, painter, title)


def _draw_arrow(group: QGroupBox, painter: QPainter) -> None:
	arrow = ARROWS.get(group.property(EXPANDED))
	if arrow is not None:
		option = QStyleOption()
		option.initFrom(group)
		option.rect = QRect(TITLE_LEFT, 0, ARROW, title_height(group))
		group.style().drawPrimitive(arrow, option, painter, group)


def _draw_line(group: QGroupBox, painter: QPainter, title: QRect) -> None:
	if not group.property(UNTRACED):
		line = QStyleOptionFrame()
		line.initFrom(group)
		# Le trait discret des séparateurs de Qt : sans State_Sunken, Fusion le tracerait en noir.
		line.state |= QStyle.StateFlag.State_Sunken
		line.frameShape = QFrame.Shape.HLine
		line.lineWidth = 1
		left = title.right() + LINE_GAP
		line.rect = QRect(left, title.center().y(), group.width() - left, 1)
		group.style().drawControl(QStyle.ControlElement.CE_ShapedFrame, line, painter, group)

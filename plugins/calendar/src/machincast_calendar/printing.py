"""Le PDF d'une page HTML, imprimée par le moteur web de Qt (Qt WebEngine,
https://github.com/dascritch/machincast/issues/715) : la grille horaire de l'intranet, en SVG, avec ses styles
d'impression, que l'impression de QTextDocument ne sait pas dessiner. Qt WebEngine ne se charge qu'à la première
impression.
"""

from PySide6.QtCore import QEventLoop, QMarginsF, QTimer
from PySide6.QtGui import QPageLayout, QPageSize

DELAY = 60_000
"""Millisecondes qu'a la page pour se charger et s'imprimer."""
MARGIN = 10.0
"""Les marges, en millimètres, celles de @page dans la feuille de style."""


class PrintingFailed(OSError):
	"""La page ne s'est pas imprimée."""


def pdf_of_page(document: str) -> bytes:
	"""La page, chargée puis imprimée en PDF, A4 à l'italienne ; lève PrintingFailed si elle ne s'imprime pas à
	temps."""
	from PySide6.QtWebEngineCore import QWebEnginePage

	page = QWebEnginePage()
	pages = [page]
	"""La page, que garde cette liste seule une fois chargée : la vider la détruit, avant le profil de Qt WebEngine,
	qui part avec l'application."""
	waiting = QEventLoop()
	printed: list[bytes] = []
	layout = QPageLayout(
		QPageSize(QPageSize.PageSizeId.A4),
		QPageLayout.Orientation.Landscape,
		QMarginsF(MARGIN, MARGIN, MARGIN, MARGIN),
		QPageLayout.Unit.Millimeter,
	)

	def keep(data: object) -> None:
		printed.append(bytes(data))  # type: ignore[call-overload]
		waiting.quit()

	def loaded(succeeded: bool) -> None:  # noqa: FBT001  # argument du signal loadFinished de Qt, passé par sa position
		if not succeeded:
			waiting.quit()
			return
		pages[0].printToPdf(keep, layout)

	page.loadFinished.connect(loaded)
	QTimer.singleShot(DELAY, waiting.quit)
	page.setHtml(document)
	del page
	waiting.exec()
	pages[0].loadFinished.disconnect(loaded)
	pages.clear()
	if (printed == []) or (printed[0] == b""):
		raise PrintingFailed("the page was not printed")
	return printed[0]

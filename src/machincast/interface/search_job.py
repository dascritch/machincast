"""La recherche en cours d'un onglet, hors du fil de l'interface (https://github.com/dascritch/machincast/issues/1005).

L'interface ne gèle pas pendant que la base cherche. Un onglet n'a qu'une recherche à la fois : la suivante arrête la
sienne, et attend qu'elle ait fini pour commencer.
"""

import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor

from PySide6.QtCore import QObject, QTimer, Signal

from machincast.interface.search_repository import FoundPage
from machincast.shared.result import Result

Answer = Result[FoundPage, str]
LOOKING = 10
"""Millisecondes entre deux regards sur la recherche en cours."""
SLOW = 200
"""Millisecondes après lesquelles une recherche se dit en cours : plus courte, elle ferait clignoter le compte."""


class SearchJob(QObject):
	"""Une recherche dans son fil, dont l'interface guette la fin : prévenu d'un fil à l'autre, un onglet fermé entre-temps
	recevrait une réponse qu'il n'attend plus."""

	late = Signal()
	"""La recherche dure, elle ou celles qu'elle a remplacées."""

	def __init__(self, parent: QObject) -> None:
		super().__init__(parent)
		self._thread = ThreadPoolExecutor(max_workers=1, thread_name_prefix="search")
		self._stop = threading.Event()
		self._running: Future[Answer] | None = None
		self._show: Callable[[Answer], None] | None = None
		self._looking = QTimer(self)
		self._looking.setInterval(LOOKING)
		self._looking.timeout.connect(self._look)
		self._slow = QTimer(self)
		self._slow.setSingleShot(True)
		self._slow.setInterval(SLOW)
		self._slow.timeout.connect(self.late)

	def running(self) -> bool:
		return self._running is not None

	def launch(self, search: Callable[[threading.Event], Answer], show: Callable[[Answer], None]) -> None:
		"""Cherche, à la place de la recherche en cours, et montre la réponse dans le fil de l'interface."""
		if self._running is None:
			self._slow.start()
		self._abandon()
		self._stop = threading.Event()
		self._running = self._thread.submit(search, self._stop)
		self._show = show
		self._looking.start()

	def halt(self) -> None:
		"""Arrête la recherche en cours, sans attendre qu'elle ait fini ; sa réponse ne se montrera pas."""
		self._abandon()
		self._rest()

	def _abandon(self) -> None:
		self._stop.set()
		if self._running is not None:
			self._running.cancel()

	def _rest(self) -> None:
		"""Il n'y a plus de recherche à guetter."""
		self._running = None
		self._looking.stop()
		self._slow.stop()

	def _look(self) -> None:
		if (self._running is None) or (self._show is None) or (not self._running.done()):
			return
		ended = self._running
		self._rest()
		self._show(ended.result())

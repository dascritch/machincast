"""La base de données inaccessible, dite dans toute l'interface (https://github.com/dascritch/machincast/issues/1230),
jusqu'à son retour (https://github.com/dascritch/machincast/issues/1229).

PostgreSQL arrêté, même un instant, la connexion de l'interface est perdue. Un cadre rouge le dit au-dessus des onglets,
et tout ce qui échouerait est grisé. On circule entre les onglets ouverts, qui gardent ce qu'ils montraient, saisie
d'une fiche comprise. Toutes les RETRY secondes, une connexion neuve se tente, hors du fil de l'interface ; ouverte, elle
remplace la perdue, et ce qui avait été grisé ne l'est plus. Rien de ce que la perte a interrompu n'est rejoué.

Une connexion coupée ne se sait qu'à la première requête qui échoue. Le bandeau des connexions à distance
(machincast.interface.remote_connections) en fait une toutes les 3 secondes ; ce module n'en fait aucune.
"""

import logging
import threading
from collections.abc import Callable, Sequence
from contextlib import suppress

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QWidget

from machincast.i18n import _
from machincast.interface.database_link_repository import DatabaseLink
from machincast.interface.error_frame import error_frame
from machincast.plugins.repository import Unreachable

log = logging.getLogger(__name__)

POLL = 1000
"""Millisecondes entre deux regards sur la connexion."""
RETRY = 2
"""Secondes entre deux essais d'une connexion neuve."""


class LostDatabase(QObject):
	"""Le cadre rouge, à placer par la fenêtre, et ce qui se grise avec lui."""

	found = Signal()
	"""La base est revenue : l'onglet affiché est à relire."""
	_opened = Signal()
	"""Émis par le fil des essais : une connexion neuve attend de remplacer la perdue."""

	def __init__(self, link: DatabaseLink, to_grey: Callable[[], Sequence[QWidget | QAction]], parent: QWidget) -> None:
		"""to_grey : ce qui échouerait sans la base, tel que la fenêtre l'a à cet instant."""
		super().__init__(parent)
		self.link = link
		self.to_grey = to_grey
		self.known = False
		"""L'interface l'a dit : plus rien ne se relit."""
		self.greyed: set[QWidget | QAction] = set()
		"""Ce que la perte a grisé, et rien d'autre."""
		self.frame = error_frame(parent)
		self.frame.setText(_("Database inaccessible."))
		self._opened.connect(self._recover)
		self._closed = closed = threading.Event()
		"""La fenêtre n'est plus : la base ne se cherche plus."""
		self.destroyed.connect(lambda: closed.set())
		self.timer = QTimer(self)
		self.timer.setInterval(POLL)
		self.timer.timeout.connect(self.look)
		self.timer.start()

	def look(self) -> None:
		"""Rien tant que la connexion tient. Perdue, tout se grise à chaque regard : une fiche dont l'enregistrement
		échoue se dégrise d'elle-même."""
		if not self.link.lost():
			return
		if not self.known:
			self.known = True
			self.greyed = {shown for shown in self.to_grey() if shown.isEnabled()}
			log.error(
				_("database inaccessible: an attempt every {seconds} seconds until it is back").format(seconds=RETRY)
			)
			self.frame.show()
			threading.Thread(target=self._reopen, name="database link", daemon=True).start()
		self._enable(enabled=False)

	def _enable(self, *, enabled: bool) -> None:
		"""Ce que la perte a grisé, sauf un onglet fermé depuis."""
		for shown in self.greyed.intersection(self.to_grey()):
			shown.setEnabled(enabled)

	def _reopen(self) -> None:
		"""Dans son fil : un essai après l'autre, jusqu'à celui qui réussit."""
		while not self._closed.wait(RETRY):
			with suppress(Unreachable):
				self.link.open()
				self._opened.emit()
				return

	def _recover(self) -> None:
		"""Dans le fil de l'interface, où aucune requête n'est alors en cours."""
		self.link.replace()
		self.known = False
		self.frame.hide()
		self._enable(enabled=True)
		log.info(_("database back"))
		self.found.emit()

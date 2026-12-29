"""La base de données inaccessible, dite dans toute l'interface (https://github.com/dascritch/machincast/issues/1230).

L'interface n'ouvre qu'une connexion, à son lancement : PostgreSQL arrêté, elle est perdue. Un cadre rouge le dit
au-dessus des onglets, et tout ce qui échouerait est grisé. On circule entre les onglets ouverts, qui gardent ce qu'ils
montraient, saisie d'une fiche comprise.

Une connexion coupée ne se sait qu'à la première requête qui échoue. Le bandeau des connexions à distance
(machincast.interface.remote_connections) en fait une toutes les 3 secondes ; ce module n'en fait aucune.
"""

import logging
from collections.abc import Callable, Sequence

from PySide6.QtCore import QObject, QTimer
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QWidget

from machincast.i18n import _
from machincast.interface.error_frame import error_frame

log = logging.getLogger(__name__)

POLL = 1000
"""Millisecondes entre deux regards sur la connexion."""


class LostDatabase(QObject):
	"""Le cadre rouge, à placer par la fenêtre, et ce qui se grise avec lui."""

	def __init__(
		self, lost: Callable[[], bool], to_grey: Callable[[], Sequence[QWidget | QAction]], parent: QWidget
	) -> None:
		"""lost : la connexion est-elle perdue ? to_grey : ce qui échouerait sans la base, tel que la fenêtre l'a à cet
		instant."""
		super().__init__(parent)
		self.lost = lost
		self.to_grey = to_grey
		self.known = False
		"""L'interface l'a dit : plus rien ne se relit."""
		self.frame = error_frame(parent)
		self.frame.setText(_("Database inaccessible."))
		self.timer = QTimer(self)
		self.timer.setInterval(POLL)
		self.timer.timeout.connect(self.look)
		self.timer.start()

	def look(self) -> None:
		"""Rien tant que la connexion tient. Perdue, tout se grise à chaque regard : une fiche dont l'enregistrement
		échoue se dégrise d'elle-même."""
		if not self.lost():
			return
		if not self.known:
			self.known = True
			log.error(_("database inaccessible: the interface is to be reopened once the database is back"))
			self.frame.show()
		for shown in self.to_grey():
			shown.setEnabled(False)

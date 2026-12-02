"""L'imprévu du plugin terminé devient effaçable, dans Machin player
(https://github.com/dascritch/machincast/issues/729) : on ne le réutilise pas.

Un imprévu du plugin qui quitte l'antenne (« player.event_stop ») est retenu ; quand un autre événement prend
l'antenne (« player.event_start »), il est marqué supprimé (queries.mark_deleted) : il passe dans « Éléments
supprimés », restaurable, et Machin purge l'efface après le délai de conservation. Fin atteinte, prochaine émission,
coupure du feed ou coupure à la main : c'est toujours un autre événement qui lui succède. Un arrêt de la diffusion
(« player.service_stop ») le laisse : à la reprise, il reprend l'antenne s'il n'est pas fini. Seul l'imprévu marqué
comme celui du plugin, à sa création, est marqué supprimé ; jamais un imprévu créé par une fiche.

Les notifications arrivent dans le fil des plugins de Machin player, sans le retenir ; chaque marque prend sa propre
connexion, au rôle machincast_player, qui n'a, par la migration du plugin, que le droit d'écrire deleted_at.
"""

import logging
import threading
from collections.abc import Callable
from typing import Any

import psycopg

from machincast_breaking_feed import queries
from machincast_breaking_feed.texts import t

log = logging.getLogger(__name__)


class Cleanup:
	"""Ce que le plugin retient des notifications de Machin player."""

	def __init__(self, connect: Callable[[], queries.Connection]) -> None:
		self.connect = connect
		self.lock = threading.Lock()
		self.ended: int | None = None
		"""L'imprévu qui vient de quitter l'antenne, en attendant ce qui lui succède."""

	def event_stop(self, data: Any) -> None:
		event = data.get("event")
		with self.lock:
			self.ended = None
			if (data.get("priority") == "breaking") and (isinstance(event, int)):
				self.ended = event

	def event_start(self, data: Any) -> None:
		with self.lock:
			ended, self.ended = self.ended, None
		if (ended is None) or (ended == data.get("event")):
			return
		try:
			with self.connect() as connection, connection.transaction():
				queries.mark_deleted(connection, ended)
		except psycopg.Error as error:
			log.warning(t("breaking feed: the ended breaking event stays: {error}").format(error=error))

	def service_stop(self, _data: Any) -> None:
		with self.lock:
			self.ended = None

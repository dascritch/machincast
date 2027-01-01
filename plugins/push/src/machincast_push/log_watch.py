"""Les incidents du log, envoyés par Machin cast (https://github.com/dascritch/machincast/issues/687).

Une publication déclenchée par les incidents (model.INCIDENT) envoie ceux qui viennent d'être notés au log, par Machin player
ou un autre programme. Toutes les PERIOD secondes, LogWatch lit les incidents que chaque destination n'a pas encore reçus :

- un incident part QUIET après avoir été noté : ceux qui le suivent aussitôt partent avec lui ;
- au plus un envoi par intervalle, Publication.gap : les incidents d'entre-temps partent ensemble au suivant ;
- le dernier incident envoyé se retient en base, par publication et par destination (PushRepository.tell) : Machin cast
  relancé reprend où il en était. Un envoi échoué ne retient rien : ses incidents repartent avec les suivants ;
- ni rejeu, ni avalanche : une publication nouvelle ne raconte rien d'avant elle, et un incident de plus d'un jour
  (LOOKBACK) ne part plus.

La surveillance ne dépend pas de l'antenne : Machin player arrêté, ses incidents partent encore. L'envoi échoué d'un incident
est un incident du log comme un autre : il part à son tour, avec eux.

La fin d'un incident (model.INCIDENT_END, https://github.com/dascritch/machincast/issues/395) se suit de même, à part : le
retour du son après un blanc, la reprise d'un flux tombé.

Le bilan quotidien (model.DAILY, https://github.com/dascritch/machincast/issues/688) dit les incidents et les alertes du
dernier jour, une fois par jour, à partir de l'heure de la tâche quotidienne (schedule.daily) ; le poste éteint à cette heure,
il part à son retour. Un jour sans rien à dire, il ne part que si la publication le demande (Publication.empty).
"""

import contextlib
import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, time, timedelta
from typing import Any

from machincast import schedule
from machincast.plugins.repository import Unreachable
from machincast_push import model
from machincast_push.model import Destination, Publication
from machincast_push.push_repository import LogEntry, PushRepository
from machincast_push.pushing import LOOKBACK, Pusher
from machincast_push.rendering import Rendered
from machincast_push.texts import t

log = logging.getLogger(__name__)

PERIOD = 10.0
"""Secondes entre deux lectures du log."""
QUIET = timedelta(seconds=10)
"""L'attente après un premier incident, avant de l'envoyer : le temps que ceux qui le suivent aussitôt soient notés."""
SETTLED = timedelta(seconds=1)
"""L'âge d'une ligne sûre : deux programmes qui notent au même instant peuvent ne pas finir dans l'ordre des lignes."""


NEVER = datetime.max.replace(tzinfo=UTC)


def follows_log(publication: Publication) -> bool:
	return (publication.enabled) and (publication.trigger in model.FOLLOWED)


def in_thread(job: Callable[[], None]) -> None:
	"""Un envoi, à part : une destination lente ne retient pas les autres."""
	threading.Thread(target=job, name="push incidents", daemon=True).start()


@dataclass
class LogWatch:
	"""La surveillance du log, de « cast.start » à « cast.stop »."""

	pusher: Pusher
	daily: time
	"""L'heure du bilan quotidien."""
	run: Callable[[Callable[[], None]], None] = in_thread
	due: dict[tuple[str, str], datetime] = field(default_factory=dict)
	"""Quand chaque destination peut recevoir le prochain envoi de chaque publication ; NEVER pendant un envoi."""
	stopping: threading.Event = field(default_factory=threading.Event)

	def start(self, _data: Any = None) -> None:
		threading.Thread(target=self._watch, name="push log", daemon=True).start()

	def stop(self, _data: Any = None) -> None:
		self.stopping.set()

	def _watch(self) -> None:
		while not self.stopping.wait(PERIOD):
			try:
				self.step()
			except Exception:
				log.exception(t("push: the log could not be read"))

	def step(self) -> None:
		"""Envoie à chaque destination les incidents qu'elle n'a pas reçus. Une base injoignable se dit ailleurs, et la
		prochaine lecture la retrouvera."""
		with contextlib.suppress(Unreachable), self.pusher.open_push() as repository:
			destinations = repository.destinations()
			for publication in filter(follows_log, repository.publications().values()):
				for name in destinations.keys() & publication.destinations:
					self._follow(repository, publication, destinations[name])

	def _follow(self, repository: PushRepository, publication: Publication, destination: Destination) -> None:
		key = (publication.name, destination.name)
		now = self.pusher.clock.now()
		told = repository.told(*key)
		if told is None:
			start = {model.DAILY: int(now.timestamp())}
			repository.tell(*key, start.get(publication.trigger, repository.last_logged()))
		elif now >= self.due.get(key, now):
			follow = {model.DAILY: self._report}.get(publication.trigger, self._incidents)
			follow(repository, publication, destination, told)

	def _incidents(
		self, repository: PushRepository, publication: Publication, destination: Destination, told: int
	) -> None:
		"""Les incidents que cette destination n'a pas reçus, une fois passés ceux qui se suivent aussitôt."""
		now = self.pusher.clock.now()
		found = repository.incidents(model.FOLLOWED[publication.trigger], told, now - LOOKBACK, now - SETTLED)
		if (found != []) and (now - found[0].at >= QUIET):
			self._leave(repository, publication, destination, found, found[-1].identifier)

	def _report(
		self, repository: PushRepository, publication: Publication, destination: Destination, told: int
	) -> None:
		"""Le bilan du dernier jour, une fois son heure passée depuis le précédent."""
		now = self.pusher.clock.now()
		if not schedule.due(now, self.daily, datetime.fromtimestamp(told).astimezone()):
			return
		found = repository.incidents(model.FOLLOWED[model.DAILY], 0, now - LOOKBACK, now)
		if (found != []) or (publication.empty):
			self._leave(repository, publication, destination, found, int(now.timestamp()))
		else:
			repository.tell(publication.name, destination.name, int(now.timestamp()))

	def _leave(
		self,
		repository: PushRepository,
		publication: Publication,
		destination: Destination,
		found: list[LogEntry],
		mark: int,
	) -> None:
		"""Rend et envoie ces lignes du log ; mark est ce que la destination aura alors reçu."""
		key = (publication.name, destination.name)
		documents = self.pusher.render(publication, replace(self.pusher.antenna(repository), log=tuple(found)))
		if len(documents) < len(publication.documents):
			self.due[key] = self.pusher.clock.now() + timedelta(minutes=publication.gap)
			return
		self.due[key] = NEVER
		self.run(lambda: self._send(publication, destination, tuple(documents), mark))

	def _send(
		self, publication: Publication, destination: Destination, documents: tuple[Rendered, ...], mark: int
	) -> None:
		"""Les tentatives de la destination ; réussi, l'envoi se retient."""
		key = (publication.name, destination.name)
		try:
			if self.pusher.deliver_queued(destination, publication.name, documents).success:
				with self.pusher.open_push() as repository:
					repository.tell(*key, mark)
		except Unreachable as error:
			log.error(t("push: what was sent could not be noted: {error}").format(error=error))
		finally:
			self.due[key] = self.pusher.clock.now() + timedelta(minutes=publication.gap)

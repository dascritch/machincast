"""Les envois de Machin cast (https://github.com/dascritch/machincast/issues/123).

Les publications de la grille (model.GRID, https://github.com/dascritch/machincast/issues/303) se rendent au début de
l'antenne, au retour de Machin player, à chaque relecture de la grille (point « cast.grid_reread », après un événement ou
une session changés dans l'interface), et chaque heure ; ce qui n'a pas changé ne repart pas, même après une relance de
Machin player (https://github.com/dascritch/machincast/issues/1124).

À chaque changement d'événement ou de titre (points « cast.event_start » et « cast.sound_start »), le Pusher attend
SETTLE secondes, puis lit les destinations, les publications et
l'antenne, et rend les documents de chaque publication active déclenchée par l'antenne (model.ON_AIR). Vers chacune de
ses destinations ne partent que ses documents qui ont changé depuis leur dernier envoi réussi à cette destination : le
nom d'une émission qui ne change pas ne repart pas à chaque titre. Les changements rapprochés ne font qu'un envoi.

Chaque destination envoie dans son propre fil (Worker), l'un après l'autre : rien n'attend l'antenne, ni les autres
destinations. Un envoi abandonné après ses tentatives est un incident au log, « push failed », une fois par heure au
plus et par destination, tant qu'elle échoue ; un envoi réussi la remet à zéro. Un document qui ne se rend pas est un
incident de sa publication, de même.

Une destination modifiée dans l'interface vaut sans rien redémarrer
(https://github.com/dascritch/machincast/issues/788) :
- un envoi en attente relit sa destination en base avant chaque tentative : il part à l'adresse, par le mode et avec les
  secrets enregistrés à ce moment, ou il est abandonné, sans incident, si elle a été supprimée ;
- la file d'une destination ne s'allonge pas : les documents plus récents d'une publication remplacent ceux qui
  attendent encore ; une destination qui échoue n'accumule pas des envois vers une adresse périmée ;
- une destination modifiée reçoit de nouveau tous les documents de ses publications au prochain envoi, même ceux qui
  n'ont pas changé : l'adresse nouvelle n'attend pas un changement de contenu.

Tout cela vaut pour un dépôt de fichiers. Un message, e-mail ou publication sur un réseau social, se lirait deux fois
(https://github.com/dascritch/machincast/issues/1152) : il ne part que quand son contenu change, avec tous les documents de
sa publication, jamais au démarrage de Machin cast, ni parce que sa destination a changé, ni après l'heure s'il a échoué.
"""

import logging
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any

from machincast.clock import Clock
from machincast.plugins.repository import Opener, Unreachable
from machincast.shared.parameters import WrongSecretKey
from machincast_push import model, rendering, sending
from machincast_push.antenna import Antenna, Show, weeks_within, within
from machincast_push.model import Destination, Publication
from machincast_push.push_repository import AirRepository, PushRepository
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import Outcome

log = logging.getLogger(__name__)

SETTLE = 2.0
"""L'attente après un changement, en secondes, avant de lire l'antenne : un événement et son premier sonore ne font qu'un
envoi."""
INCIDENT_GAP = timedelta(hours=1)
"""Une ligne d'incident par heure au plus, par destination, ou par publication qui ne se rend pas."""
LOOKBACK = timedelta(days=1)
"""Un incident plus ancien ne part plus (https://github.com/dascritch/machincast/issues/687)."""
GRID_REFRESH = 3600.0
"""La grille se relit chaque heure, en secondes : les jours passent, et la grille change aussi sans l'interface."""
FAILED = "push failed"
"""Le type de l'incident au log, en anglais, comme ceux du cœur."""


class Withdrawn(Exception):
	"""La destination d'un envoi en attente a été supprimée : l'envoi est abandonné."""


def incident_message(subject: str, reason: str) -> str:
	return f"“{subject}”: {reason}"


@dataclass
class Incidents:
	"""Les échecs des destinations et des publications : record(sujet, raison, instant) écrit l'incident au log, une
	fois par heure au plus et par sujet, tant qu'il échoue."""

	record: Callable[[str, str, datetime], None]
	last: dict[str, datetime] = field(default_factory=dict)
	"""Le dernier incident noté, par « destination nom » ou « publication nom »."""
	lock: threading.Lock = field(default_factory=threading.Lock)

	def failed(self, subject: str, reason: str, instant: datetime, kind: str = "destination") -> None:
		"""L'échec d'une destination, ou d'une publication (kind) : noté s'il n'y en a pas eu depuis une heure."""
		key = f"{kind} {subject}"
		with self.lock:
			previous = self.last.get(key)
			due = (previous is None) or (instant - previous >= INCIDENT_GAP)
			if due:
				self.last[key] = instant
		if due:
			self.record(subject, reason, instant)

	def succeeded(self, subject: str, kind: str = "destination") -> None:
		with self.lock:
			self.last.pop(f"{kind} {subject}", None)


def narrowed(publication: Publication, antenna: Antenna) -> Antenna:
	"""L'antenne telle que cette publication la publie : pour la grille, les jours et les rediffusions qu'elle règle."""
	if publication.trigger != model.GRID:
		return antenna
	return replace(
		antenna,
		shows=within(antenna.shows, antenna.now, publication.days, reruns=publication.reruns),
		week_shows=weeks_within(antenna.week_shows, antenna.now, publication.days, reruns=publication.reruns),
		days=publication.days,
	)


Work = tuple[Destination, str, tuple[Rendered, ...]]
"""Un envoi à faire : la destination, la publication, ses documents."""


def merged(older: tuple[Rendered, ...], newer: tuple[Rendered, ...]) -> tuple[Rendered, ...]:
	"""Les documents d'un envoi qui attend encore, mis à jour par un envoi plus récent de la même publication : le plus
	récent de chaque fichier, ceux de l'ancien d'abord (https://github.com/dascritch/machincast/issues/788)."""
	by_name = {}
	for document in (*older, *newer):
		by_name[document.filename] = document
	return tuple(by_name.values())


class Worker:
	"""Le fil d'une destination : il envoie ses documents l'un après l'autre, sans retenir l'antenne. Un envoi d'une
	publication qui attend déjà le sien s'y fond : la file ne s'allonge pas (https://github.com/dascritch/machincast/issues/788)."""

	def __init__(self, deliver: Callable[[Destination, str, tuple[Rendered, ...]], object], name: str) -> None:
		self.deliver = deliver
		self.waiting: dict[str, Work] = {}
		"""Les envois qui attendent, par publication, dans l'ordre de leur arrivée."""
		self.condition = threading.Condition()
		self.thread = threading.Thread(target=self._run, name=f"push {name}", daemon=True)
		self.thread.start()

	def put(self, destination: Destination, publication: str, documents: tuple[Rendered, ...]) -> None:
		with self.condition:
			waiting = self.waiting.get(publication)
			if waiting is not None:
				documents = merged(waiting[2], documents)
			self.waiting[publication] = (destination, publication, documents)
			self.condition.notify()

	def _next(self) -> Work:
		"""L'envoi qui attend depuis le plus longtemps."""
		with self.condition:
			while self.waiting == {}:
				self.condition.wait()
			publication = next(iter(self.waiting))
			return self.waiting.pop(publication)

	def _run(self) -> None:
		while True:
			destination, publication, documents = self._next()
			try:
				self.deliver(destination, publication, documents)
			except Exception:
				log.exception(t("push: the destination “{name}” failed").format(name=destination.name))


@dataclass
class Pusher:
	"""Les envois de Machin cast : open_push ouvre le dépôt à son rôle, antenna en tire l'antenne
	du moment, key est la clé des secrets."""

	open_push: Opener[PushRepository]
	antenna: Callable[[AirRepository], Antenna]
	key: str | None
	clock: Clock
	incidents: Incidents
	attempt: sending.Attempt
	"""Une tentative d'envoi, par le mode de la destination (https://github.com/dascritch/machincast/issues/1138)."""
	grid: Callable[[AirRepository, int], tuple[Show, ...]]
	"""La grille, du premier jour de la semaine en cours au dernier de tant de jours à venir, pour les publications de la grille
	(https://github.com/dascritch/machincast/issues/303, https://github.com/dascritch/machincast/issues/760)."""
	weeks: Callable[[AirRepository, int], tuple[Show, ...]]
	"""Les semaines entières de la grille horaire, pour tant de jours publiés : du premier jour de la semaine en cours au
	dimanche de celle du dernier jour (https://github.com/dascritch/machincast/issues/760)."""
	settle: float = SETTLE
	wait: Callable[[float], bool] | None = None
	"""L'attente entre deux tentatives, vraie pour arrêter ; celle de la fin de l'antenne sans elle."""
	sent: dict[tuple[str, str, str], tuple[bytes, Destination, str]] = field(default_factory=dict)
	"""Le dernier contenu envoyé, ou en cours d'envoi, par publication, destination et nom de fichier, avec la
	destination telle qu'elle était, et sa révision : modifiée, elle reçoit de nouveau le document
	(https://github.com/dascritch/machincast/issues/788)."""
	is_message: Callable[[Destination], bool] = lambda _destination: False
	"""Vrai si les envois à cette destination sont des messages (https://github.com/dascritch/machincast/issues/1152)."""
	announced: dict[tuple[str, str], list[Rendered]] = field(default_factory=dict)
	"""Le dernier message vu, par publication et destination."""
	workers: dict[str, Worker] = field(default_factory=dict)
	stop: threading.Event = field(default_factory=threading.Event)
	lock: threading.Lock = field(default_factory=threading.Lock)
	timers: dict[str, threading.Timer] = field(default_factory=dict)
	"""L'envoi qui attend, par déclencheur."""

	def announce(self, _data: Any = None) -> None:
		"""Un changement d'événement ou de titre : l'envoi part après SETTLE secondes ; un changement qui arrive avant
		n'en fait pas un autre."""
		self._schedule(model.ON_AIR)

	def announce_grid(self, _data: Any = None) -> None:
		"""La grille a pu changer (points « cast.grid_reread » et « cast.air_back ») : les publications de la grille se rendent de nouveau,
		et partent si elles ont changé."""
		self._schedule(model.GRID)

	def start(self, _data: Any = None) -> None:
		"""Le début de l'antenne : la grille se publie, puis se relit chaque GRID_REFRESH, pour suivre les jours qui
		passent et les changements faits sans l'interface ; ce qui n'a pas changé ne repart pas."""
		stop = self.stop = threading.Event()
		self.announce_grid()

		def tick() -> None:
			while not stop.wait(GRID_REFRESH):
				self.announce_grid()

		threading.Thread(target=tick, name="push grid clock", daemon=True).start()

	def _schedule(self, trigger: str) -> None:
		with self.lock:
			if (trigger in self.timers) or (self.stop.is_set()):
				return
			timer = threading.Timer(self.settle, self._timed, (trigger,))
			timer.daemon = True
			self.timers[trigger] = timer
			timer.start()

	def _timed(self, trigger: str) -> None:
		with self.lock:
			self.timers.pop(trigger, None)
		try:
			self.push(trigger)
		except Exception:
			log.exception(t("push: the antenna could not be read"))

	def push(self, trigger: str = model.ON_AIR) -> None:
		"""Rend les documents de chaque publication active de ce déclencheur, et confie à chacune de ses destinations
		ceux qui ont changé."""
		try:
			with self.open_push() as repository:
				destinations, publications = repository.destinations(), repository.publications()
				wanted = [one for one in publications.values() if (one.enabled) and (one.trigger == trigger)]
				if wanted == []:
					return
				antenna = self.read(repository, trigger, max(one.days for one in wanted))
		except (Unreachable, WrongSecretKey) as error:
			log.error(t("push: the antenna could not be read: {error}").format(error=error))
			return
		for publication in wanted:
			self._publish(publication, destinations, antenna)

	def read(self, repository: AirRepository, trigger: str, days: int) -> Antenna:
		"""L'antenne du moment, avec les incidents du dernier jour s'ils déclenchent, ou la grille de tant de jours."""
		if trigger in model.LOG_LEVELS:
			now = self.clock.now()
			found = repository.incidents(model.LOG_LEVELS[trigger], 0, now - LOOKBACK, now)
			return replace(self.antenna(repository), log=tuple(found))
		if trigger != model.GRID:
			return self.antenna(repository)
		return Antenna(now=self.clock.now(), shows=self.grid(repository, days), week_shows=self.weeks(repository, days))

	def render(self, publication: Publication, antenna: Antenna) -> list[Rendered]:
		"""Les documents de la publication ; celui qui ne se rend pas manque, et c'est un incident."""
		found = []
		for document in publication.documents:
			try:
				found.append(rendering.render_document(document, antenna, publication.name))
			except rendering.RenderingError as error:
				self.incidents.failed(publication.name, str(error), self.clock.now(), kind="publication")
		if len(found) == len(publication.documents):
			self.incidents.succeeded(publication.name, kind="publication")
		return found

	def _publish(self, publication: Publication, destinations: dict[str, Destination], antenna: Antenna) -> None:
		rendered = self.render(publication, narrowed(publication, antenna))
		for name in publication.destinations:
			destination = destinations.get(name)
			if destination is not None:
				changed = self._to_send(publication, destination, rendered)
				if changed != []:
					if name not in self.workers:
						self.workers[name] = Worker(self.deliver_queued, name)
					self.workers[name].put(destination, publication.name, tuple(changed))

	def _to_send(self, publication: Publication, destination: Destination, rendered: list[Rendered]) -> list[Rendered]:
		"""Ce qui part vers cette destination : d'un dépôt, les fichiers qui ont changé ; d'un message, tout, ou rien."""
		if self.is_message(destination):
			return self._message(publication, destination, rendered)
		changed = []
		for document in rendered:
			key = (publication.name, destination.name, document.filename)
			sent = (document.content, destination, destination.revision)
			if self.sent.get(key) != sent:
				self.sent[key] = sent
				changed.append(document)
		return changed

	def _message(self, publication: Publication, destination: Destination, rendered: list[Rendered]) -> list[Rendered]:
		"""Un message entier, si son contenu a changé depuis le dernier vu, parti ou non : trop tard, il serait faux. Le
		premier vu ne part pas : Machin cast qui démarre ne sait pas s'il a déjà été lu. Incomplet, il ne part pas."""
		if len(rendered) < len(publication.documents):
			return []
		key = (publication.name, destination.name)
		known = self.announced.get(key)
		self.announced[key] = rendered
		if (known is None) or (known == rendered):
			return []
		return rendered

	def current(self, name: str) -> Destination:
		"""La destination telle qu'elle est enregistrée maintenant, avec ses secrets, qui ne se déchiffrent que là, pour
		elle seule ; lève Withdrawn si elle a été supprimée (https://github.com/dascritch/machincast/issues/788)."""
		with self.open_push() as repository:
			found = repository.destination(name, self.key)
		if found is None:
			raise Withdrawn
		return found

	def deliver_queued(self, destination: Destination, publication: str, documents: tuple[Rendered, ...]) -> Outcome:
		"""Un envoi de la file d'une destination : chaque tentative part vers la destination telle qu'elle est
		enregistrée à ce moment, ou telle qu'elle était à la tentative d'avant si la base ne répond plus ; supprimée,
		l'envoi est abandonné, sans incident (https://github.com/dascritch/machincast/issues/788)."""
		known: Destination | None = None

		def trying(queued: Destination, sent: Sequence[Rendered]) -> Outcome:
			nonlocal known
			try:
				known = self.current(queued.name)
			except (Unreachable, WrongSecretKey) as error:
				if known is None:
					return Outcome(success=False, reason=str(error))
				log.warning(
					t("push: the destination “{name}” is not read again: {error}").format(name=queued.name, error=error)
				)
			return self.attempt(known, sent)

		try:
			return self.deliver(destination, publication, documents, trying)
		except Withdrawn:
			for document in documents:
				self.sent.pop((publication, destination.name, document.filename), None)
			log.info(t("push: “{name}” was deleted, its sending is dropped").format(name=destination.name))
			return Outcome(success=False, reason="destination deleted")

	def deliver(
		self,
		destination: Destination,
		publication: str,
		documents: tuple[Rendered, ...],
		trying: sending.Attempt | None = None,
	) -> Outcome:
		"""Les tentatives d'un envoi, dans le fil de la destination ; un abandon est un incident, et ses documents
		repartiront au prochain changement."""
		outcome = sending.deliver(destination, documents, (self.wait) or (self.stop.wait), (trying) or (self.attempt))
		if outcome.success:
			self.incidents.succeeded(destination.name)
			return outcome
		for document in documents:
			self.sent.pop((publication, destination.name, document.filename), None)
		self.incidents.failed(destination.name, f"{publication}: {outcome.reason}", self.clock.now())
		return outcome

	def close(self, _data: Any = None) -> None:
		"""La fin de l'antenne : ce qui est rendu part encore, sans nouvelle tentative ; start la recommence."""
		self.stop.set()
		with self.lock:
			for timer in self.timers.values():
				timer.cancel()
			self.timers.clear()

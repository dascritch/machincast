"""Les envois de Machin player (https://github.com/dascritch/machincast/issues/123).

À chaque changement d'événement ou de titre (points « player.event_start » et « player.sound_start »), le Pusher attend
SETTLE secondes, le temps que Machin player publie son nouvel état, puis lit les destinations, les publications et
l'antenne, et rend les documents de chaque publication active déclenchée par l'antenne (model.ON_AIR). Vers chacune de
ses destinations ne partent que ses documents qui ont changé depuis leur dernier envoi réussi à cette destination : le
nom d'une émission qui ne change pas ne repart pas à chaque titre. Les changements rapprochés ne font qu'un envoi.

Chaque destination envoie dans son propre fil (Worker), l'un après l'autre : rien n'attend l'antenne, ni les autres
destinations. Un envoi abandonné après ses tentatives est un incident au log, « push failed », une fois par heure au
plus et par destination, tant qu'elle échoue ; un envoi réussi la remet à zéro. Un document qui ne se rend pas est un
incident de sa publication, de même.
"""

import logging
import queue
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

import psycopg
from psycopg.rows import TupleRow

from machincast.clock import Clock
from machincast.shared.parameters import WrongSecretKey
from machincast_push import model, rendering, sending
from machincast_push.antenna import Antenna
from machincast_push.model import Destination, Publication
from machincast_push.rendering import Rendered
from machincast_push.texts import t

log = logging.getLogger(__name__)

Connection = psycopg.Connection[TupleRow]

SETTLE = 2.0
"""L'attente après un changement, en secondes, avant de lire l'antenne : Machin player publie son état au pas suivant."""
INCIDENT_GAP = timedelta(hours=1)
"""Une ligne d'incident par heure au plus, par destination, ou par publication qui ne se rend pas."""
FAILED = "push failed"
"""Le type de l'incident au log, en anglais, comme ceux du cœur."""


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


Work = tuple[Destination, str, tuple[Rendered, ...]]
"""Un envoi à faire : la destination, la publication, ses documents."""


class Worker:
	"""Le fil d'une destination : il envoie ses documents l'un après l'autre, sans retenir l'antenne."""

	def __init__(self, deliver: Callable[[Destination, str, tuple[Rendered, ...]], object], name: str) -> None:
		self.deliver = deliver
		self.waiting: queue.SimpleQueue[Work | None] = queue.SimpleQueue()
		self.thread = threading.Thread(target=self._run, name=f"push {name}", daemon=True)
		self.thread.start()

	def put(self, destination: Destination, publication: str, documents: tuple[Rendered, ...]) -> None:
		self.waiting.put((destination, publication, documents))

	def close(self) -> None:
		self.waiting.put(None)

	def _run(self) -> None:
		while True:
			found = self.waiting.get()
			if found is None:
				return
			destination, publication, documents = found
			try:
				self.deliver(destination, publication, documents)
			except Exception:
				log.exception(t("push: the destination “{name}” failed").format(name=destination.name))


@dataclass
class Pusher:
	"""Les envois de Machin player : connect ouvre une connexion au rôle de la lecture, antenna lit l'antenne du
	moment, key est la clé des secrets."""

	connect: Callable[[], Connection]
	antenna: Callable[[Connection], Antenna]
	key: str | None
	clock: Clock
	incidents: Incidents
	settle: float = SETTLE
	sent: dict[tuple[str, str, str], bytes] = field(default_factory=dict)
	"""Le dernier contenu envoyé, ou en cours d'envoi, par publication, destination et nom de fichier."""
	workers: dict[str, Worker] = field(default_factory=dict)
	stop: threading.Event = field(default_factory=threading.Event)
	lock: threading.Lock = field(default_factory=threading.Lock)
	timer: threading.Timer | None = None

	def announce(self, _data: Any = None) -> None:
		"""Un changement d'événement ou de titre : l'envoi part après SETTLE secondes ; un changement qui arrive avant
		n'en fait pas un autre."""
		with self.lock:
			if (self.timer is not None) or (self.stop.is_set()):
				return
			self.timer = threading.Timer(self.settle, self._timed)
			self.timer.daemon = True
			self.timer.start()

	def _timed(self) -> None:
		with self.lock:
			self.timer = None
		try:
			self.push()
		except Exception:
			log.exception(t("push: the antenna could not be read"))

	def push(self) -> None:
		"""Rend les documents de chaque publication active déclenchée par l'antenne, et confie à chacune de ses
		destinations ceux qui ont changé."""
		with self.connect() as connection:
			try:
				with connection.transaction():
					destinations = model.read_destinations(connection, self.key)
					publications = model.read_publications(connection)
			except WrongSecretKey as error:
				log.error(str(error))
				return
			antenna = self.antenna(connection)
		for publication in publications.values():
			if (publication.enabled) and (publication.trigger == model.ON_AIR):
				self._publish(publication, destinations, antenna)

	def _render(self, publication: Publication, antenna: Antenna) -> list[Rendered]:
		found = []
		for document in publication.documents:
			try:
				found.append(rendering.render_document(document, antenna, publication.name))
			except rendering.RenderingError as error:
				self.incidents.failed(
					publication.name, f"{document.filename}: {error}", self.clock.now(), kind="publication"
				)
		if len(found) == len(publication.documents):
			self.incidents.succeeded(publication.name, kind="publication")
		return found

	def _publish(self, publication: Publication, destinations: dict[str, Destination], antenna: Antenna) -> None:
		rendered = self._render(publication, antenna)
		for name in publication.destinations:
			destination = destinations.get(name)
			if destination is not None:
				changed = []
				for document in rendered:
					key = (publication.name, name, document.filename)
					if self.sent.get(key) != document.content:
						self.sent[key] = document.content
						changed.append(document)
				if changed != []:
					if name not in self.workers:
						self.workers[name] = Worker(self.deliver, name)
					self.workers[name].put(destination, publication.name, tuple(changed))

	def deliver(self, destination: Destination, publication: str, documents: tuple[Rendered, ...]) -> sending.Outcome:
		"""Les tentatives d'un envoi, dans le fil de la destination ; un abandon est un incident, et ses documents
		repartiront au prochain changement."""
		outcome = sending.deliver(destination, documents, self.stop.wait)
		if outcome.success:
			self.incidents.succeeded(destination.name)
			return outcome
		for document in documents:
			self.sent.pop((publication, destination.name, document.filename), None)
		self.incidents.failed(destination.name, f"{publication}: {outcome.reason}", self.clock.now())
		return outcome

	def close(self, _data: Any = None) -> None:
		"""L'arrêt de la diffusion : les fils finissent leur envoi en cours, sans nouvelle tentative."""
		self.stop.set()
		with self.lock:
			if self.timer is not None:
				self.timer.cancel()
				self.timer = None
		for worker in self.workers.values():
			worker.close()

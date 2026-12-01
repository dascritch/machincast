"""Les envois de Machin player (https://github.com/dascritch/machincast/issues/123).

À chaque changement d'événement ou de titre (points « player.event_start » et « player.sound_start »), le Pusher attend
SETTLE secondes, le temps que Machin player publie son nouvel état, puis lit les canaux et l'antenne, et rend le
template de chaque canal actif. Un document identique au dernier que ce canal a rendu n'est pas renvoyé : le texte
public d'un événement qui ne change pas ne repart pas à chaque titre. Les changements rapprochés ne font qu'un envoi.

Chaque canal envoie dans son propre fil (Worker), l'un après l'autre, avec ses tentatives : rien n'attend l'antenne, ni
les autres canaux. Un envoi abandonné, ou un template qui ne se rend pas, est un incident au log, « push failed », une
fois par heure au plus et par canal, tant que ce canal échoue (Incidents) ; un envoi réussi le remet à zéro.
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
from machincast_push import channels, rendering, sending
from machincast_push.antenna import Antenna
from machincast_push.channels import Channel
from machincast_push.texts import t

log = logging.getLogger(__name__)

Connection = psycopg.Connection[TupleRow]

SETTLE = 2.0
"""L'attente après un changement, en secondes, avant de lire l'antenne : Machin player publie son état au pas suivant."""
INCIDENT_GAP = timedelta(hours=1)
"""Une ligne d'incident par heure au plus, par canal."""
FAILED = "push failed"
"""Le type de l'incident au log, en anglais, comme ceux du cœur."""


def incident_message(channel: str, reason: str) -> str:
	return f"“{channel}”: {reason}"


@dataclass
class Incidents:
	"""Les échecs des canaux : record(canal, raison, instant) écrit l'incident au log, une fois par heure au plus et
	par canal, tant qu'il échoue."""

	record: Callable[[str, str, datetime], None]
	last: dict[str, datetime] = field(default_factory=dict)
	lock: threading.Lock = field(default_factory=threading.Lock)

	def failed(self, channel: str, reason: str, instant: datetime) -> None:
		with self.lock:
			previous = self.last.get(channel)
			due = (previous is None) or (instant - previous >= INCIDENT_GAP)
			if due:
				self.last[channel] = instant
		if due:
			self.record(channel, reason, instant)

	def succeeded(self, channel: str) -> None:
		with self.lock:
			self.last.pop(channel, None)


class Worker:
	"""Le fil d'un canal : il envoie ses documents l'un après l'autre, sans retenir l'antenne."""

	def __init__(self, deliver: Callable[[Channel, str], object], name: str) -> None:
		self.deliver = deliver
		self.waiting: queue.SimpleQueue[tuple[Channel, str] | None] = queue.SimpleQueue()
		self.thread = threading.Thread(target=self._run, name=f"push {name}", daemon=True)
		self.thread.start()

	def put(self, channel: Channel, document: str) -> None:
		self.waiting.put((channel, document))

	def close(self) -> None:
		self.waiting.put(None)

	def _run(self) -> None:
		while True:
			found = self.waiting.get()
			if found is None:
				return
			channel, document = found
			try:
				self.deliver(channel, document)
			except Exception:
				log.exception(t("push: the channel “{name}” failed").format(name=channel.name))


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
	sent: dict[str, str] = field(default_factory=dict)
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
		"""Rend le template de chaque canal actif, et confie à son fil chaque document nouveau."""
		with self.connect() as connection:
			try:
				with connection.transaction():
					found = channels.read_channels(connection, self.key)
			except WrongSecretKey as error:
				log.error(str(error))
				return
			antenna = self.antenna(connection)
		for channel in found:
			if channel.enabled:
				self._render(channel, antenna)

	def _render(self, channel: Channel, antenna: Antenna) -> None:
		try:
			document = rendering.render(channel.template, antenna, channel.name)
		except rendering.RenderingError as error:
			self.incidents.failed(channel.name, f"template: {error}", self.clock.now())
			return
		if self.sent.get(channel.name) == document:
			return
		self.sent[channel.name] = document
		if channel.name not in self.workers:
			self.workers[channel.name] = Worker(self.deliver, channel.name)
		self.workers[channel.name].put(channel, document)

	def deliver(self, channel: Channel, document: str) -> sending.Outcome:
		"""Les tentatives d'un envoi, dans le fil du canal ; un abandon est un incident."""
		outcome = sending.deliver(channel, document, self.stop.wait)
		if outcome.success:
			self.incidents.succeeded(channel.name)
		else:
			self.incidents.failed(channel.name, outcome.reason, self.clock.now())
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

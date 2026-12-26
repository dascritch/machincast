"""Les flux de Machin player vers les relais (https://github.com/dascritch/machincast/issues/386).

Au démarrage de la diffusion (« player.service_start »), la station lit les destinations actives et bien réglées, et
lance pour chacune un fil (Streamer) : il encode le son de l'antenne (machincast_streaming.encoding), ouvre la source
sur le relais (machincast_streaming.icecast), et lui envoie le flux. À chaque sonore qui commence
(« player.sound_start »), son texte public, masquage appliqué, devient le titre du flux. À l'arrêt de la diffusion
(« player.service_stop »), les fils s'arrêtent, et ferment leurs sources.

Un échec, encodage impossible, relais injoignable ou qui refuse la source, coupure, est un incident au log, « stream
failed », noté une fois tant que la destination échoue : le fil réessaie, sans relancer Machin player, après le délai
de la destination (retry_delay, 10 secondes par défaut), au plus max_attempts fois de suite (3 par défaut), une perte du
flux en cours comprise ; un envoi réussi le réarme. Les tentatives épuisées, un incident le dit
(https://github.com/dascritch/machincast/issues/822), et le fil réessaie toutes les EXHAUSTED_DELAY secondes, sans autre
incident, jusqu'à ce que le relais accepte la source. WITHOUT_SOUND secondes sans aucun son capté sont un échec aussi, et
la capture repart (https://github.com/dascritch/machincast/issues/1115). Chaque changement de l'état du flux s'écrit, pour l'interface
(machincast_streaming.states) ; un refus 403 ou 409 vérifie si le point de diffusion est déjà occupé, sur l'URL de sortie. Un titre refusé par l'administration du relais est consigné au journal, sans incident : le son
passe. La station relit les destinations toutes les RELOAD secondes : une destination changée dans la fenêtre du
plugin repart avec ses nouveaux réglages, une destination retirée ou désactivée s'arrête, une nouvelle démarre.
"""

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Any

from machincast.configuration import Audio
from machincast.plugins.repository import Unreachable
from machincast.shared import parameters
from machincast_streaming import icecast, states
from machincast_streaming.destinations import FORMATS, Destination
from machincast_streaming.encoding import Encoding, EncodingFailed
from machincast_streaming.texts import t

log = logging.getLogger(__name__)

FAILED = "stream failed"
"""Le type de l'incident au log, en anglais, comme ceux du cœur."""
RELOAD = 30.0
"""Secondes entre deux lectures des destinations."""
EXHAUSTED_DELAY = 60.0
"""Secondes entre deux essais, une fois les tentatives de la destination épuisées."""
WITHOUT_SOUND = 10.0
"""Secondes sans rien de capté qui font un échec ; un silence à l'antenne donne des données à chaque demi-seconde."""
PULL = 0.2
"""Secondes d'attente d'un morceau encodé."""


@dataclass
class Shared:
	"""Ce que les fils des destinations partagent : la sortie audio, le nom public par défaut, l'écriture des
	incidents, l'horloge, le délai entre deux essais, et l'écriture de l'état de chaque flux."""

	audio: Callable[[], Audio]
	public_text: str
	incident: Callable[[str, datetime], None]
	now: Callable[[], datetime]
	retry: Callable[[Destination], float] = lambda destination: float(destination.retry_delay)
	publish: Callable[[states.State], None] = lambda _state: None


def incident_message(name: str, reason: str) -> str:
	return t("“{name}”: {reason}").format(name=name, reason=reason)


class Streamer(threading.Thread):
	"""Le fil d'une destination."""

	def __init__(self, destination: Destination, shared: Shared, title: str = "") -> None:
		super().__init__(name=f"stream {destination.name}", daemon=True)
		self.destination = destination
		self.shared = shared
		self.stopping = threading.Event()
		self.lock = threading.Lock()
		self.title = title
		self.new_title = False
		self.failing = False
		"""L'incident de l'échec en cours est noté : le prochain attend un envoi réussi."""
		self.sending = False
		"""Le flux est ouvert, et des données partent."""
		self.attempt = 0
		"""Les tentatives de suite depuis le dernier envoi réussi."""
		self.state = states.State(destination.name, states.CONNECTING, alert=destination.alert)
		"""Le dernier état écrit."""

	def retitle(self, title: str) -> None:
		with self.lock:
			self.title = title
			self.new_title = True

	def halt(self) -> None:
		self.stopping.set()

	def _fail(self, reason: str) -> None:
		message = incident_message(self.destination.name, reason)
		log.warning(message)
		if not self.failing:
			self.failing = self._note(message)

	def _note(self, message: str) -> bool:
		"""Note l'incident dans le log, si la base le permet : injoignable, elle n'arrête pas les tentatives
		(https://github.com/dascritch/machincast/issues/1073)."""
		try:
			self.shared.incident(message, self.shared.now())
		except Unreachable as error:
			log.warning(t("streaming: incident unwritable: {error}").format(error=error))
			return False
		return True

	def publish(self, state: str, reason: str = "", until: datetime | None = None) -> None:
		"""Écrit l'état du flux, pour l'interface ; une base injoignable ne le gêne pas."""
		self.state = states.State(
			self.destination.name,
			state,
			self.attempt,
			self.destination.max_attempts,
			reason,
			until,
			self.destination.alert,
			self.shared.now(),
		)
		self.republish()

	def republish(self) -> None:
		try:
			self.shared.publish(replace(self.state, at=self.shared.now()))
		except (Unreachable, parameters.WrongSecretKey) as error:
			log.debug(t("streaming: state unwritable: {error}").format(error=error))

	def _reason(self, error: Exception) -> str:
		"""Pourquoi la connexion a échoué ; un point refusé (403, 409) vérifie, sur l'URL de sortie, s'il est déjà
		occupé."""
		reason = str(error)
		if (isinstance(error, icecast.Refused)) and (error.status in (403, 409)):
			occupied = icecast.occupied(self.destination)
			if occupied:
				return (
					reason
					+ " — "
					+ t("the mount is already taken by another source: it is on air at {url}").format(
						url=self.destination.output_url
					)
				)
		return reason

	def run(self) -> None:
		encoding: Encoding | None = None
		while not self.stopping.is_set():
			self.sending = False
			if self.attempt < self.destination.max_attempts:
				self.attempt += 1
				self.publish(states.CONNECTING)
			try:
				if encoding is None:
					encoding = Encoding(self.destination, self.shared.audio())
				self._send(encoding)
			except (EncodingFailed, icecast.Refused) as error:
				reason = self._reason(error)
				self._fail(reason)
				if (isinstance(error, EncodingFailed)) and (encoding is not None):
					encoding.stop()
					encoding = None
				self.stopping.wait(self._delay(reason))
		if encoding is not None:
			encoding.stop()
		self.publish(states.STOPPED)

	def _delay(self, reason: str) -> float:
		"""Les secondes avant l'essai suivant, que l'interface connaît tant qu'il reste des tentatives."""
		if self.attempt < self.destination.max_attempts:
			delay = self.shared.retry(self.destination)
			self.publish(states.RETRY, reason, self.shared.now() + timedelta(seconds=delay))
			return delay
		if self.state.state != states.FAILED:
			self._exhausted(reason)
		return EXHAUSTED_DELAY

	def _exhausted(self, reason: str) -> None:
		"""Les tentatives sont épuisées : un incident le dit, une fois."""
		message = t("Unable to connect to the streaming server for {name}: {reason}").format(
			name=self.destination.name, reason=reason
		)
		log.warning(message)
		self._note(message)
		self.publish(states.FAILED, reason)

	def _stream_name(self) -> str:
		return (self.destination.stream_name) or (self.shared.public_text)

	def _send(self, encoding: Encoding) -> None:
		"""Ouvre la source, puis lui envoie le flux jusqu'à l'arrêt ; lève Refused ou EncodingFailed."""
		source = icecast.Source(self.destination, self._stream_name())
		try:
			with self.lock:
				title = self.title
				# En MP3 et en AAC, le titre en cours est redonné au relais ; en Ogg, il est dans le flux chaîné.
				self.new_title = (title != "") and (not encoding.chained)
			# Le relais attend les en-têtes d'un flux Ogg dès l'ouverture de la source.
			encoding.rechain(title)
			heard = time.monotonic()
			while not self.stopping.is_set():
				self._follow_title(encoding)
				if time.monotonic() - heard > WITHOUT_SOUND:
					raise EncodingFailed(t("no sound captured for {seconds:g} seconds").format(seconds=WITHOUT_SOUND))
				failure = encoding.failure()
				if failure is not None:
					raise EncodingFailed(failure)
				data = encoding.pull(PULL)
				if data != b"":
					heard = time.monotonic()
					try:
						source.send(data)
					except OSError as error:
						raise icecast.Refused(t("the relay cut the source: {error}").format(error=error)) from None
					if not self.sending:
						self.sending = True
						self.failing = False
						self.attempt = 0
						self.publish(states.LIVE)
		finally:
			source.close()

	def _follow_title(self, encoding: Encoding) -> None:
		with self.lock:
			if not self.new_title:
				return
			self.new_title = False
			title = self.title
		if not FORMATS[self.destination.format].admin_titles:
			encoding.rechain(title)
			return
		try:
			icecast.update_title(self.destination, title)
		except icecast.Refused as error:
			log.warning(incident_message(self.destination.name, str(error)))


@dataclass
class Station:
	"""Les fils des destinations de Machin player."""

	read: Callable[[], list[Destination]]
	"""Les destinations à envoyer : actives et bien réglées."""
	shared: Shared
	reload: Callable[[], float] = lambda: RELOAD
	streamers: dict[str, Streamer] = field(default_factory=dict)
	title: str = ""
	lock: threading.Lock = field(default_factory=threading.Lock)
	stopping: threading.Event = field(default_factory=threading.Event)
	watcher: threading.Thread | None = None

	def start(self, _data: Any = None) -> None:
		"""Démarre les destinations, puis leur relecture."""
		self.stopping.clear()
		self.refresh()
		self.watcher = threading.Thread(target=self._watch, name="stream destinations", daemon=True)
		self.watcher.start()

	def _watch(self) -> None:
		while not self.stopping.wait(self.reload()):
			self.refresh()
			self.heartbeat()

	def heartbeat(self) -> None:
		"""Redonne l'état de chaque flux, pour que l'interface voie que Machin player tourne
		(machincast_streaming.states.STALE)."""
		with self.lock:
			streamers = list(self.streamers.values())
		for streamer in streamers:
			streamer.republish()

	def refresh(self) -> None:
		"""Les destinations relues : une destination changée repart, une retirée s'arrête, une nouvelle démarre ; une
		base injoignable laisse les flux en cours."""
		try:
			wanted = {}
			for destination in self.read():
				wanted[destination.name] = destination
		except (Unreachable, parameters.WrongSecretKey) as error:
			log.warning(t("streaming: destinations unreadable: {error}").format(error=error))
			return
		with self.lock:
			if self.stopping.is_set():
				return
			for name, streamer in list(self.streamers.items()):
				if wanted.get(name) != streamer.destination:
					streamer.halt()
					del self.streamers[name]
			for name, destination in wanted.items():
				if name not in self.streamers:
					streamer = Streamer(destination, self.shared, self.title)
					self.streamers[name] = streamer
					streamer.start()

	def sound_start(self, data: Any) -> None:
		"""Le texte public du sonore qui commence devient le titre de chaque flux."""
		title = data.get("public_text")
		if not isinstance(title, str):
			return
		with self.lock:
			self.title = title
			for streamer in self.streamers.values():
				streamer.retitle(title)

	def stop(self, _data: Any = None) -> None:
		"""Arrête les fils, et attend qu'ils aient fermé leurs sources."""
		self.stopping.set()
		with self.lock:
			streamers = list(self.streamers.values())
			self.streamers = {}
		for streamer in streamers:
			streamer.halt()
		for streamer in streamers:
			streamer.join(icecast.TIMEOUT)

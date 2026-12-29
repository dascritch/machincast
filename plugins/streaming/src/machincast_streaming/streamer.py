"""Les flux de Machin cast vers les relais (https://github.com/dascritch/machincast/issues/386).

Au début de l'antenne (« cast.air_start »), la station lit les destinations actives et bien réglées, et
lance pour chacune un fil (Streamer) : il encode le son de l'antenne (machincast_streaming.encoding), ouvre la source
sur le relais (machincast_streaming.icecast), et lui envoie le flux. À chaque sonore qui commence
(« cast.sound_start »), son texte public, masquage appliqué, devient le titre du flux. À la fin de l'antenne
(« cast.air_stop »), les fils s'arrêtent, et ferment leurs sources.

Un échec est un incident au log, « stream failed », noté une fois tant que la destination échoue, et le fil réessaie,
sans relancer Machin cast (https://github.com/dascritch/machincast/issues/822,
https://github.com/dascritch/machincast/issues/1115) :

- un refus du relais, erreur 4xx, toutes les retry_delay secondes de la destination, 30 par défaut, au plus max_attempts
  fois de suite, 3 par défaut ; puis le fil renonce, un incident le dit, et la destination ne repart que changée dans la
  fenêtre du plugin, ou à la prochaine diffusion ;
- une panne, toute autre erreur, relais injoignable, erreur 5xx, coupure, encodage impossible ou WITHOUT_SOUND secondes
  sans aucun son capté, toutes les outage_delay secondes, 60 par défaut, sans limite ; aussitôt, la première fois, si
  le flux était ouvert depuis au moins ce délai.

Chaque changement de l'état du flux s'écrit, pour l'interface
(machincast_streaming.states) ; un refus 403 ou 409 vérifie si le point de diffusion est déjà occupé, sur l'URL de sortie. Un titre refusé par l'administration du relais est consigné au journal, sans incident : le son
passe. La station relit les destinations toutes les RELOAD secondes : une destination changée dans la fenêtre du
plugin repart avec ses nouveaux réglages, une destination retirée ou désactivée s'arrête, une nouvelle démarre.

Machin player relancé avant la fin de l'antenne (« cast.air_back », https://github.com/dascritch/machincast/issues/1123) :
un flux qui attend son prochain essai, ou qui y a renoncé, repart aussitôt ; un flux ouvert garde sa connexion. Si la
sortie virtuelle a disparu avec Machin player, il envoie un blanc jusqu'à son retour
(https://github.com/dascritch/machincast/issues/1254) : le relais couperait une source muette. Il capte ensuite de nouveau
l'antenne. Sans Machin player, un flux qui échoue attend son retour, sans incident.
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
from machincast_streaming.destinations import CBR, FORMATS, Destination
from machincast_streaming.encoding import Encoding, EncodingFailed
from machincast_streaming.texts import t

log = logging.getLogger(__name__)

FAILED = "stream failed"
"""Le type de l'incident au log, en anglais, comme ceux du cœur."""
RELOAD = 30.0
"""Secondes entre deux lectures des destinations."""
WITHOUT_SOUND = 10.0
"""Secondes sans rien de capté qui font un échec ; un silence à l'antenne donne des données à chaque demi-seconde."""
LOST = 1.0
"""Secondes sans rien de capté qui font une capture perdue, sans Machin player."""
WINDOW = 10.0
"""Secondes de capture sur lesquelles son débit se mesure."""
ENOUGH = 0.8
"""La part du débit attendu en deçà de laquelle une capture perd du son."""
REOPENINGS = 3
"""Réouvertures de suite d'une capture qui perd du son."""
PULL = 0.2
"""Secondes d'attente d'un morceau encodé."""


@dataclass
class Shared:
	"""Ce que les fils des destinations partagent : la sortie audio, le nom public par défaut, l'écriture des
	incidents, l'horloge, le délai après un refus, l'écriture de l'état de chaque flux, et le délai après une panne."""

	audio: Callable[[], Audio]
	public_text: str
	incident: Callable[[str, datetime], None]
	now: Callable[[], datetime]
	retry: Callable[[Destination], float] = lambda destination: float(destination.retry_delay)
	publish: Callable[[states.State], None] = lambda _state: None
	outage: Callable[[Destination], float] = lambda destination: float(destination.outage_delay)
	on_air: Callable[[], bool] = lambda: True
	"""Machin player est-il à l'antenne ?"""


def incident_message(name: str, reason: str) -> str:
	return t("“{name}”: {reason}").format(name=name, reason=reason)


class Flow:
	"""Le débit de la capture (https://github.com/dascritch/machincast/issues/1123) : une capture qui perd du son donne
	moins que le débit constant de sa destination, sans erreur. Un débit variable ne dit rien, et n'est pas mesuré."""

	def __init__(self, destination: Destination) -> None:
		self.expected = 0.0
		"""Octets par seconde."""
		if destination.mode == CBR:
			self.expected = destination.bitrate * 1000 / 8
		self.losses = 0
		"""Les fenêtres de suite où la capture a perdu du son."""
		self.start()

	def start(self) -> None:
		self.seconds, self.received = 0.0, 0

	def lossy(self, received: int, seconds: float) -> bool:
		"""Ce que la capture a donné, et le temps qu'elle a pris : vrai à la fin d'une fenêtre où elle a perdu du son."""
		self.seconds += seconds
		self.received += received
		if self.seconds < WINDOW:
			return False
		lossy = self.received < ENOUGH * self.expected * self.seconds
		self.losses = {True: self.losses + 1, False: 0}[lossy]
		self.start()
		return lossy


class Streamer(threading.Thread):
	"""Le fil d'une destination."""

	def __init__(self, destination: Destination, shared: Shared, title: str = "") -> None:
		super().__init__(name=f"stream {destination.name}", daemon=True)
		self.destination = destination
		self.shared = shared
		self.stopping = threading.Event()
		self.waking = threading.Event()
		"""Écourte l'attente du prochain essai, ou relance la capture : l'arrêt, le retour de Machin player, ou une
		capture qui perd du son."""
		self.lock = threading.Lock()
		self.title = title
		self.new_title = False
		self.failing = False
		"""L'incident de l'échec en cours est noté : le prochain attend un envoi réussi."""
		self.sending = False
		"""Le flux est ouvert, et des données partent."""
		self.encoding: Encoding | None = None
		self.flow = Flow(destination)
		self.heard = 0.0
		"""L'instant monotone où la capture a donné du son pour la dernière fois."""
		self.opened = 0.0
		"""L'instant monotone où le flux en cours s'est ouvert."""
		self.attempt = 0
		"""Les tentatives depuis le dernier envoi réussi."""
		self.refusals = 0
		"""Les refus du relais, de suite."""
		self.state = states.State(destination.name, states.CONNECTING, alert=destination.alert)
		"""Le dernier état écrit."""

	def retitle(self, title: str) -> None:
		with self.lock:
			self.title = title
			self.new_title = True

	def halt(self) -> None:
		self.stopping.set()
		self.waking.set()

	def resume(self) -> None:
		"""Machin player est revenu : un flux qui n'est pas ouvert réessaie aussitôt, avec toutes ses tentatives ; un flux
		ouvert capte de nouveau l'antenne, dont la sortie virtuelle est une autre."""
		self.attempt = 0
		self.refusals = 0
		self.waking.set()

	def _pause(self, delay: float | None) -> None:
		"""Attend delay secondes, ou sans limite, sauf si on l'écourte."""
		self.waking.wait(delay)
		self.waking.clear()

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
		while not self.stopping.is_set():
			self.attempt += 1
			self.publish(states.CONNECTING)
			try:
				self._send(self._capture())
			except (EncodingFailed, icecast.Refused) as error:
				self._recover(error)
		self._release()
		self.publish(states.STOPPED)

	def _to_recapture(self) -> bool:
		"""On le demande, ou Machin player est parti, et sa sortie virtuelle avec lui."""
		silent = time.monotonic() - self.heard > LOST
		return any([self.waking.is_set(), all([silent, not self.shared.on_air()])])

	def _capture(self) -> Encoding:
		"""L'encodage en cours, ou un nouveau, sur la carte de l'antenne telle qu'elle est ; un blanc sans Machin player."""
		if self.encoding is None:
			audio = {True: self.shared.audio(), False: None}[self.shared.on_air()]
			self.encoding = Encoding(self.destination, audio)
		return self.encoding

	def _release(self) -> None:
		if self.encoding is not None:
			self.encoding.stop()
			self.encoding = None

	def _recapture(self) -> Encoding:
		"""Capte de nouveau l'antenne, sans fermer la source : les auditeurs restent connectés."""
		self.waking.clear()
		self._release()
		encoding = self._capture()
		with self.lock:
			title = self.title
		encoding.rechain(title)
		self.heard = time.monotonic()
		self.flow.start()
		return encoding

	def _pull(self, encoding: Encoding) -> bytes:
		"""Ce que l'encodage donne ; une capture qui perd du son est rouverte, REOPENINGS fois de suite au plus, puis un
		incident le dit."""
		asked = time.monotonic()
		data = encoding.pull(PULL)
		if self.flow.lossy(len(data), time.monotonic() - asked):
			if self.flow.losses <= REOPENINGS:
				log.warning(incident_message(self.destination.name, t("the capture loses sound, opened again")))
				self.waking.set()
			elif not self.failing:
				self._fail(t("the capture of the antenna loses sound, even opened again"))
		return data

	def _recover(self, error: EncodingFailed | icecast.Refused) -> None:
		"""Attend l'essai suivant, ou, sans Machin player, son retour : son arrêt n'est pas une panne du stream."""
		sent = self.sending
		# Avant de lire on_air : un retour de Machin player à cet instant réveille l'attente.
		self.sending = False
		if isinstance(error, EncodingFailed):
			self._release()
		reason = self._reason(error)
		if not self.shared.on_air():
			log.info(incident_message(self.destination.name, reason))
			self.publish(states.STOPPED)
			self._pause(None)
			return
		self._fail(reason)
		self._wait(reason, sent=sent, refused=(isinstance(error, icecast.Refused)) and (error.definitive()))

	def _wait(self, reason: str, *, sent: bool, refused: bool) -> None:
		"""Attend l'essai suivant, que l'interface annonce ; trop de refus de suite, le fil renonce."""
		self.refusals = {True: self.refusals + 1, False: 0}[refused]
		delay = {True: self.shared.retry, False: self.shared.outage}[refused](self.destination)
		if (sent) and (time.monotonic() - self.opened >= delay):
			# Coupé en pleine diffusion : aussitôt, sauf si le relais coupe à peine la source acceptée.
			delay = 0.0
		if self.refusals >= self.destination.max_attempts:
			self._give_up(reason)
			return
		self.publish(states.RETRY, reason, self.shared.now() + timedelta(seconds=delay))
		self._pause(delay)

	def _give_up(self, reason: str) -> None:
		"""Un incident le dit, et le fil attend la fin de l'antenne, un changement de sa destination, ou le retour de Machin
		player."""
		message = t("Unable to connect to the streaming server for {name}: {reason}").format(
			name=self.destination.name, reason=reason
		)
		log.warning(message)
		self._note(message)
		self.publish(states.FAILED, reason)
		self._pause(None)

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
			self.heard = time.monotonic()
			while not self.stopping.is_set():
				if self._to_recapture():
					encoding = self._recapture()
				self._follow_title(encoding)
				if time.monotonic() - self.heard > WITHOUT_SOUND:
					raise EncodingFailed(t("no sound captured for {seconds:g} seconds").format(seconds=WITHOUT_SOUND))
				failure = encoding.failure()
				if failure is not None:
					raise EncodingFailed(failure)
				data = self._pull(encoding)
				if data != b"":
					self.heard = time.monotonic()
					try:
						source.send(data)
					except OSError as error:
						raise icecast.Refused(t("the relay cut the source: {error}").format(error=error)) from None
					if not self.sending:
						self.sending = True
						self.opened = time.monotonic()
						self.failing = False
						self.attempt = 0
						self.refusals = 0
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
	"""Les fils des destinations de Machin cast."""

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
		"""Redonne l'état de chaque flux, pour que l'interface voie que Machin cast tourne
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

	def resume(self, _data: Any = None) -> None:
		"""Machin player est revenu avant la fin de l'antenne."""
		with self.lock:
			for streamer in self.streamers.values():
				streamer.resume()

	def sound_start(self, data: Any) -> None:
		"""Le texte public du sonore qui commence devient le titre de chaque flux."""
		title = data["sound"].public_text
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

"""Les flux de Machin player vers les relais (https://github.com/dascritch/machincast/issues/386).

Au démarrage de la diffusion (« player.service_start »), la station lit les destinations actives et bien réglées, et
lance pour chacune un fil (Streamer) : il encode le son de l'antenne (machincast_streaming.encoding), ouvre la source
sur le relais (machincast_streaming.icecast), et lui envoie le flux. À chaque sonore qui commence
(« player.sound_start »), son texte public, masquage appliqué, devient le titre du flux. À l'arrêt de la diffusion
(« player.service_stop »), les fils s'arrêtent, et ferment leurs sources.

Un échec, encodage impossible, relais injoignable ou qui refuse la source, coupure, est un incident au log, « stream
failed », noté une fois tant que la destination échoue : le fil réessaie toutes les RETRY secondes, et un envoi
réussi le réarme. Un titre refusé par l'administration du relais est consigné au journal, sans incident : le son
passe. La station relit les destinations toutes les RELOAD secondes : une destination changée dans la fenêtre du
plugin repart avec ses nouveaux réglages, une destination retirée ou désactivée s'arrête, une nouvelle démarre.
"""

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

import psycopg

from machincast.configuration import Audio
from machincast.shared import parameters
from machincast_streaming import icecast
from machincast_streaming.destinations import FORMATS, Destination
from machincast_streaming.encoding import Encoding, EncodingFailed
from machincast_streaming.texts import t

log = logging.getLogger(__name__)

FAILED = "stream failed"
"""Le type de l'incident au log, en anglais, comme ceux du cœur."""
RETRY = 5.0
"""Secondes entre deux essais d'une destination qui échoue."""
RELOAD = 30.0
"""Secondes entre deux lectures des destinations."""
PULL = 0.2
"""Secondes d'attente d'un morceau encodé."""


@dataclass
class Shared:
	"""Ce que les fils des destinations partagent : la sortie audio, le nom public par défaut, l'écriture des
	incidents, l'horloge, et le délai entre deux essais."""

	audio: Callable[[], Audio]
	public_text: str
	incident: Callable[[str, datetime], None]
	now: Callable[[], datetime]
	retry: Callable[[], float] = lambda: RETRY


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

	def retitle(self, title: str) -> None:
		with self.lock:
			self.title = title
			self.new_title = True

	def halt(self) -> None:
		self.stopping.set()

	def _fail(self, reason: str) -> None:
		log.warning(incident_message(self.destination.name, reason))
		if not self.failing:
			self.failing = True
			self.shared.incident(incident_message(self.destination.name, reason), self.shared.now())

	def run(self) -> None:
		encoding: Encoding | None = None
		while not self.stopping.is_set():
			try:
				if encoding is None:
					encoding = Encoding(self.destination, self.shared.audio())
				self._send(encoding)
			except (EncodingFailed, icecast.Refused) as error:
				self._fail(str(error))
				if (isinstance(error, EncodingFailed)) and (encoding is not None):
					encoding.stop()
					encoding = None
				self.stopping.wait(self.shared.retry())
		if encoding is not None:
			encoding.stop()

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
			while not self.stopping.is_set():
				self._follow_title(encoding)
				failure = encoding.failure()
				if failure is not None:
					raise EncodingFailed(failure)
				data = encoding.pull(PULL)
				if data != b"":
					try:
						source.send(data)
					except OSError as error:
						raise icecast.Refused(t("the relay cut the source: {error}").format(error=error)) from None
					self.failing = False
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

	def refresh(self) -> None:
		"""Les destinations relues : une destination changée repart, une retirée s'arrête, une nouvelle démarre ; une
		base injoignable laisse les flux en cours."""
		try:
			wanted = {}
			for destination in self.read():
				wanted[destination.name] = destination
		except (psycopg.Error, parameters.WrongSecretKey) as error:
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

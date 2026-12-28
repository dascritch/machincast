"""Le test de diffusion d'une destination (https://github.com/dascritch/machincast/issues/822).

Sur l'URL de sortie, un lecteur écoute le flux :

- s'il est déjà ouvert, la diffusion est active : le test ne s'y mêle pas, et le bouton ouvre l'application de
  l'environnement qui l'écoute (machincast_streaming.card) ;
- sinon, le test se connecte au relais comme Machin cast, lui envoie un blanc et le titre TITLE, puis vérifie
  sur l'URL de sortie que le flux est ouvert, avec ce blanc et ce titre (en Ogg, le titre est dans le flux : seul le
  flux ouvert se vérifie), et se ferme.

Un relais Icecast ne donne le titre à un auditeur qu'après 16 000 octets de son : le blanc s'envoie sans s'arrêter
pendant que l'auditeur écoute, dans un fil à lui (https://github.com/dascritch/machincast/issues/1188).
"""

import contextlib
import threading
import time
from collections.abc import Iterator

from machincast_streaming import icecast
from machincast_streaming.destinations import FORMATS, Destination
from machincast_streaming.encoding import Encoding, EncodingFailed
from machincast_streaming.texts import t

TITLE = "Test de diffusion"
"""Le titre que le test envoie, en français quelle que soit la langue (c'est ce que les auditeurs liraient)."""
WAIT = 10.0
"""Secondes laissées au relais pour donner le flux à l'écoute."""
STEP = 0.2


def active(destination: Destination) -> bool:
	"""Le flux de l'URL de sortie est déjà ouvert : une diffusion est active."""
	return (destination.output_url != "") and (icecast.listen(destination.output_url).open)


def run(destination: Destination, stream_name: str, wait: float = WAIT, step: float = STEP) -> None:
	"""Envoie un blanc et le titre du test, vérifie qu'ils arrivent à l'écoute, puis ferme ; lève Refused, ou
	EncodingFailed, avec la raison."""
	encoding = Encoding(destination, None)
	try:
		source = icecast.Source(destination, stream_name)
		try:
			_check(destination, encoding, source, wait, step)
		finally:
			source.close()
	finally:
		encoding.stop()


class Ear:
	"""Un auditeur de l'URL de sortie."""

	def __init__(self, destination: Destination) -> None:
		self.destination = destination
		self.admin = FORMATS[destination.format].admin_titles
		self.last = icecast.Listening(open=False)
		"""Ce qu'il a trouvé la dernière fois."""
		self.heard = threading.Event()
		"""Le flux est ouvert, au titre du test."""
		self.over = threading.Event()
		"""Le test est fini."""

	def listen(self, step: float) -> None:
		"""Écoute, et recommence, jusqu'au flux attendu ou à la fin du test."""
		while (not self.heard.is_set()) and (not self.over.wait(step)):
			self.last = icecast.listen(self.destination.output_url)
			if (self.last.open) and ((not self.admin) or (self.last.title == TITLE)):
				self.heard.set()

	def missing(self) -> str:
		"""Ce qui n'est pas arrivé à l'écoute."""
		url = self.destination.output_url
		if not self.last.open:
			return t("the stream is not open on {url}, the relay does not give it back").format(url=url)
		return t("the stream is open on {url}, but its title is “{title}” and not “{expected}”").format(
			url=url, title=(self.last.title) or (""), expected=TITLE
		)


@contextlib.contextmanager
def _listening(destination: Destination, step: float) -> Iterator[Ear]:
	"""Un auditeur écoute, dans un fil à lui, le temps du bloc."""
	ear = Ear(destination)
	threading.Thread(target=ear.listen, args=(step,), daemon=True).start()
	try:
		yield ear
	finally:
		ear.over.set()


def _check(destination: Destination, encoding: Encoding, source: icecast.Source, wait: float, step: float) -> None:
	"""Envoie le blanc, et le titre après le premier morceau, jusqu'à ce que l'auditeur les entende."""
	encoding.rechain(TITLE)
	untitled = FORMATS[destination.format].admin_titles
	end = time.monotonic() + wait
	with _listening(destination, step) as ear:
		while (not ear.heard.is_set()) and (time.monotonic() < end):
			if (_sent(encoding, source, step)) and (untitled):
				icecast.update_title(destination, TITLE)
				untitled = False
		if not ear.heard.is_set():
			raise icecast.Refused(ear.missing())


def _sent(encoding: Encoding, source: icecast.Source, step: float) -> bool:
	"""Ce que l'encodage a donné part au relais ; False s'il n'a rien donné dans le délai."""
	failure = encoding.failure()
	if failure is not None:
		raise EncodingFailed(failure)
	data = encoding.pull(step)
	if data == b"":
		return False
	try:
		source.send(data)
	except OSError as error:
		raise icecast.Refused(t("the relay cut the source: {error}").format(error=error)) from None
	return True

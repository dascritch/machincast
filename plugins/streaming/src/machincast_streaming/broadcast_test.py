"""Le test de diffusion d'une destination (https://github.com/dascritch/machincast/issues/822).

Sur l'URL de sortie, un lecteur écoute le flux :

- s'il est déjà ouvert, la diffusion est active : le test ne s'y mêle pas, et le bouton ouvre l'application de
  l'environnement qui l'écoute (machincast_streaming.card) ;
- sinon, le test se connecte au relais comme Machin player, lui envoie un blanc et le titre TITLE, puis vérifie
  sur l'URL de sortie que le flux est ouvert, avec ce blanc et ce titre (en Ogg, le titre est dans le flux : seul le
  flux ouvert se vérifie), et se ferme.
"""

import time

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


def _check(destination: Destination, encoding: Encoding, source: icecast.Source, wait: float, step: float) -> None:
	encoding.rechain(TITLE)
	admin = FORMATS[destination.format].admin_titles
	titled = False
	end = time.monotonic() + wait
	last: icecast.Listening | None = None
	while time.monotonic() < end:
		failure = encoding.failure()
		if failure is not None:
			raise EncodingFailed(failure)
		data = encoding.pull(step)
		if data != b"":
			try:
				source.send(data)
			except OSError as error:
				raise icecast.Refused(t("the relay cut the source: {error}").format(error=error)) from None
			if (admin) and (not titled):
				icecast.update_title(destination, TITLE)
				titled = True
			last = icecast.listen(destination.output_url)
			if (last.open) and ((not admin) or (last.title == TITLE)):
				return
	raise icecast.Refused(_missing(destination, last, admin=admin))


def _missing(destination: Destination, last: icecast.Listening | None, *, admin: bool) -> str:
	if (last is None) or (not last.open):
		return t("the stream is not open on {url}, the relay does not give it back").format(url=destination.output_url)
	if admin:
		return t("the stream is open on {url}, but its title is “{title}” and not “{expected}”").format(
			url=destination.output_url, title=(last.title) or (""), expected=TITLE
		)
	return t("the stream is not open on {url}").format(url=destination.output_url)

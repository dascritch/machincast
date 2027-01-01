"""L'enregistrement, dans Machin cast (https://github.com/dascritch/machincast/issues/733).

Un sonore qui suit un feed choisi s'enregistre du moment où il prend l'antenne à celui où il la quitte, dans un fil à part :
Machin cast n'attend jamais un enregistrement, sauf à la fin de l'antenne, le temps que le fichier se finisse.

- Un blanc, que ne suit aucun sonore, le finit aussi.
- Chaque fichier est nouveau, au nom du sonore et de l'heure. Il s'écrit sous un nom provisoire, et prend le sien une fois
  fini : ce qu'une panne a coupé se reconnaît, et reste.
- Une source qui se tait, ou qui refuse, finit le fichier en cours ; l'enregistrement la rouvre toutes les RETRY secondes,
  dans un nouveau fichier. C'est un incident au log, un seul tant qu'elle échoue.
"""

import logging
import os
import threading
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

import numpy
from numpy.typing import NDArray

from machincast.plugins.repository import Opener, Unreachable
from machincast.protection import create_sound
from machincast.shared.feed_access import Authentication
from machincast.sound_writer import EncodingFailed, SoundWriter
from machincast_live_recording.live_source import SourceLost
from machincast_live_recording.recordings import Settings, file_name
from machincast_live_recording.recordings_repository import RecordingsRepository
from machincast_live_recording.texts import t

log = logging.getLogger(__name__)

RETRY = 5.0
"""Secondes avant de rouvrir une source perdue."""
PATIENCE = 50
"""Lectures sans rien, d'un cinquième de seconde, après lesquelles la source est perdue : dix secondes."""
FINISHING = 15.0
"""Secondes laissées à un enregistrement pour finir son fichier, à la fin de l'antenne."""
PROVISIONAL = ".partiel"

Sound = NDArray[numpy.float32]


class Live(Protocol):
	"""Une source ouverte : machincast_live_recording.live_source.LiveSource."""

	sampling: int

	def read(self) -> Sound | None: ...

	def close(self) -> None: ...


def unwritable(directory: str) -> str:
	"""Pourquoi Machin cast ne peut pas écrire dans ce répertoire ; vide s'il le peut."""
	if not Path(directory).is_dir():
		return t("The broadcast service does not find the directory {directory}.").format(directory=directory)
	if not os.access(directory, os.W_OK | os.X_OK):
		return t("The broadcast service may not write in {directory}.").format(directory=directory)
	return ""


class Session(threading.Thread):
	"""L'enregistrement d'un sonore, tant qu'il est à l'antenne."""

	def __init__(
		self,
		title: str,
		settings: Settings,
		off_air: Callable[[], bool],
		open_source: Callable[[], Live],
		incident: Callable[[str], None],
		now: Callable[[], datetime],
	) -> None:
		"""off_air : le sonore a quitté l'antenne, même si aucun autre ne l'a suivi."""
		super().__init__(name="live recording", daemon=True)
		self.title = title
		self.settings = settings
		self.off_air = off_air
		self.open_source = open_source
		self.incident = incident
		self.now = now
		self.stopping = threading.Event()
		self.failing = False
		"""L'incident de l'échec en cours est noté : le prochain attend un nouveau son."""

	def run(self) -> None:
		while not self._over():
			try:
				self._record()
			except (SourceLost, EncodingFailed, OSError) as error:
				self._fail(str(error))
			self.stopping.wait(RETRY)

	def _over(self) -> bool:
		"""Plus rien à enregistrer : un autre sonore a commencé, ou un blanc."""
		if self.off_air():
			self.stopping.set()
		return self.stopping.is_set()

	def _fail(self, reason: str) -> None:
		if not self.failing:
			self.incident(t("“{title}” is not recorded: {reason}").format(title=self.title, reason=reason))
		self.failing = True

	def _record(self) -> None:
		"""Un fichier, du premier son reçu à l'arrêt, ou à la perte de la source."""
		source = self.open_source()
		try:
			sound = self._next(source)
			if sound is None:
				return
			with self._file(source.sampling) as writer:
				while sound is not None:
					writer.write(sound)
					sound = self._next(source)
		finally:
			source.close()

	def _next(self, source: Live) -> Sound | None:
		"""Le son suivant ; None à l'arrêt."""
		for _attempt in range(PATIENCE):
			if self._over():
				return None
			sound = source.read()
			if sound is not None:
				return sound
		raise SourceLost(t("no sound for {delay} seconds").format(delay=PATIENCE // 5))

	@contextmanager
	def _file(self, sampling: int) -> Iterator[SoundWriter]:
		"""Le fichier se finit, même si la source est perdue ; s'il ne peut pas l'être, il garde son nom provisoire, sauf
		vide."""
		path = Path(self.settings.directory) / file_name(self.title, self.now(), self.settings.extension)
		provisional = path.with_name(path.name + PROVISIONAL)
		provisional.open("xb").close()
		try:
			writer = SoundWriter(provisional, self.settings.encoder(), sampling)
			try:
				yield writer
			finally:
				writer.end()
				create_sound(provisional, path)
				self.failing = False
				log.info(t("recorded: {path}").format(path=path))
		finally:
			if (provisional.exists()) and (provisional.stat().st_size == 0):
				# fichier de MachinCast : le fichier provisoire de cet enregistrement, resté vide.
				provisional.unlink()


class Recorder:
	def __init__(
		self,
		open_recordings: Opener[RecordingsRepository],
		on_air: Callable[[], str | None],
		open_source: Callable[[str, Authentication | None], Live],
		now: Callable[[], datetime],
	) -> None:
		"""on_air : l'adresse du stream à l'antenne, vide pour un fichier ou un blanc ; None sans nouvelle de Machin player,
		dont une relance ne coupe pas un enregistrement."""
		self.open_recordings = open_recordings
		self.on_air = on_air
		self.open_source = open_source
		self.now = now
		self.session: Session | None = None

	def sound_start(self, data: Mapping[str, Any]) -> None:
		"""Le sonore précédent ne s'enregistre plus ; celui-ci, s'il suit un feed choisi."""
		self._stop()
		address, sound = self.on_air(), data["sound"]
		if not address:
			return
		try:
			with self.open_recordings() as repository:
				settings, feed = repository.settings(), repository.feed_of(sound.identifier)
				if feed not in settings.feeds:
					return
				authentication = repository.authentication(feed)
		except Unreachable as error:
			log.error(t("live recording: settings unreadable: {error}").format(error=error))
			return
		self.session = Session(
			(sound.title) or (sound.public_text),
			settings,
			lambda: self.on_air() not in (address, None),
			lambda: self.open_source(address, authentication),
			self._incident,
			self.now,
		)
		self.session.start()

	def air_stop(self, _data: Mapping[str, Any]) -> None:
		"""La fin de l'antenne, ou l'arrêt de Machin cast : le fichier en cours se finit d'abord."""
		stopped = self._stop()
		if stopped is not None:
			stopped.join(FINISHING)

	def _stop(self) -> Session | None:
		stopped, self.session = self.session, None
		if stopped is not None:
			stopped.stopping.set()
		return stopped

	def _incident(self, message: str) -> None:
		log.warning(message)
		try:
			with self.open_recordings() as repository:
				repository.note_incident(message, self.now())
		except Unreachable as error:
			log.error(t("live recording: incident unwritable: {error}").format(error=error))

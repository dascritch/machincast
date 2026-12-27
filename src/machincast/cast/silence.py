"""Le blanc entendu à l'antenne (https://github.com/dascritch/machincast/issues/1133).

Le voyant « Blanc » demande une interface ouverte, et Machin player mesure chaque sonore avant la carte, tant qu'il
tourne. Machin cast, lui, écoute le port de monitoring de la carte pendant qu'un sonore est à l'antenne : un blanc de la
durée et au niveau des paramètres du service ([dead_air]) est un incident au log, un seul, et le retour du son s'y note.

Un sonore est attendu d'après le dernier état publié : Machin player tué ou figé, l'antenne muette est bien un blanc.
Arrêté, sans rien à diffuser ou dans un blanc prévu entre deux sonores, rien n'est attendu, et rien ne s'écoute.

L'écoute vient d'un port (machincast.listening.level_port) et tourne dans un fil à part : ni Machin player, ni un serveur
audio qui ne répond plus ne la retiennent.
"""

import logging
import threading
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from typing import Any

from machincast.clock import Clock
from machincast.configuration import Audio, DeadAirSettings
from machincast.i18n import N_, _, logged
from machincast.listening.level_port import LevelPort, Listening
from machincast.shared.protocol import player_pb2 as contract
from machincast.unavailable import Unavailable, check

log = logging.getLogger(__name__)

SILENCE_START = "cast.silence_start"
SILENCE_STOP = "cast.silence_stop"
SILENCE = N_("silence on the antenna")
SOUND_BACK = N_("sound back on the antenna")
STEP = 1.0
"""Secondes entre deux relèves de l'écoute."""
MARGIN = timedelta(seconds=2)
"""Ce qui s'ajoute à la durée réglée : Machin player, qui mesure ses sonores avec le même réglage, a le temps de passer
au suivant ou au secours avant qu'un blanc ne se signale ici."""
RETURN = timedelta(seconds=3)
"""Ce que le son doit durer pour être revenu : figé puis réveillé par systemd, qui le tue, Machin player joue encore un
instant ce qu'il avait en réserve."""
REOPENING = 5
"""Relèves vides de suite après lesquelles l'écoute se rouvre."""
NOTHING = float("-inf")

type Note = Callable[[str, str, str, datetime], None]
"""Écrit une ligne au log : son niveau, son type, son message et son instant."""


class Ear:
	"""L'écoute de l'antenne, rouverte tant qu'elle ne donne rien."""

	def __init__(self, levels: LevelPort, audio: Audio) -> None:
		self.levels = levels
		self.audio = audio
		self.problem = ""
		"""Pourquoi la dernière relève n'a rien donné ; vide si elle a donné un niveau."""
		self._listening: Listening | None = None
		self._closed: Listening | None = None
		"""La précédente : aucune autre ne s'ouvre tant qu'elle retient la carte."""
		self._empty = 0

	def peak(self) -> float:
		"""La crête la plus forte depuis la dernière relève, en dB ; NOTHING sans relevé, et problem dit pourquoi."""
		peaks = self._peaks()
		if peaks != []:
			self.problem, self._empty = "", 0
			return max(peaks)
		self._empty += 1
		if self._empty % REOPENING == 0:
			self.close()
		return NOTHING

	def _peaks(self) -> list[float]:
		self.problem = (self.problem) or (N_("the monitoring port gives nothing"))
		peaks: list[float] = []
		try:
			for reading in self._opened().read():
				peaks += reading.peaks
		except Unavailable as error:
			self.problem = str(error)
		return peaks

	def _opened(self) -> Listening:
		if self._listening is None:
			if (self._closed is not None) and (not self._closed.released(0)):
				raise Unavailable(N_("the previous monitoring port has not closed yet"))
			self._listening = self.levels.on_air(self.audio)
		return self._listening

	def close(self) -> None:
		if self._listening is not None:
			self._listening.close()
			self._closed, self._listening = self._listening, None


class Silence:
	"""La surveillance de l'antenne ; note écrit au log, et tell dit un point et ses données aux plugins."""

	def __init__(
		self,
		ear: Ear,
		settings: DeadAirSettings,
		clock: Clock,
		note: Note,
		tell: Callable[[str, Mapping[str, Any]], None],
	) -> None:
		self.ear = ear
		self.settings = settings
		self.clock = clock
		self.note = note
		self.tell = tell
		self.expected = False
		"""Un sonore est à l'antenne, d'après le dernier état publié."""
		self.since: datetime | None = None
		"""Le début du blanc signalé, jusqu'au retour du son."""
		self._back: datetime | None = None
		"""Depuis quand le son s'entend de nouveau, pendant un blanc signalé."""
		self._heard = clock.now()
		"""La dernière fois que l'antenne s'est entendue, ou qu'elle n'avait rien à faire entendre."""

	def follow(self, state: contract.State | None) -> None:
		"""Un état publié, ou None sans Machin player : ce qu'il jouait en disparaissant reste attendu."""
		if state is not None:
			self.expected = (state.status == contract.STATUS_PLAYING) and (state.HasField("current"))

	def run(self, stopping: threading.Event) -> None:
		"""Surveille jusqu'à stopping ; rien à faire sur une sortie sans port de monitoring, comme ALSA."""
		try:
			check(self.ear.audio)
		except Unavailable as error:
			log.info(_("the antenna is not watched for silences: {reason}").format(reason=error))
			return
		while not stopping.wait(STEP):
			self.step()
		self.ear.close()

	def step(self) -> None:
		instant = self.clock.now()
		if (not self.expected) and (self.since is None):
			self.ear.close()
			self._heard = instant
			return
		if self.ear.peak() > self.settings.threshold:
			self._sound(instant)
			return
		self._back = None
		if (self.since is None) and (instant - self._heard >= self.settings.duration + MARGIN):
			self._silence(instant)

	def _silence(self, instant: datetime) -> None:
		self.since = self._heard
		seconds = round((instant - self._heard).total_seconds())
		message = N_("nothing above {threshold} dB heard for {seconds} s").format(
			threshold=f"{self.settings.threshold:g}", seconds=seconds
		)
		if self.ear.problem:
			message = N_("nothing heard for {seconds} s: {reason}").format(seconds=seconds, reason=self.ear.problem)
		self.note("incident", SILENCE, message, instant)
		self.tell(SILENCE_START, {"instant": instant, "since": self.since, "reason": self.ear.problem})

	def _sound(self, instant: datetime) -> None:
		self._heard = instant
		if self.since is None:
			return
		back = (self._back) or (instant)
		if instant - back < RETURN:
			self._back = back
			return
		silent = back - self.since
		self.since, self._back = None, None
		message = N_("the sound came back after {seconds} s of silence").format(seconds=round(silent.total_seconds()))
		log.info(_("{kind}: {message}").format(kind=logged(SOUND_BACK), message=logged(message)))
		self.note("info", SOUND_BACK, message, back)
		self.tell(SILENCE_STOP, {"instant": back, "seconds": silent.total_seconds()})

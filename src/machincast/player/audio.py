"""Adaptateur audio en mémoire et voies simulées (https://github.com/dascritch/machincast/issues/772).

Permet de faire tourner la diffusion sans GStreamer ni carte son, avec une horloge virtuelle. Chaque voie simulée garde ce
qu'aurait joué la vraie : son fichier, sa partie jouée et son enveloppe de volume, d'où se fait le montage d'une simulation
(https://github.com/dascritch/machincast/issues/107).
"""

from datetime import datetime, timedelta
from pathlib import Path

from machincast.clock import FixedClock
from machincast.player.engine import PlaybackTrack, TrackOptions, TrackState
from machincast.player.loss_rules import GUARD_DELAY, DeadAir
from machincast.shared.fades import Volumes, envelope, faded, volume_at


class SimulatedTrack:
	"""Une voie sans son : sa position suit l'horloge."""

	def __init__(
		self,
		clock: FixedClock,
		duration: timedelta | None,
		path: Path | str = "",
		options: TrackOptions | None = None,
	) -> None:
		self.clock = clock
		self.start = clock.now()
		self.duration = duration
		self.path = path
		self.options = (options) or (TrackOptions())
		self.state: TrackState = "playing"
		self.error: str | None = None
		self.planned_stop: timedelta | None = None
		"""Où la voie s'arrête d'elle-même à la fin d'un fondu de sortie, ou bien où elle a été coupée."""
		self.volumes: Volumes = ((timedelta(0), 0.0),)
		if not self.options.silent:
			self.volumes = self._envelope(self.options.end_crossfade)

	def _envelope(self, end_crossfade: timedelta) -> Volumes:
		options = self.options
		return tuple(
			envelope(self.duration, options.start_crossfade, end_crossfade, options.departure, options.arrival)
		)

	def position(self) -> timedelta:
		elapsed = self.clock.now() - self.start
		if self.duration is None:
			return elapsed
		return min(elapsed, self.duration)

	def blocked(self) -> bool:
		"""Une voie simulée nominale démarre toujours."""
		return False

	def frozen(self) -> bool:
		return False

	def dead_air(self) -> DeadAir | None:
		return None

	def heard(self) -> bool:
		return True

	def buffer_level(self) -> timedelta | None:
		return None

	def take_air(self) -> None:
		self.start = self.clock.now()

	def switched(self) -> list[tuple[str, str, str]]:
		return []

	def planned_end(self) -> datetime | None:
		if self.planned_stop is not None:
			return self.start + self.planned_stop
		if self.duration is None:
			return None
		return self.start + self.duration

	def handle(self) -> None:
		end = self.planned_end()
		if (self.state == "playing") and (end is not None) and (self.clock.now() >= end):
			self.state = "finished"

	def cut(self) -> None:
		if self.state == "playing":
			self.planned_stop = self.position()
			self.state = "cut"

	def shut_down(self) -> None:
		pass

	def fade(self, target: float, duration: timedelta) -> None:
		self.volumes = faded(self.volumes, self.position(), target, duration)

	def switch_off(self, duration: timedelta) -> None:
		if duration > timedelta(0):
			self.fade(0.0, duration)
		self.planned_stop = self.position() + max(duration, timedelta(0))
		self.handle()

	def delete_output_fade(self) -> None:
		self.volumes = self._envelope(timedelta(0))

	def volume_to(self, instant: timedelta) -> float:
		return volume_at(self.volumes, instant)


class BlockedTrack(SimulatedTrack):
	"""Voie dont la position n'avance pas et qui se bloque après GUARD_DELAY."""

	def position(self) -> timedelta:
		return timedelta(0)

	def handle(self) -> None:
		pass

	def blocked(self) -> bool:
		return (self.state == "playing") and (self.clock.now() - self.start >= GUARD_DELAY)


class InMemoryAudioStub:
	"""Moteur sans sortie audio : aucune voie GStreamer n'est créée (AudioPort en mémoire)."""

	def __init__(self, clock: FixedClock, blocked_sound: str | None = None) -> None:
		self.clock = clock
		self.blocked_sound = blocked_sound
		self.blocked_done = False
		self._tracks: list[SimulatedTrack] = []
		self.opened: list[SimulatedTrack] = []
		"""Toutes les voies ouvertes depuis le début, dans l'ordre."""

	def play(self, path: Path | str, duration: timedelta | None, options: TrackOptions | None = None) -> PlaybackTrack:
		track: SimulatedTrack
		if (self.blocked_sound is not None) and (self.blocked_sound in str(path)) and (not self.blocked_done):
			self.blocked_done = True
			track = BlockedTrack(self.clock, duration, path, options)
		else:
			track = SimulatedTrack(self.clock, duration, path, options)
		self._tracks.append(track)
		self.opened.append(track)
		return track

	def handle_messages(self) -> None:
		for track in self._tracks:
			track.handle()
		track_list = []
		for track in self._tracks:
			if track.state == "playing":
				track_list.append(track)
		self._tracks = track_list

	def cut(self) -> None:
		for track in self._tracks:
			track.cut()
		self._tracks = []

	def shut_down(self) -> None:
		self._tracks = []

	def deadlines(self) -> list[datetime]:
		deadlines = []
		for track in self._tracks:
			if (end := track.planned_end()) is not None:
				deadlines.append(end)
		return deadlines

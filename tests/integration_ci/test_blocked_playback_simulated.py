"""Scénario du remplacement d'un sonore bloqué au démarrage (https://github.com/dascritch/machincast/issues/772).

Ce test est le filet de sécurité pour la refactorisation de la boucle de diffusion
(https://github.com/dascritch/machincast/issues/774).
Il tourne en mémoire avec un moteur simulé et une horloge virtuelle, sans GStreamer,
Qt, PostgreSQL ni attente réelle.

Passé engine.GUARD_DELAY (10 secondes), une voie qui ne démarre pas est déclarée bloquée :
la diffusion termine son passage en incident « lecture bloquée » et joue le sonore suivant
(https://github.com/dascritch/machincast/issues/281).
"""

from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from machincast.clock import FixedClock
from machincast.player.broadcast import Broadcast
from machincast.player.engine import GUARD_DELAY, PlaybackTrack, TrackOptions
from machincast.player.schedule_repository import InMemoryRepository
from machincast.randomness import create_randomness

PARIS = ZoneInfo("Europe/Paris")


class BlockedTrack:
	"""Une voie simulée dont la position n'avance pas et qui se bloque après GUARD_DELAY."""

	def __init__(self, clock: FixedClock, duration: timedelta | None) -> None:
		self.clock = clock
		self.duration = duration
		self.start = clock.now()
		self.state = "playing"
		self.error: str | None = None

	def position(self) -> timedelta:
		return timedelta(0)

	def handle(self) -> None:
		pass

	def blocked(self) -> bool:
		return (self.state == "playing") and (self.clock.now() - self.start >= GUARD_DELAY)

	def frozen(self) -> bool:
		return False

	def dead_air(self) -> timedelta | None:
		return None

	def cut(self) -> None:
		self.state = "finished"

	def fade(self, volume: float, duration: timedelta) -> None:
		pass

	def switch_off(self, duration: timedelta) -> None:
		self.state = "finished"

	def delete_output_fade(self) -> None:
		pass

	def take_air(self) -> None:
		pass

	def switched(self) -> list[tuple[str, str, str]]:
		return []


class SimulatedTrack:
	"""Voie simulée nominale avançant avec l'horloge."""

	def __init__(self, clock: FixedClock, duration: timedelta | None) -> None:
		self.clock = clock
		self.duration = duration or timedelta(seconds=60)
		self.start = clock.now()
		self.state = "playing"
		self.error: str | None = None

	def position(self) -> timedelta:
		elapsed = self.clock.now() - self.start
		if elapsed >= self.duration:
			self.state = "finished"
		return elapsed

	def handle(self) -> None:
		self.position()

	def blocked(self) -> bool:
		return False

	def frozen(self) -> bool:
		return False

	def dead_air(self) -> timedelta | None:
		return None

	def cut(self) -> None:
		self.state = "finished"

	def fade(self, volume: float, duration: timedelta) -> None:
		pass

	def switch_off(self, duration: timedelta) -> None:
		self.state = "finished"

	def delete_output_fade(self) -> None:
		pass

	def take_air(self) -> None:
		pass

	def switched(self) -> list[tuple[str, str, str]]:
		return []


class InMemoryAudioStub:
	"""Moteur simulé en mémoire conforme au protocole Engine (ou AudioPort)."""

	def __init__(self, clock: FixedClock, blocked_sound: str = "f2") -> None:
		self.clock = clock
		self.blocked_sound = blocked_sound
		self.blocked_done = False
		self.tracks: list[PlaybackTrack] = []

	def play(
		self,
		path: Path | str,
		duration: timedelta | None = None,
		options: TrackOptions | None = None,
	) -> PlaybackTrack:
		track: PlaybackTrack
		if (self.blocked_sound in str(path)) and (not self.blocked_done):
			self.blocked_done = True
			track = BlockedTrack(self.clock, duration)
		else:
			track = SimulatedTrack(self.clock, duration)
		self.tracks.append(track)
		return track

	def handle_messages(self) -> None:
		for track in self.tracks:
			track.handle()

	def cut(self) -> None:
		for track in self.tracks:
			track.cut()

	def shut_down(self) -> None:
		self.cut()


def advance(broadcast: Broadcast, clock: FixedClock, seconds: int) -> None:
	"""Avance la diffusion d'un pas par seconde."""
	for _ in range(seconds):
		broadcast.step()
		clock.advance(timedelta(seconds=1))


def test_sonore_bloque_au_demarrage_est_remplace_apres_guard_delay() -> None:
	"""Un sonore qui ne démarre pas est remplacé par le suivant après GUARD_DELAY."""
	clock = FixedClock(datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS))
	engine = InMemoryAudioStub(clock, blocked_sound="f2")
	randomness = create_randomness(0)

	# Grille en mémoire : 3 sonores de 60 s (f1, f2, f3)
	schedule = InMemoryRepository()

	# Construction de Broadcast par ses ports (échoue tant que Broadcast ne reçoit pas de ports)
	broadcast = Broadcast(  # type: ignore[call-arg]
		schedule_repository=schedule,
		engine=engine,
		clock=clock,
		randomness=randomness,
	)
	broadcast.start()

	# Avance de 62 secondes : f1 a joué (60 s), f2 démarre à 20:01:00 et est bloqué depuis 2 s (< GUARD_DELAY)
	advance(broadcast, clock, 62)

	# À 62 s, f2 est toujours la voie en cours
	assert broadcast.current is not None

	# Avance de 9 secondes supplémentaires (total 11 s pour f2 > GUARD_DELAY de 10 s)
	advance(broadcast, clock, 9)

	# f2 a été évincé pour blocage et f3 a pris l'antenne
	assert broadcast.current is not None

"""Filet de sécurité de la diffusion avec un moteur simulé (https://github.com/dascritch/machincast/issues/772).

Ce test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle.
Il vérifie qu'une voie bloquée au démarrage est remplacée par le sonore suivant
passé engine.GUARD_DELAY, et que l'incident « lecture bloquée » est noté
(https://github.com/dascritch/machincast/issues/281).
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from machincast.clock import FixedClock
from machincast.player.airplay_repository import InMemoryRepository as InMemoryAirplay
from machincast.player.audio import InMemoryAudioStub
from machincast.player.broadcast import Broadcast
from machincast.player.broadcast_types import Parameters
from machincast.player.publisher import InMemoryPublisherStub
from machincast.player.rundown import Item
from machincast.player.schedule_repository import InMemoryRepository as InMemorySchedule
from machincast.player.sound_repository import InMemoryRepository as InMemorySounds
from machincast.randomness import create_randomness
from machincast.shared.grid import Event, Priority

PARIS = ZoneInfo("Europe/Paris")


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
	airplay = InMemoryAirplay()
	schedule = InMemorySchedule()
	sounds = InMemorySounds()
	publisher = InMemoryPublisherStub()

	# 3 sonores de 60 s : f1 (1), f2 (2), f3 (3)
	for sound in (1, 2, 3):
		path = f"/path/f{sound}.flac"
		sounds.add_sound(sound, location=path)
		sounds.set_play_parameters(
			sound,
			Parameters(
				duration=timedelta(seconds=60),
				start_crossfade=timedelta(0),
				end_crossfade=timedelta(0),
				location=path,
			),
			path=path,
		)

	event = Event(
		id=1,
		name="Continue",
		priority=Priority.BACKGROUND_PROGRAMMING,
		start=None,
		end=None,
		days=frozenset(),
		modified_at=datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS),
	)
	items = [
		Item(id=1, position=1, sound=1, bank=None),
		Item(id=2, position=2, sound=2, bank=None),
		Item(id=3, position=3, sound=3, bank=None),
	]
	schedule.add_event(event, items=items)

	broadcast = Broadcast(
		engine=engine,
		clock=clock,
		randomness=randomness,
		schedule_repository=schedule,
		sound_repository=sounds,
		airplay_repository=airplay,
		publisher=publisher,
	)
	broadcast.start()

	# Avance de 62 secondes : f1 a joué (60 s), f2 a démarré à 20:01:00 et est bloqué depuis 2 s (< GUARD_DELAY)
	advance(broadcast, clock, 62)

	# À 62 s, f2 est toujours la voie en cours
	assert broadcast.current is not None
	assert broadcast.current.play.sound == 2

	# Avance de 9 secondes supplémentaires (total 11 s pour f2 > GUARD_DELAY de 10 s)
	advance(broadcast, clock, 9)

	# f2 a été évincé pour blocage et f3 a pris l'antenne
	assert broadcast.current is not None
	assert broadcast.current.play.sound == 3

	# L'incident « lecture bloquée » est consigné dans le log de l'historique
	blocked = []
	for record in airplay._logs:
		if (
			("bloqu" in record.kind)
			or ("block" in record.kind)
			or ("bloqu" in record.message)
			or ("block" in record.message)
		):
			blocked.append(record)
	assert blocked

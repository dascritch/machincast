"""Demandes d'interruption avec un moteur simulé (https://github.com/dascritch/machincast/issues/772).

Ce test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle.
Il vérifie que la demande refusée de l'intranet est consignée dans le journal de l'historique, avec son origine et son
compte, via le port des historiques (airplay_port), et que celle de l'interface ne l'est pas.

Le chemin accepté d'une interruption lit encore la base (nom du sonore, événement, feed) : il n'est pas couvert ici.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from machincast.clock import FixedClock
from machincast.player.airplay_repository import InMemoryRepository as InMemoryAirplay
from machincast.player.audio import InMemoryAudioStub
from machincast.player.broadcast import Broadcast
from machincast.player.interruptions import IGNORED
from machincast.player.publisher import InMemoryPublisherStub
from machincast.player.schedule_repository import InMemoryRepository as InMemorySchedule
from machincast.player.sound_repository import InMemoryRepository as InMemorySounds
from machincast.player.state import INTERFACE, INTERRUPT, INTRANET, Request
from machincast.randomness import create_randomness

PARIS = ZoneInfo("Europe/Paris")


def simulated_broadcast() -> tuple[Broadcast, InMemoryAirplay]:
	"""Une diffusion simulée, sans rien à l'antenne : une interruption y est refusée."""
	clock = FixedClock(datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS))
	airplay = InMemoryAirplay()
	broadcast = Broadcast(
		engine=InMemoryAudioStub(clock),
		clock=clock,
		randomness=create_randomness(0),
		schedule_repository=InMemorySchedule(),
		sound_repository=InMemorySounds(),
		airplay_repository=airplay,
		publisher=InMemoryPublisherStub(),
	)
	return broadcast, airplay


def test_demande_refusee_de_l_intranet_est_consignee_avec_son_compte() -> None:
	"""Une interruption refusée, venue de l'intranet, laisse une trace au journal avec son origine et son compte."""
	broadcast, airplay = simulated_broadcast()
	broadcast.interruptions.asked = Request(item="sound", command=INTERRUPT, origin=INTRANET, user="regie")

	accepted = broadcast.interruptions.interrupt("sound")

	assert accepted is False
	assert len(airplay._logs) == 1
	record = airplay._logs[0]
	assert record.kind == IGNORED
	assert record.level == "warning"
	assert record.origin == INTRANET
	assert record.api_user == "regie"


def test_demande_refusee_de_l_interface_n_est_pas_consignee_a_l_historique() -> None:
	"""Une interruption refusée, venue de l'interface, ne va qu'au journal du binaire : pas à l'historique."""
	broadcast, airplay = simulated_broadcast()
	broadcast.interruptions.asked = Request(item="sound", command=INTERRUPT, origin=INTERFACE)

	accepted = broadcast.interruptions.interrupt("sound")

	assert accepted is False
	assert airplay._logs == []

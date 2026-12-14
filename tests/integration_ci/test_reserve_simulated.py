"""La réservation du prochain sonore en simulation (https://github.com/dascritch/machincast/issues/772).

En simulation il n'y a pas de connexion, et le prochain sonore doit tout de même être réservé : c'est ce qu'il faut pour
préparer une diffusion simulée. La garde « if self.connection is None: return » de _reserve l'en empêche. Le test est
marqué xfail, strict : il passera le jour où l'ancien chemin par la connexion sera supprimé, et la marque devra alors
être retirée.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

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


@pytest.mark.xfail(
	strict=True,
	reason="garde « if self.connection is None: return » de _reserve : à retirer avec l'ancien chemin par la connexion",
)
def test_simulation_reserve_le_prochain_sonore() -> None:
	clock = FixedClock(datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS))
	engine = InMemoryAudioStub(clock)
	sounds = InMemorySounds()
	schedule = InMemorySchedule()
	airplay = InMemoryAirplay()
	for identifier in (1, 2):
		path = f"/path/f{identifier}.flac"
		sounds.add_sound(identifier, location=path)
		sounds.set_play_parameters(
			identifier,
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
	schedule.add_event(
		event, items=[Item(id=1, position=1, sound=1, bank=None), Item(id=2, position=2, sound=2, bank=None)]
	)
	broadcast = Broadcast(
		engine=engine,
		clock=clock,
		randomness=create_randomness(0),
		schedule_repository=schedule,
		sound_repository=sounds,
		airplay_repository=airplay,
		publisher=InMemoryPublisherStub(),
	)

	broadcast.start()

	assert broadcast.reserve is not None
	assert broadcast.reserve.choice.sound == 2

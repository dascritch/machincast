"""Le texte public du sonore à l'antenne, lu par les ports, avec un moteur simulé
(https://github.com/dascritch/machincast/issues/848).

Ce test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle. Le texte public va à la page publique, aux streams et
aux envois : il ne montre jamais un titre masqué.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from machincast.clock import FixedClock
from machincast.configuration import Metadata
from machincast.player.audio import InMemoryAudioStub
from machincast.player.broadcast import Broadcast
from machincast.player.broadcast_types import Parameters
from machincast.player.rundown import Item
from machincast.plugins import Live
from machincast.randomness import create_randomness
from machincast.shared.grid import Event, Priority
from machincast.shared.protocol import player_pb2 as contract
from tests.doubles.airplay import InMemoryRepository as InMemoryAirplay
from tests.doubles.publisher import InMemoryPublisherStub
from tests.doubles.schedule import InMemoryRepository as InMemorySchedule
from tests.doubles.sound import InMemoryRepository as InMemorySounds

START = datetime(2026, 10, 14, 20, 0, tzinfo=ZoneInfo("Europe/Paris"))
MUSIC = 1
"""Le fil musical, qui joue les sonores 1 et 2, une minute chacun, avec un crossfade de cinq secondes."""
FADE = timedelta(seconds=5)


class Antenna:
	def __init__(self) -> None:
		self.clock = FixedClock(START)
		self.schedule = InMemorySchedule()
		sounds = InMemorySounds()
		for sound in (1, 2):
			path = f"/path/f{sound}.flac"
			sounds.add_sound(sound, location=path)
			parameters = Parameters(
				duration=timedelta(minutes=1),
				start_crossfade=timedelta(0),
				end_crossfade=FADE,
				location=path,
				artist="Artiste",
				title=f"Titre {sound}",
			)
			sounds.set_play_parameters(sound, parameters, path=path)
			self.mask(sound, hidden=False)
		event = Event(
			id=MUSIC,
			name="Continue",
			priority=Priority.BACKGROUND_PROGRAMMING,
			start=None,
			end=None,
			days=frozenset(),
			modified_at=START,
		)
		self.schedule.add_event(event, items=[Item(1, 1, 1, None), Item(2, 2, 2, None)])
		self.live = Live()
		self.broadcast = Broadcast(
			engine=InMemoryAudioStub(self.clock),
			clock=self.clock,
			randomness=create_randomness(0),
			schedule_repository=self.schedule,
			sound_repository=sounds,
			airplay_repository=InMemoryAirplay(),
			publisher=InMemoryPublisherStub(),
			metadata=Metadata(hide=False, public_text="Radio Thune"),
			live=self.live,
		)
		self.broadcast.start()
		self.broadcast.step()

	def mask(self, sound: int, *, hidden: bool) -> None:
		"""Ce que la fiche du sonore règle : masquer, ou non, son artiste et son titre."""
		self.schedule.set_public_context(MUSIC, None, None, sound, (None, None, None, None, None, None, None, hidden))

	def name(self, sound: int, public_name: str) -> None:
		"""Ce que la fiche de l'événement règle : son nom public."""
		self.schedule.set_public_context(
			MUSIC, None, None, sound, (public_name, None, None, None, None, None, None, None)
		)

	def advance(self, seconds: int) -> None:
		for _second in range(seconds):
			self.clock.advance(timedelta(seconds=1))
			self.broadcast.step()

	def state(self) -> contract.State:
		state = self.live.get()
		assert state is not None
		return state


@pytest.fixture
def antenna() -> Antenna:
	return Antenna()


def test_un_sonore_masqué_entre_deux_passages_nest_plus_nommé(antenna: Antenna) -> None:
	"""Le masquage se lit à chaque début : la demande de relire la grille a pu ne jamais arriver à Machin player."""
	assert antenna.state().current.sound.public_text == "Artiste – Titre 1"
	antenna.mask(1, hidden=True)
	antenna.advance(60)
	assert antenna.state().current.sound.public_text == "Artiste – Titre 2"
	antenna.advance(60)
	assert antenna.state().current.sound.public_text == "Radio Thune"


def test_un_format_met_en_forme_le_sonore_a_lantenne(antenna: Antenna) -> None:
	"""https://github.com/dascritch/machincast/issues/170 : sur la socket d'état, que lisent l'interface et les streams."""
	antenna.name(2, "♪ {artiste} - {titre} - Ma Radio")
	antenna.advance(60)
	assert antenna.state().current.sound.public_text == "♪ Artiste - Titre 2 - Ma Radio"

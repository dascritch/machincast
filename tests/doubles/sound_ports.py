"""Les ports du son en mémoire, pour ouvrir un écran sans GStreamer (https://github.com/dascritch/machincast/issues/1015)."""

from machincast.interface.sound_ports import SoundPorts
from tests.doubles.excerpts import InMemoryExcerpts
from tests.doubles.levels import InMemoryLevels
from tests.doubles.playback import InMemoryPlaybacks
from tests.doubles.sound_cards import InMemorySoundCards
from tests.doubles.streams import InMemoryStreams
from tests.doubles.waves import InMemoryWaves


def in_memory_sound_ports() -> SoundPorts:
	return SoundPorts(
		excerpts=InMemoryExcerpts(),
		levels=InMemoryLevels(),
		playback=InMemoryPlaybacks(),
		sound_cards=InMemorySoundCards(),
		streams=InMemoryStreams(),
		waves=InMemoryWaves(),
	)


def cards_of(ports: SoundPorts) -> InMemorySoundCards:
	"""Les cartes son d'un scénario, qu'il règle et qu'il relit."""
	assert isinstance(ports.sound_cards, InMemorySoundCards)
	return ports.sound_cards

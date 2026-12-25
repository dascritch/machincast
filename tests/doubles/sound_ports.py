"""Les ports du son en mémoire, pour ouvrir un écran sans GStreamer (https://github.com/dascritch/machincast/issues/1015)."""

from machincast.interface.sound_ports import SoundPorts
from tests.doubles.levels import InMemoryLevels
from tests.doubles.streams import InMemoryStreams
from tests.doubles.waves import InMemoryWaves


def in_memory_sound_ports() -> SoundPorts:
	return SoundPorts(levels=InMemoryLevels(), streams=InMemoryStreams(), waves=InMemoryWaves())

"""Les ports du son de l'interface, tenus par GStreamer (https://github.com/dascritch/machincast/issues/1015)."""

from machincast.interface.level_gstreamer import GStreamerLevels
from machincast.interface.playback_gstreamer import GStreamerPlaybacks
from machincast.interface.sound_cards_gstreamer import GStreamerSoundCards
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.stream_gstreamer import GStreamerStreams
from machincast.interface.wave_gstreamer import GStreamerWaves


def gstreamer_sound_ports() -> SoundPorts:
	return SoundPorts(
		levels=GStreamerLevels(),
		playback=GStreamerPlaybacks(),
		sound_cards=GStreamerSoundCards(),
		streams=GStreamerStreams(),
		waves=GStreamerWaves(),
	)

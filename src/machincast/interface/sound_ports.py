"""Les ports du son que l'interface reçoit de son point d'entrée (https://github.com/dascritch/machincast/issues/1015).

Un composant ne reçoit que celui dont il se sert ; un écran qui en a plusieurs les reçoit ensemble. Les autres suivront, un par un : cartes son, pré-écoute.
"""

from dataclasses import dataclass

from machincast.interface.level_port import LevelPort
from machincast.interface.stream_port import StreamPort
from machincast.interface.wave_port import WavePort


@dataclass(frozen=True)
class SoundPorts:
	levels: LevelPort
	streams: StreamPort
	waves: WavePort

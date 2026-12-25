"""Les ports du son que l'interface reçoit de son point d'entrée (https://github.com/dascritch/machincast/issues/1015).

Un écran ne reçoit que celui dont il se sert. Les autres suivront, un par un : test d'un stream, forme d'onde, cartes
son, pré-écoute.
"""

from dataclasses import dataclass

from machincast.interface.level_port import LevelPort


@dataclass(frozen=True)
class SoundPorts:
	levels: LevelPort

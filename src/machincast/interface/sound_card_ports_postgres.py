"""Les ports de la fiche d'un sonore, sur la connexion de l'interface
(https://github.com/dascritch/machincast/issues/1159). À part de machincast.interface.sounds_postgres : ceux de toute fiche
importent Qt."""

from machincast.interface.card_ports_postgres import Connection, card_ports
from machincast.interface.sound_card_ports import SoundCardPorts
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.sound_states_postgres import PostgresSoundStates
from machincast.interface.sound_uses_postgres import PostgresSoundUses
from machincast.interface.sounds_postgres import PostgresSounds


def sound_card_ports(connection: Connection, audio: SoundPorts) -> SoundCardPorts:
	return SoundCardPorts(
		card_ports(connection, "sound"),
		PostgresSounds(connection),
		PostgresSoundUses(connection),
		PostgresSoundStates(connection),
		audio,
	)

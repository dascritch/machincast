"""Ce que reçoit la fiche d'un sonore (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.sound_card)."""

from dataclasses import dataclass

from machincast.interface.card_ports import CardPorts
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.sound_states_repository import SoundStatesRepository
from machincast.interface.sound_uses_repository import SoundUsesRepository
from machincast.interface.sounds_repository import SoundsRepository


@dataclass(frozen=True)
class SoundCardPorts:
	card: CardPorts
	sounds: SoundsRepository
	uses: SoundUsesRepository
	states: SoundStatesRepository
	audio: SoundPorts
	"""Pour essayer un stream, et lire la forme d'onde d'un fichier."""

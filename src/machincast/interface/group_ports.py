"""Ce que reçoivent les actions sur une sélection (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.groups)."""

from dataclasses import dataclass

from machincast.interface.card_repository import CardRepository
from machincast.interface.enablings_repository import EnablingsRepository
from machincast.interface.groups_repository import GroupsRepository
from machincast.interface.sound_states_repository import SoundStatesRepository


@dataclass(frozen=True)
class GroupPorts:
	groups: GroupsRepository
	states: SoundStatesRepository
	enablings: EnablingsRepository
	sounds: CardRepository
	"""Celui du genre « sound » : il retrouve et crée les sonores de fichiers, et écrit d'un bloc avec les autres."""

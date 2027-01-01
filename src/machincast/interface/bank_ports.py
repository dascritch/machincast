"""Ce que reçoit la fiche d'une banque (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.bank_card)."""

from dataclasses import dataclass

from machincast.interface.bank_sounds_repository import BankSoundsRepository
from machincast.interface.banks_repository import BanksRepository
from machincast.interface.card_ports import CardPorts
from machincast.interface.public_format_repository import PublicFormatRepository
from machincast.interface.sound_states_repository import SoundStatesRepository


@dataclass(frozen=True)
class BankPorts:
	card: CardPorts
	banks: BanksRepository
	sounds: BankSoundsRepository
	states: SoundStatesRepository
	public_format: PublicFormatRepository

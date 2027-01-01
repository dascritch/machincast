"""Ce que reçoit la fiche d'une séquence (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.sequence_card)."""

from dataclasses import dataclass

from machincast.interface.card_ports import CardPorts
from machincast.interface.list_ports import ListPorts
from machincast.interface.public_format_repository import PublicFormatRepository
from machincast.interface.sequences_repository import SequencesRepository


@dataclass(frozen=True)
class SequencePorts:
	card: CardPorts
	sequences: SequencesRepository
	list_: ListPorts
	public_format: PublicFormatRepository

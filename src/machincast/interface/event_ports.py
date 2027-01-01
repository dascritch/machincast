"""Ce que reçoit la fiche d'un événement (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.event_card)."""

from dataclasses import dataclass

from machincast.interface.card_ports import CardPorts
from machincast.interface.event_sessions_repository import EventSessionsRepository
from machincast.interface.events_repository import EventsRepository
from machincast.interface.list_ports import ListPorts
from machincast.interface.public_format_repository import PublicFormatRepository
from machincast.shared.grid_repository import GridRepository


@dataclass(frozen=True)
class EventPorts:
	card: CardPorts
	events: EventsRepository
	list_: ListPorts
	sessions: EventSessionsRepository
	grid: GridRepository
	"""Sur la même connexion que les autres : elle se relit dans la transaction de l'enregistrement."""
	public_format: PublicFormatRepository

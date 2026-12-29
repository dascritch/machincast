"""Ce que reçoit la fiche d'un feed (https://github.com/dascritch/machincast/issues/1159,
machincast.interface.feed_card)."""

from dataclasses import dataclass

from machincast.interface.card_ports import CardPorts
from machincast.interface.feeds_repository import FeedsRepository


@dataclass(frozen=True)
class FeedPorts:
	card: CardPorts
	feeds: FeedsRepository

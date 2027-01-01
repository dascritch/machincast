"""Ce que reçoit la fenêtre principale pour lire et écrire la base et interroger les plugins
(https://github.com/dascritch/machincast/issues/1159, machincast.interface.window), en quatre groupes. Les adaptateurs se
construisent dans machincast.interface.main_ports_postgres."""

from collections.abc import Callable
from dataclasses import dataclass

from machincast.configuration import Metadata
from machincast.interface.account_sessions_repository import AccountSessionsRepository
from machincast.interface.accounts_repository import AccountsRepository
from machincast.interface.authenticators_repository import AuthenticatorsRepository
from machincast.interface.background_repository import BackgroundRepository
from machincast.interface.bank_ports import BankPorts
from machincast.interface.calendar_ports import CalendarPorts
from machincast.interface.card_ports import CardPorts, ChooseElements
from machincast.interface.cuts_repository import CutsRepository
from machincast.interface.database_link_repository import DatabaseLink
from machincast.interface.event_ports import EventPorts
from machincast.interface.feed_ports import FeedPorts
from machincast.interface.fine_settings_repository import FineSettingsRepository
from machincast.interface.grid_check_repository import GridCheckRepository
from machincast.interface.group_ports import GroupPorts
from machincast.interface.incidents_repository import IncidentsRepository
from machincast.interface.input_feeds_repository import InputFeedsRepository
from machincast.interface.insertions_repository import InsertionsRepository
from machincast.interface.kinds_repository import KindsRepository
from machincast.interface.lists import List, Source
from machincast.interface.maintenance_repository import (
	DeletedElementsRepository,
	DirectoriesRepository,
	ExternalBackupRepository,
	IndexingStatusRepository,
)
from machincast.interface.on_air_ports import OnAirPorts
from machincast.interface.plays_repository import PlaysRepository
from machincast.interface.plugin_questions import AskPlugins
from machincast.interface.presence_repository import PresenceRepository
from machincast.interface.preview_repository import PreviewRepository
from machincast.interface.public_format_repository import PublicFormatRepository
from machincast.interface.remote_connections_repository import RemoteConnectionsRepository
from machincast.interface.saved_views_repository import SavedViewsRepository
from machincast.interface.search_repository import SearchRepository
from machincast.interface.sequence_ports import SequencePorts
from machincast.interface.simulated_events_repository import SimulatedEventsRepository
from machincast.interface.sound_card_ports import SoundCardPorts
from machincast.interface.sound_checks_repository import SoundChecks


@dataclass(frozen=True)
class CardsPorts:
	"""Ceux des fiches."""

	event: EventPorts
	sequence: SequencePorts
	bank: BankPorts
	sound: SoundCardPorts
	feed: FeedPorts

	@property
	def common(self) -> dict[str, CardPorts]:
		"""Ceux que toute fiche reçoit, par genre."""
		return {
			"event": self.event.card,
			"sequence": self.sequence.card,
			"bank": self.bank.card,
			"sound": self.sound.card,
			"feed": self.feed.card,
		}


@dataclass(frozen=True)
class TabsPorts:
	"""Ceux des onglets, et de ce qui décide de les montrer."""

	create_list: Callable[[Source], List]
	"""La liste des éléments de ce genre, qui se lit hors du fil de l'interface."""
	searches: SearchRepository
	"""La recherche des onglets Recherche, hors du fil de l'interface
	(https://github.com/dascritch/machincast/issues/1005) ; chaque liste a la sienne."""
	calendar: CalendarPorts
	on_air: Callable[[Metadata], OnAirPorts]
	"""Selon le masquage et le texte public de la configuration, relus à l'ouverture de l'onglet ; plays aussi."""
	plays: Callable[[Metadata], PlaysRepository]
	incidents: IncidentsRepository
	simulated_events: SimulatedEventsRepository
	saved_views: SavedViewsRepository
	accounts: AccountsRepository
	account_sessions: AccountSessionsRepository
	authenticators: AuthenticatorsRepository
	kinds: KindsRepository
	presence: PresenceRepository


@dataclass(frozen=True)
class WindowsPorts:
	"""Ceux des fenêtres secondaires."""

	preview: PreviewRepository
	fine_settings: FineSettingsRepository
	directories: DirectoriesRepository
	external_backup: ExternalBackupRepository
	deleted: DeletedElementsRepository
	indexing_status: IndexingStatusRepository
	grid_check: GridCheckRepository
	public_format: PublicFormatRepository


@dataclass(frozen=True)
class ActionsPorts:
	"""Ceux des menus, et de ce que la fenêtre fait d'elle-même."""

	groups: GroupPorts
	"""Les actions sur une sélection, et l'ajout de fichiers."""
	choose: ChooseElements
	cuts: CutsRepository
	insertions: InsertionsRepository
	remote_connections: RemoteConnectionsRepository
	background: BackgroundRepository
	input_feeds: InputFeedsRepository
	sound_checks: SoundChecks
	ask_plugins: AskPlugins
	link: DatabaseLink
	"""La connexion que tous les autres partagent, à remplacer quand elle est perdue
	(https://github.com/dascritch/machincast/issues/1229)."""


@dataclass(frozen=True)
class MainPorts:
	cards: CardsPorts
	tabs: TabsPorts
	windows: WindowsPorts
	actions: ActionsPorts

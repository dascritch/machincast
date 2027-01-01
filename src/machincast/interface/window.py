"""Fenêtre de Machin_interface (https://github.com/dascritch/machincast/issues/26).

Un onglet par écran : l'onglet Antenne (écran par défaut, ouvert au lancement), le calendrier de la grille, onglet fixe
(https://github.com/dascritch/machincast/issues/307), puis une liste par type d'élément, dans
l'ordre de la recherche (spec § 8.2) : événements, séquences, banques, sonores, feeds. Les listes des sonores
et des feeds ne s'ouvrent qu'à la demande, par le menu « Affichage », à leur place parmi les autres, et se
ferment (https://github.com/dascritch/machincast/issues/180) ; les autres onglets fixes ne se ferment pas. Une liste
fermée est gardée : rouverte, elle retrouve son filtre et son tri. Une liste se relit chaque fois que son onglet
s'ouvre. Ouvrir une ligne demande l'écran de détail de l'élément (requested_detail).

L'écran de détail d'un élément est sa fiche, dans un onglet qui se ferme : événement
(machincast.interface.event_card, https://github.com/dascritch/machincast/issues/32), séquence
(machincast.interface.sequence_card, https://github.com/dascritch/machincast/issues/112), banque
(machincast.interface.bank_card, https://github.com/dascritch/machincast/issues/31) ou sonore
(machincast.interface.sound_card, https://github.com/dascritch/machincast/issues/28). Une fiche déjà ouverte
revient au premier plan. Un élément cité par une fiche s'ouvre comme une ligne de liste. Une fiche modifiée demande
quoi faire de ses modifications avant de se fermer, avec son onglet ou avec la fenêtre.

Le dernier onglet fixe est l'écran des incidents du log (machincast.interface.incidents,
https://github.com/dascritch/machincast/issues/35), qui se relit aussi à l'ouverture de son onglet.

Les onglets ouverts sont retenus d'un lancement à l'autre (https://github.com/dascritch/machincast/issues/321) : à la
fermeture, les réglages des vues du compte (machincast.interface.columns) gardent les onglets ouverts dans leur ordre,
fiches comprises, et l'onglet actif, chacun par sa clé (tab_key) ; au lancement, la fenêtre les rouvre
(reopen_tabs). Une fiche dont l'élément n'est plus en base, ou est supprimé, est oubliée, sans question ; une
fiche pas encore enregistrée, ou celle d'un élément supprimé, n'est pas retenue.

La barre de menus a cinq menus (https://github.com/dascritch/machincast/issues/117) : « Fichier », pour quitter (Ctrl+Q,
comme la fermeture de la fenêtre) ; « Affichage », pour ouvrir les listes des sonores et des feeds, dans des onglets
qui se ferment, ramener au premier plan le calendrier de la grille, « Grille horaire » (machincast.interface.calendar,
https://github.com/dascritch/machincast/issues/36), et pour rafraîchir les onglets (F5,
https://github.com/dascritch/machincast/issues/148) ; « Diffusion », qui lance ou arrête l'écoute de l'antenne (Alt+P,
https://github.com/dascritch/machincast/issues/256), et démarre, arrête ou redémarre le service de
diffusion (machincast.interface.control, https://github.com/dascritch/machincast/issues/25) selon son état, relu à
l'ouverture du menu ; sans le service, la barre d'état dit que l'installation n'est pas définitive, et le menu pilote
une diffusion d'essai ; « Maintenance », qui lance l'indexation rapide ou l'audit complet
(https://github.com/dascritch/machincast/issues/38) dans un processus à part, avec la fenêtre de son journal
(machincast.interface.indexer, https://github.com/dascritch/machincast/issues/120) : fermer l'interface ne l'arrête
pas ; « Aide », pour lire la documentation, signaler un problème et connaître la version (machincast.interface.version).
Une fonction pas encore écrite a son entrée, inactive, dont l'infobulle donne le ticket.

Les fichiers ajoutés depuis la liste des sonores entrent en base (machincast.interface.adding), puis l'indexeur les
vérifie en tâche de fond (machincast.interface.check, https://github.com/dascritch/machincast/issues/30) ; la
barre d'état annonce l'un et l'autre.
"""

import contextlib
import dataclasses
import logging
from collections import defaultdict
from collections.abc import Callable, Sequence
from datetime import datetime, time
from functools import partial
from pathlib import Path

from PySide6.QtCore import QEvent, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QCloseEvent, QKeySequence, QShortcut
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMenu, QWidget

from machincast import access, autostart, crash, plugins, shortcut
from machincast.blank_cards import BlankCards
from machincast.clock import Clock
from machincast.configuration import (
	DAILY,
	RETENTION,
	SESSION,
	Audio,
	AudioInput,
	Configuration,
	Crossfades,
	DeadAirSettings,
	Interface,
	InvalidConfiguration,
	Metadata,
	Silences,
	load,
)
from machincast.i18n import _, counted
from machincast.installation import hidden_nodes
from machincast.interface import (
	broadcast_status,
	columns,
	control,
	deleted_elements,
	dialogs,
	disk_space,
	display,
	external_backup,
	grid_check,
	groups,
	icons,
	indexer,
	indexing_status,
	input_feeds,
	installation_notes,
	interruption,
	key_hints,
	kinds,
	lost,
	parameters_export,
	plugins_page,
	preferences,
	public_title,
	secondary_windows,
	service_access,
	tab_help,
	table_menu,
	version,
	waveform_cache,
)
from machincast.interface.adding import add_files
from machincast.interface.administrator import Administrator
from machincast.interface.airplay import WITHOUT_METADATA
from machincast.interface.airplay_tab import AirplayScreen
from machincast.interface.api_tab import ISSUER, ApiScreen
from machincast.interface.application import identify
from machincast.interface.audio_inputs import InputReservation
from machincast.interface.background_programming import guarantee
from machincast.interface.bank_card import BankCard
from machincast.interface.broadcast_control import (
	INCOMPLETE_SERVICE,
	INSTALLED_SERVICE,
	BroadcastControl,
)
from machincast.interface.calendar import ONE_HOUR, Calendar, long_date, move_session
from machincast.interface.card import Card, Refreshed
from machincast.interface.check import Checker, FullCheck
from machincast.interface.default_screen import DefaultScreen
from machincast.interface.enablings_repository import Enabling
from machincast.interface.event_card import EventCard
from machincast.interface.feed_card import FeedCard
from machincast.interface.incidents import IncidentScreen
from machincast.interface.indexer import FINISHED, LAUNCHED, TITLES
from machincast.interface.intranet_switch import IntranetSwitch, reachable_at
from machincast.interface.lists import BANKS, CONTEXT_MENU_POINT, EVENTS, FEEDS, SEQUENCES, SOUNDS, List, Source
from machincast.interface.lost_database import LostDatabase
from machincast.interface.main_ports import MainPorts
from machincast.interface.next_broadcast import Broadcast, next_broadcasts, refusal
from machincast.interface.plugin_banners import PluginBanners
from machincast.interface.presence_repository import EventPresence
from machincast.interface.preview import PreviewWindow
from machincast.interface.preview_player import Source as PreviewSource
from machincast.interface.reading import read_or
from machincast.interface.remote_connections import RemoteConnections
from machincast.interface.screen_saver import ScreenSaver
from machincast.interface.search import SEARCH_FIELDS_POINT, SearchField, SearchScreen
from machincast.interface.search import TITLE as EMPTY_SEARCH
from machincast.interface.search_repository import Column
from machincast.interface.sequence_card import SequenceCard
from machincast.interface.simulation import SimulationScreen
from machincast.interface.sound_card import SoundCard
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.state import STOP, PlaybackState
from machincast.interface.tab_manager import ON_AIR, ON_DEMAND, TabManager
from machincast.interface.table_formats import TableFormats
from machincast.interface.transition_cues import Cue
from machincast.interface.transition_fields import SavingPorts
from machincast.interface.transition_pieces import TransitionPorts
from machincast.interface.transitions import TransitionScreen
from machincast.interface.ui.main_window import Ui_MainWindow
from machincast.plugins.repository import Unreachable
from machincast.shared import week

log = logging.getLogger(__name__)

MENU_POINT = "interface.menu"
"""Le point des menus des plugins (machincast.plugins.points.CORE)."""

TABS = (
	(_("Events"), EVENTS),
	(_("Sequences"), SEQUENCES),
	(_("Banks"), BANKS),
	(_("Sounds"), SOUNDS),
	(_("Feeds"), FEEDS),
)

INDEXING_TRACKING = 1000
"""Millisecondes entre deux regards sur le processus de l'indexation lancée depuis le menu."""
TICKETS = "https://github.com/dascritch/machincast/issues"
"""Les tickets de MachinCast, qu'ouvre « Signaler un problème… » ; comme dans pyproject.toml."""
"""L'onglet de l'écran par défaut, l'onglet Antenne, qui suit l'antenne (https://github.com/dascritch/machincast/issues/322)."""
STOPPED_BROADCAST = _("🔇 Broadcast stopped")
RESCHEDULE = _("Reschedule the next broadcast…")
REDUCED_CALENDAR = QSize(720, 360)
"""La taille, au moins, du calendrier réduit de la reprogrammation (https://github.com/dascritch/machincast/issues/670)."""
WITHOUT_SERVICE = _("Non-final installation: broadcast without a service")
"""Ce que montre la barre d'état tant que le service n'est pas installé (https://github.com/dascritch/machincast/issues/25)."""
INSTALL_SERVICE = _(
	"The broadcast does not start with the computer, and does not restart by itself after a "
	"crash. On a computer dedicated to the on-air output, install the service: ./install.sh "
	"--service (INSTALL.md, Broadcast service)."
)
TO_FILL_IN_ON_AIR = _("On-air device to fill in")
SET_ON_AIR = _(
	"Machin player refuses to broadcast without it: choose it in File → Broadcast service settings…, Audio "
	"page, or give it in audio.device of the configuration file."
)
SETTINGS_SAVED = _("Settings saved in {configuration}.{icon}")
SETTINGS_SAVED_FOR_PLAYER = _(
	"Settings saved in {configuration}; Machin player will take them at its next start.{icon}"
)
RESTARTING_FOR_SETTINGS = _("Broadcast service settings saved: restarting the broadcast, which takes them…")
LISTENING = {
	False: (_("On-air monitor"), _("Listen to the on-air output on the pre-listen output, at once")),
	True: (_("Stop the on-air monitor"), _("Stop listening to the on-air output on the pre-listen output")),
}
"""L'entrée d'écoute de l'antenne du menu « Diffusion », et son infobulle, selon que l'antenne s'écoute
(https://github.com/dascritch/machincast/issues/256). « Moniteur de l'antenne » depuis
https://github.com/dascritch/machincast/issues/531, aussi le bouton sous le voyant de l'onglet Antenne."""

SOUND_CARDS = _("Sound cards")
WPCTL_STATUS = "wpctl status"
PRELISTENED = _("Pre-listened sound")
SHOWN_TAB = _("Tab shown")
"""Les rubriques des rapports de crash de Machin interface (https://github.com/dascritch/machincast/issues/342)."""
ADDITION_TO_BANKS = _("The chosen sounds are added at the end of each bank.")
"""Remarque du choix des banques où ajouter des sonores (https://github.com/dascritch/machincast/issues/114)."""
BANK_REMOVAL = _("Only the banks containing one of the chosen sounds are offered.")
"""Remarque du choix des banques d'où retirer des sonores."""


class MainWindow(QMainWindow):
	requested_detail = Signal(str, int)
	preview_shown = Signal()
	"""La fenêtre de pré-écoute vient au premier plan : l'onglet Enchaînements arrête son écoute."""
	transition_heard = Signal()
	"""L'onglet Enchaînements commence une écoute : la fenêtre de pré-écoute arrête la sienne."""
	audio_changed = Signal(object)
	"""D'autres réglages du son (configuration.Audio)."""
	"""Écran de détail demandé : genre et identifiant de l'élément."""

	def __init__(
		self,
		ports: MainPorts,
		state_socket: Path,
		clock: Clock,
		parent: QWidget | None = None,
		indexing_command: list[str] | None = None,
		configuration: Path | None = None,
		crossfades: Crossfades | None = None,
		*,
		audio: Audio,
		silences: Silences | None = None,
		interface: Interface | None = None,
		retention: int = RETENTION,
		dead_air: DeadAirSettings | None = None,
		daily: time = DAILY,
		station: str = "",
		blank_cards: BlankCards | None = None,
		sound_ports: SoundPorts,
		offered: frozenset[str],
		demo: int = 0,
	) -> None:
		"""ports : de quoi lire et écrire la base (https://github.com/dascritch/machincast/issues/1159).
		indexing_command : Machin indexer, avec la configuration de l'interface
		(indexer.indexing_command). configuration : le fichier où « Préférences… » enregistre les réglages,
		crossfades ceux qu'il donne (https://github.com/dascritch/machincast/issues/145) ; sans fichier, les
		préférences ne s'enregistrent pas. silences : la détection de silence qu'il donne
		(https://github.com/dascritch/machincast/issues/146). interface : ses réglages de l'interface, le voyant
		« Saturation » de l'onglet Antenne (https://github.com/dascritch/machincast/issues/191). dead_air : le
		blanc dans un sonore qu'il donne, pour Machin player (https://github.com/dascritch/machincast/issues/122).
		blank_cards : les valeurs d'une nouvelle fiche (https://github.com/dascritch/machincast/issues/667).
		sound_ports : le son, pour les écrans qui l'écoutent (https://github.com/dascritch/machincast/issues/1015).
		demo : le processus de Machin demo, s'il a lancé l'interface (https://github.com/dascritch/machincast/issues/1171).
		offered : les fonctions du cœur que les plugins activent (https://github.com/dascritch/machincast/issues/1169)."""
		super().__init__(parent)
		self.configuration = configuration
		self.ports = ports
		self.sound_ports = sound_ports
		self.offered = offered
		# Tout tableau exporté le trouve en remontant ses parents (https://github.com/dascritch/machincast/issues/391).
		TableFormats(ports.actions.ask_plugins, self)
		self._cards: dict[str, Callable[[int | None], Card]] = {
			"event": partial(EventCard, ports.cards.event, clock=clock, offered=offered),
			"sequence": partial(SequenceCard, ports.cards.sequence, clock=clock, offered=offered),
			"bank": partial(BankCard, ports.cards.bank, clock=clock, offered=offered),
			"sound": partial(SoundCard, ports.cards.sound, clock=clock, offered=offered),
			"feed": partial(FeedCard, ports.cards.feed, clock=clock),
		}
		"""Écrans de détail : les fiches, par genre, d'un élément ou d'un nouveau."""
		self.station = station
		"""Le nom de la radio, metadata.public_text, dans le titre de la fenêtre
		(https://github.com/dascritch/machincast/issues/495)."""
		self.audio = audio
		"""Sortie de l'antenne et périphérique de pré-écoute (https://github.com/dascritch/machincast/issues/116)."""
		self.preview: PreviewWindow | None = None
		self._stale_cards: set[int] = set()
		self.disk_space: disk_space.DiskSpaceWindow | None = None
		self.external_backup: external_backup.ExternalBackupWindow | None = None
		"""La fenêtre de pré-écoute, une seule pour toute l'interface, créée à sa première demande."""
		# Pour un rapport de crash (https://github.com/dascritch/machincast/issues/342).
		crash.provide(SOUND_CARDS, self._sound_cards)
		crash.provide(WPCTL_STATUS, crash.wpctl_status)
		crash.provide(PRELISTENED, self._prelistened)
		crash.provide(SHOWN_TAB, self._shown_tab)
		preferences.define((crossfades) or (Crossfades()))
		preferences.define_retention(retention)
		preferences.define_blank_cards((blank_cards) or (BlankCards()))
		self.daily = daily
		"""L'heure de la tâche quotidienne, que règlent les paramètres du service
		(https://github.com/dascritch/machincast/issues/455)."""
		interface = (interface) or (Interface())
		preferences.define_table_rows(interface.table_rows)
		preferences.define_waveform_cache(interface.waveform_cache)
		waveform_cache.trim_later(preferences.waveform_cache())
		self.silence_threshold = ((silences) or (Silences())).threshold
		"""Seuil de silence du fichier de configuration, que montrent les préférences."""
		self.dead_air = (dead_air) or (DeadAirSettings())
		"""Blanc dans un sonore, que montrent les préférences (https://github.com/dascritch/machincast/issues/122)."""
		self.clipping = interface.clipping
		"""Le voyant « Saturation » de l'onglet Antenne est affiché (https://github.com/dascritch/machincast/issues/191)."""
		self.icon = interface.icon
		"""L'icône choisie pour l'application ; None : celle de MachinCast
		(https://github.com/dascritch/machincast/issues/111)."""
		self.searches = ports.tabs.searches
		self.feeds_offered = self._feeds_offered()
		"""L'onglet Feeds est offert : un plugin l'active, ou un feed existe déjà
		(https://github.com/dascritch/machincast/issues/374)."""
		self.api_offered = self._api_offered()
		"""L'API est offerte : un plugin l'active, un compte existe ou l'intranet est déjà allumé
		(https://github.com/dascritch/machincast/issues/374)."""
		self.clock = clock
		self.ui = Ui_MainWindow()
		self.ui.setupUi(self)
		self.ui.tabs.setTabsClosable(True)
		# Déplaçables, l'onglet Antenne toujours le premier (https://github.com/dascritch/machincast/issues/405).
		self.ui.tabs.setMovable(True)
		self.broadcast = BroadcastControl(self, ports.actions.cuts, demo)
		self.tab_manager = TabManager(self, self.ui.tabs, self._reopen, self._close, self._remove)
		# Ctrl ou Alt tenue une seconde : les raccourcis en surimpression (https://github.com/dascritch/machincast/issues/529).
		self.key_hints = key_hints.KeyHints(self)
		self.intranet_switch = IntranetSwitch(self, configuration=self.configuration)
		# Les paramètres du service, sous le mot de passe d'un administrateur
		# (https://github.com/dascritch/machincast/issues/603).
		self.administrator = Administrator(self)
		self.administrator.decided.connect(
			lambda allowed: self._preferences(preferences.SERVICE, read_only=not allowed)
		)
		self.intranet_switch.announced.connect(self.ui.state_bar.showMessage)
		# Les entrées audio réservées au service (https://github.com/dascritch/machincast/issues/622).
		self.input_reservation = InputReservation(self.configuration, self)
		self.input_reservation.announced.connect(self.ui.state_bar.showMessage)
		self.intranet_switch.alerted.connect(lambda text: dialogs.warn_intranet(self, text))
		# Les connexions à distance à valider au pupitre (https://github.com/dascritch/machincast/issues/539).
		self.remote_connections = RemoteConnections(ports.actions.remote_connections, self)
		self.remote_connections.refused.connect(self.ui.state_bar.showMessage)
		self.ui.arrangement.insertWidget(0, self.remote_connections)
		# Les messages des plugins (https://github.com/dascritch/machincast/issues/822).
		self.plugin_banners = PluginBanners(self)
		self.ui.arrangement.insertWidget(1, self.plugin_banners)
		self.lost_database = LostDatabase(ports.actions.link, self._needing_database, self)
		self.lost_database.found.connect(self._found_database)
		self.ui.arrangement.insertWidget(0, self.lost_database.frame)
		self.home = DefaultScreen(
			ports.tabs.on_air(self._metadata()), state_socket, clock, audio=audio, sound_ports=sound_ports
		)
		self.home.show_clipping(poster=self.clipping)
		self.home.offer_transitions(offered="crossfades" in self.offered)
		self.home.requested_transition.connect(self._try_transition)
		self.home.next_countdown = interface.next_countdown
		# Le moniteur de l'antenne n'a ni lecture ni pause : il écoute aussitôt (https://github.com/dascritch/machincast/issues/531).
		self.home.requested_listening.connect(lambda: self._listen_on_air(launch=True))
		self.tab_manager.add_fixed(self.home, ON_AIR, "on_air")
		# La grille d'antenne, onglet fixe juste après l'onglet Antenne (https://github.com/dascritch/machincast/issues/307).
		self.calendar = Calendar(ports.tabs.calendar, clock)
		self.calendar.opened.connect(self._open)
		self.calendar.requested_creation.connect(self._create_event)
		self.calendar.announces.connect(self.ui.state_bar.showMessage)
		self.calendar.modified_grid.connect(self.broadcast.modified_grid)
		self.tab_manager.add_fixed(self.calendar, _("Calendar"), "calendar")
		self.home.opened.connect(self._open)
		self.home.requested_first.connect(self._create_first)
		# Le VU-mètre en pause pendant la veille de la session (https://github.com/dascritch/machincast/issues/346).
		self.screen_saver = ScreenSaver(self)
		self.screen_saver.changed.connect(self._screen_saver_changed)
		self.home.requested_preview.connect(self._preview)
		# Le clic droit sur le prochain sonore (https://github.com/dascritch/machincast/issues/257).
		self.home.requested_skip.connect(lambda: self.broadcast.interrupt("sound"))
		self.home.requested_advance.connect(self.broadcast.advance)
		# Les coupures, depuis le prochain sonore (https://github.com/dascritch/machincast/issues/323).
		self.home.requested_interruption.connect(self.broadcast.interrupt)
		self.home.requested_fallback.connect(self.broadcast.cut_by_fallback)
		self.home.requested_insertion.connect(self.broadcast.insert)
		# Les entrées des plugins du sous-menu « Couper » (https://github.com/dascritch/machincast/issues/473).
		self.home.modified_grid.connect(self.broadcast.modified_grid)
		self.home.announced.connect(self.ui.state_bar.showMessage)
		# Le bouton « Moniteur de l'antenne », sous le voyant, comme l'entrée du menu « Diffusion »
		# (https://github.com/dascritch/machincast/issues/531).
		self.home.ui.monitor.setIcon(icons.icon("preview"))
		self.home.ui.monitor.clicked.connect(self._switch_listening)
		self.checker = Checker(ports.actions.sound_checks, self)
		self.checker.finished.connect(self._finished_check)
		self.full_check = FullCheck(ports.actions.sound_checks, self)
		"""L'audit complet d'un sonore, demandé depuis sa fiche (https://github.com/dascritch/machincast/issues/190)."""
		self.full_check.finished.connect(self._full_finished_check)
		if indexing_command is None:
			indexing_command = indexer.indexing_command(None)
		self.indexing_command = indexing_command
		self.launched_indexings: dict[bool, int] = {}
		"""Numéro du processus de chaque indexation lancée depuis le menu, selon full_audit, tant qu'il tourne : une
		indexation rapide et un audit complet peuvent tourner ensemble
		(https://github.com/dascritch/machincast/issues/401)."""
		self._indexing_tracking = QTimer(self)
		self._indexing_tracking.setInterval(INDEXING_TRACKING)
		self._indexing_tracking.timeout.connect(self._follow_indexing)
		"""Audit complet ou indexation rapide, pour l'indexation lancée."""
		self.without_service = QLabel(WITHOUT_SERVICE)
		self.without_service.setToolTip(INSTALL_SERVICE)
		self.ui.state_bar.addPermanentWidget(self.without_service)
		self.to_fill_in_on_air = QLabel(TO_FILL_IN_ON_AIR)
		self.to_fill_in_on_air.setToolTip(SET_ON_AIR)
		self.ui.state_bar.addPermanentWidget(self.to_fill_in_on_air)
		self.stopped_broadcast = QLabel(STOPPED_BROADCAST)
		"""Tant que la diffusion ne tourne pas, la dernière ligne de la fenêtre le dit
		(https://github.com/dascritch/machincast/issues/322)."""
		self.ui.state_bar.addPermanentWidget(self.stopped_broadcast)
		self._flag_on_air()
		self._fill_menus()
		self._follow_preview()
		self.home.client.received_state.connect(self.broadcast.playback_state)
		self.home.client.received_state.connect(
			lambda state: self.stopped_broadcast.setVisible(state.state == "stopped")
		)
		self.home.client.received_state.connect(self._follow_public_text)
		self.home.client.received_state.connect(lambda _state: self.show_status())
		self.home.unavailable_action.connect(self.ui.state_bar.showMessage)
		self.home.announce_unavailable()
		self._public_text: str | None = None
		"""Le texte public du sonore en cours, titre de l'écoute de l'antenne."""
		self.home.client.received_state.connect(self.broadcast.offer_interruptions)
		self.broadcast.offer_interruptions(STOP)
		self.broadcast.reread_fallback()
		self.broadcast.reread_service()
		self._fetched_just: Card | None = None
		"""La fiche qui vient de s'ouvrir, et de se lire : son passage au premier plan ne la relit pas."""

		for title, source in self._tabs():
			self._add_list(source, title)
		self.incidents = IncidentScreen(ports.tabs.incidents)
		self.incidents.opened.connect(self._open)
		self.tab_manager.add_fixed(self.incidents, _("Incidents"), "incidents")
		self.ui.tabs.setCurrentIndex(0)
		self._calendar_requested = False
		"""Le menu « Affichage » a appelé le calendrier : son onglet reste, même sans événement borné."""
		self.ui.tabs.currentChanged.connect(self._opened_tab)
		self.ui.tabs.currentChanged.connect(self._follow_help)
		self.ui.tabs.tabCloseRequested.connect(self._close)
		self.ui.tabs.tabBar().tabMoved.connect(self.tab_manager.moved_tab)
		self.tab_manager.create_shortcuts()
		self.tab_manager.reopen_tabs()
		self.tab_manager.appending = False
		self._check_empty_screens()
		self._follow_help()
		if not identify(self._application(), self.icon):
			self.statusBar().showMessage(
				_("Icon {icon} unreadable or not found: MachinCast icon instead.").format(icon=self.icon)
			)

	@staticmethod
	def _application() -> QApplication:
		application = QApplication.instance()
		assert isinstance(application, QApplication)
		return application

	def _change_icon(self, icon: Path | None) -> str:
		"""L'icône choisie, pour les fenêtres et les raccourcis déjà installés ; ce qu'en dit la barre d'état."""
		self.icon = icon
		identify(self._application(), icon)
		try:
			places = shortcut.rewrite(icon)
		except OSError as error:
			return _(" Shortcuts not updated: {error}.").format(error=error)
		if not places:
			return ""
		return _(" Icon updated {places}.").format(places=_(" and ").join(places))

	def _change_autostart(self, *, start: bool) -> str:
		"""L'interface démarre, ou non, à la connexion de ce compte (https://github.com/dascritch/machincast/issues/1104) ;
		ce qu'en dit la barre d'état, si le raccourci ne s'écrit pas."""
		try:
			autostart.write(self.icon, start=start)
		except OSError as error:
			return _(" Start at login unchanged: {error}.").format(error=error)
		return ""

	def _fill_menus(self) -> None:
		"""Fichier, Affichage, Onglets, Diffusion, Maintenance, Aide ; une fonction à venir a son entrée, inactive, avec
		son ticket."""
		lost.forget()
		self.file_menu = file = self.menuBar().addMenu(_("&File"))
		# Deux fenêtres : ce qui vaut aussitôt dans l'interface, et ce que Machin player prend à son redémarrage
		# (https://github.com/dascritch/machincast/issues/389).
		for kind in (preferences.INTERFACE, preferences.SERVICE):
			settings = file.addAction(preferences.ENTRIES[kind])
			settings.triggered.connect(lambda _ticked=False, chosen=kind: self._ask_preferences(chosen))
			if self.configuration is None:
				settings.setEnabled(False)
				settings.setToolTip(_("Without a configuration file, the preferences are not saved"))
		file.addSeparator()
		self.quit_entry = quit_ = file.addAction(_("Quit"))
		# Ctrl+Q, le raccourci standard des environnements de bureau, et non Alt+Q
		# (https://github.com/dascritch/machincast/issues/854).
		quit_.setShortcut(QKeySequence("Ctrl+Q"))
		quit_.triggered.connect(self.close)
		display_menu = self.menuBar().addMenu(_("&View"))
		look_up = display_menu.addAction(_("Search…"))
		look_up.setShortcut(QKeySequence("Ctrl+F"))
		# Le signal donne son booléen « coché » : il ne doit pas tenir lieu du texte d'une recherche rouverte.
		look_up.triggered.connect(lambda _ticked=False: self._open_search())

		on_demand = [(title, source.category) for title, source in self._tabs() if source.category in ON_DEMAND]
		for title, category in on_demand:
			open_ = display_menu.addAction(icons.icon_of(category), _("Open the {title} tab").format(title=title))
			open_.triggered.connect(lambda _ticked=False, title=title: self.tab_manager.open_list(title))
		grid = display_menu.addAction(icons.icon("grid"), _("Open the Time grid tab"))
		grid.triggered.connect(self._open_calendar)
		for category, (text, open_tab) in self._single_tabs().items():
			display_menu.addAction(icons.icon(category), text).triggered.connect(open_tab)
		self.preview_action = display_menu.addAction(icons.icon("preview"), _("Pre-listen…"))
		self.preview_action.triggered.connect(lambda: self._preview(None))
		display_menu.addSeparator()
		# Les onglets fermés, à rouvrir (https://github.com/dascritch/machincast/issues/428).
		self.tab_manager.add_reopening(display_menu)
		# En bas du menu (https://github.com/dascritch/machincast/issues/322).
		# F5 relit les onglets, sans entrée de menu (https://github.com/dascritch/machincast/issues/532).
		QShortcut(QKeySequence("F5"), self).activated.connect(self.refresh)
		# https://github.com/dascritch/machincast/issues/398 : relu à chaque ouverture.
		self.tabs_menu = self.menuBar().addMenu(_("&Tabs"))
		self.tabs_menu.aboutToShow.connect(lambda: self.tab_manager.list_tabs(self.tabs_menu))
		# https://github.com/dascritch/machincast/issues/528 : le tableau de l'onglet affiché.
		self.table_menu = table_menu.TableMenu(self.menuBar().addMenu(_("Ta&ble")), self.ui.tabs)
		self.broadcast_menu = self.menuBar().addMenu(_("&Broadcast"))
		self.broadcast_menu.aboutToShow.connect(self.broadcast.reread_service)
		# L'écoute de l'antenne, lancée aussitôt, en tête du menu (https://github.com/dascritch/machincast/issues/245) ;
		# pendant l'écoute, elle l'arrête, et Alt+P fait l'un ou l'autre (https://github.com/dascritch/machincast/issues/256).
		self.listen = self.broadcast_menu.addAction(icons.icon("preview"), "")
		self.listen.setShortcut(QKeySequence("Alt+P"))
		self.listen.triggered.connect(self._switch_listening)
		self._show_listening(False)
		self.broadcast_menu.addSeparator()
		# Démarrer ou arrêter : seule l'entrée qui sert est montrée (https://github.com/dascritch/machincast/issues/530).
		self.controlled_list: dict[str, QAction] = {}
		for verb, (entry, _success, _failure) in control.VERBS.items():
			action = self.broadcast_menu.addAction(icons.icon(verb), entry)
			action.triggered.connect(lambda _ticked=False, verb=verb: self.broadcast.run(verb))
			self.controlled_list[verb] = action
		self.broadcast_menu.addSeparator()
		# Recommencer, Sauter, Insérer après ce sonore, Couper (https://github.com/dascritch/machincast/issues/530) ; la
		# coupure par le secours est relue à l'ouverture du menu, et quand la grille change
		# (https://github.com/dascritch/machincast/issues/323).
		self.on_air_menu = interruption.OnAirMenu(
			self.broadcast_menu,
			self.ports.actions.insertions,
			self.ports.actions.ask_plugins,
			interruption.Requests(
				self.broadcast.interrupt,
				self.broadcast.cut_by_fallback,
				self.broadcast.insert,
				self.broadcast.modified_grid,
				self.ui.state_bar.showMessage,
				self._preview,
			),
			self,
			watched=True,
		)
		self.broadcast_menu.aboutToShow.connect(self.broadcast.reread_fallback)
		# Refaire le tirage des prochains sonores (https://github.com/dascritch/machincast/issues/858).
		self.broadcast_menu.addSeparator()
		regenerate = self.broadcast_menu.addAction(icons.icon("restart"), _("Regenerate the next titles"))
		regenerate.triggered.connect(self.broadcast.regenerate)
		# Une entrée par plugin activé, relue à chaque ouverture (https://github.com/dascritch/machincast/issues/587) ;
		# Alt+U l'ouvre, Alt+P restant au moniteur de l'antenne.
		self.plugins_menu = self.menuBar().addMenu(_("Pl&ugins"))
		self.plugins_menu.aboutToShow.connect(self._fill_plugins_menu)
		self._fill_plugins_menu()
		maintenance = self.menuBar().addMenu(_("&Maintenance"))
		_upcoming(
			maintenance.addAction(_("Output monitor…")), "ticket 85"
		)  # https://github.com/dascritch/machincast/issues/85
		maintenance.addSeparator()
		self.indexings: dict[bool, QAction] = {}
		"""L'action de chaque mode, selon full_audit : grisée tant que son indexation tourne."""
		for full_audit in (False, True):
			action = maintenance.addAction(TITLES[full_audit])
			action.triggered.connect(lambda _ticked=False, audit=full_audit: self._index(full_audit=audit))
			self.indexings[full_audit] = action
		# Où en sont les indexations (https://github.com/dascritch/machincast/issues/392).
		self.indexing_status = maintenance.addAction(_("Indexing status…"))
		self.indexing_status.triggered.connect(self._show_indexing_status)
		self.status_window: indexing_status.StatusWindow | None = None
		maintenance.addSeparator()
		# Grisée pendant toute indexation lancée d'ici : ses migrations attendraient la base
		# (https://github.com/dascritch/machincast/issues/127).
		self.database_maintenance = maintenance.addAction(control.MAINTENANCE)
		self.database_maintenance.triggered.connect(self._maintain_database)
		# L'export de la base, pour un plan de reprise d'activité (https://github.com/dascritch/machincast/issues/347).
		self.export = maintenance.addAction(control.EXPORT)
		self.export.triggered.connect(self._export_database)
		self.exporting = control.Export(self)
		self.exporting.finished.connect(self._exported_database)
		# Le fichier de paramètres, copié à côté des sauvegardes de la base (https://github.com/dascritch/machincast/issues/853).
		maintenance.addAction(parameters_export.TITLE).triggered.connect(self._export_parameters)
		# Les deux à la fois, sur une clé USB ou un disque (https://github.com/dascritch/machincast/issues/828).
		self.backing_up = control.Export(self, external_backup.KIND)
		self.backing_up.finished.connect(self.statusBar().showMessage)
		maintenance.addAction(external_backup.TITLE + "…").triggered.connect(self.show_external_backup)
		# L'installation des plugins activés à la validation des paramètres du service
		# (https://github.com/dascritch/machincast/issues/587).
		self.plugin_installer = plugins_page.Installer(self)
		self.plugin_installer.finished.connect(self.statusBar().showMessage)
		# La lecture des sonores par le service de diffusion (https://github.com/dascritch/machincast/issues/381).
		self.grant_read = maintenance.addAction(control.GRANT_READ)
		self.grant_read.triggered.connect(self.broadcast.grant_read_files)
		maintenance.aboutToShow.connect(self.broadcast.reread_grant_read)
		self.broadcast.reread_grant_read()
		# Où déposer des sonores, et ce qu'occupe chaque banque (https://github.com/dascritch/machincast/issues/533).
		maintenance.addAction(disk_space.TITLE + "…").triggered.connect(self.show_disk_space)
		# Les éléments supprimés, à restaurer (https://github.com/dascritch/machincast/issues/700).
		self.deleted_entry = maintenance.addAction(deleted_elements.TITLE + "…")
		self.deleted_entry.triggered.connect(self.show_deleted_elements)
		self.deleted_window: deleted_elements.DeletedElementsWindow | None = None
		self.grid_check_entry = maintenance.addAction(grid_check.TITLE + "…")
		self.grid_check_entry.triggered.connect(self.show_grid_check)
		self.grid_check_window: grid_check.GridCheckWindow | None = None
		self.help_menu = help_ = self.menuBar().addMenu(_("&Help"))
		# L'aide de l'onglet affiché, en page et en infobulles (https://github.com/dascritch/machincast/issues/534).
		self.tab_help = help_.addAction(tab_help.label(None))
		self.tab_help.triggered.connect(self._open_tab_help)
		self.contextual_help = tab_help.ContextualHelp(self)
		# Ctrl+W ferme une fenêtre secondaire (https://github.com/dascritch/machincast/issues/854).
		self.close_key = secondary_windows.CloseKey(self)
		self.contextual = help_.addAction(tab_help.CONTEXTUAL)
		self.contextual.setShortcut(QKeySequence(tab_help.SHORTCUT))
		self.contextual.setShortcutContext(Qt.ShortcutContext.WindowShortcut)
		self.contextual.triggered.connect(self._toggle_contextual_help)
		help_.addSeparator()
		help_.addAction(_("Documentation")).triggered.connect(lambda: dialogs.open_page(version.documentation()))
		# Le document de l'équipe et son lien (https://github.com/dascritch/machincast/issues/451).
		help_.addAction(installation_notes.NOTES).triggered.connect(self._open_notes)
		self.team_link = help_.addAction(installation_notes.TEAM_LINK)
		self.team_link.triggered.connect(lambda: installation_notes.open_team_link(self.configuration))
		self._show_team_link()
		help_.addAction(_("Report a problem…")).triggered.connect(lambda: dialogs.open_page(TICKETS))
		help_.addAction(_("Version")).triggered.connect(
			lambda: dialogs.show_version(self, version.text(), version.of_the_version())
		)
		for menu in (file, display_menu, self.tabs_menu, self.broadcast_menu, maintenance, help_):
			menu.setToolTipsVisible(True)
		self._plugin_menus(help_)

	def _plugin_menus(self, help_: QMenu) -> None:
		"""Les menus et les entrées que les plugins ajoutent à la barre de menus, avant « Aide »
		(https://github.com/dascritch/machincast/issues/591) ; une réponse d'un autre type est consignée, et laissée."""
		data: dict[str, object] = {"window": self, "parent": self}
		for plugin, answer in self.ports.actions.ask_plugins(MENU_POINT, data):
			answers = [answer]
			if isinstance(answer, list):
				answers = answer
			for given in answers:
				self._plugin_menu(plugin, given, help_.menuAction())

	def _plugin_menu(self, plugin: str, given: object, before: QAction) -> None:
		match given:
			case QMenu():
				given.setParent(self.menuBar(), given.windowFlags())
				self.menuBar().insertMenu(before, given)
			case QAction():
				self.menuBar().insertAction(before, given)
			case _:
				log.warning(_("plugin “{plugin}”: a menu or an action is expected").format(plugin=plugin))

	def _help_kind(self) -> str | None:
		"""Le genre de l'onglet affiché, pour son aide."""
		screen = self.ui.tabs.currentWidget()
		category = None
		if isinstance(screen, Card):
			category = screen.category
		return tab_help.kind_of(self.tab_manager.tab_key(screen), category)

	def _follow_help(self) -> None:
		"""« Aide sur … » nomme le genre de l'onglet affiché, et l'aide contextuelle suit ses éléments."""
		kind = self._help_kind()
		self.tab_help.setText(tab_help.label(kind))
		self.tab_help.setEnabled(kind is not None)
		self.contextual_help.follow(self.ui.tabs.currentWidget(), kind)

	def _open_tab_help(self) -> None:
		kind = self._help_kind()
		if kind is not None:
			dialogs.open_page(tab_help.address(kind, version.documentation()))

	def _toggle_contextual_help(self) -> None:
		"""F1 : l'aide contextuelle s'active, et l'entrée propose de la désactiver ; ou l'inverse."""
		if self.contextual_help.toggle():
			self.contextual.setText(tab_help.DISABLE_CONTEXTUAL)
			self.ui.state_bar.showMessage(tab_help.ACTIVE)
			return
		self.contextual.setText(tab_help.CONTEXTUAL)
		self.ui.state_bar.clearMessage()

	def _open_notes(self) -> None:
		self.statusBar().showMessage(installation_notes.open_notes(self.configuration))

	def _show_team_link(self) -> None:
		"""« Lien de l'équipe… » est inactive sans adresse, et son infobulle dit où la donner."""
		active = installation_notes.settings(self.configuration).team_link is not None
		self.team_link.setEnabled(active)
		tooltip = ""
		if not active:
			tooltip = installation_notes.WITHOUT_TEAM_LINK
		self.team_link.setToolTip(tooltip)

	def _show_news(self) -> None:
		"""Une seule fois par version, et par compte : la version vue est retenue dans les réglages des vues."""
		news = version.of_the_version()
		settings = columns.settings()
		if (news is None) or (settings.value(version.NEWS_KEY) == news.version):
			return
		dialogs.show_news(self, news)
		settings.setValue(version.NEWS_KEY, news.version)

	def show_disk_space(self) -> None:
		"""La fenêtre « Espace disque », une à la fois, relue à chaque ouverture."""
		if self.disk_space is not None:
			self.disk_space.close()
		self.disk_space = disk_space.DiskSpaceWindow(self.ports.windows.directories, self, access.service_account())
		secondary_windows.fit(self.disk_space, self)
		self.disk_space.show()

	def show_external_backup(self) -> None:
		"""La fenêtre « Sauvegarder sur un support externe », relue à chaque ouverture, sauf pendant une sauvegarde, dont
		elle dit la fin."""
		if (self.external_backup is None) or (not self.backing_up.running()):
			self.external_backup = external_backup.ExternalBackupWindow(
				self.ports.windows.external_backup, self.backing_up, self.configuration, self
			)
		self.external_backup.show()
		self.external_backup.activateWindow()

	def show_deleted_elements(self) -> None:
		"""La fenêtre « Éléments supprimés », une à la fois, relue à chaque ouverture ; un double-clic ouvre une fiche."""
		if self.deleted_window is not None:
			self.deleted_window.close()
		self.deleted_window = deleted_elements.DeletedElementsWindow(self.ports.windows.deleted, self)
		self.deleted_window.opened.connect(self._open_card)
		secondary_windows.fit(self.deleted_window, self)
		self.deleted_window.show()

	def show_grid_check(self) -> None:
		"""La fenêtre « Vérifier la grille », une à la fois ; un double-clic sur un chevauchement ouvre une fiche."""
		if self.grid_check_window is not None:
			self.grid_check_window.close()
		self.grid_check_window = grid_check.GridCheckWindow(
			self.ports.windows.grid_check,
			self.ports.tabs.calendar.grid,
			self.ports.actions.ask_plugins,
			self.clock,
			self,
		)
		self.grid_check_window.opened.connect(self._open_card)
		self.grid_check_window.modified_grid.connect(self.broadcast.modified_grid)
		secondary_windows.fit(self.grid_check_window, self)
		self.grid_check_window.show()

	def _found_database(self) -> None:
		"""La base est revenue (https://github.com/dascritch/machincast/issues/1229) : l'onglet affiché se relit, sauf une
		fiche modifiée, qui garde sa saisie."""
		self.ui.state_bar.showMessage(_("Database back."))
		self._opened_tab(self.ui.tabs.currentIndex())

	def _needing_database(self) -> list[QWidget | QAction]:
		"""Ce qui se grise quand la base est inaccessible (https://github.com/dascritch/machincast/issues/1230) : tout, sauf
		circuler entre les onglets ouverts, « Quitter » et l'aide."""
		kept = (self.file_menu.menuAction(), self.tabs_menu.menuAction(), self.help_menu.menuAction(), self.quit_entry)
		entries = [entry for entry in (*self.menuBar().actions(), *self.file_menu.actions()) if entry not in kept]
		return [self.remote_connections, *self._screens(QWidget), *entries]

	def refresh(self) -> None:
		"""Relit l'onglet ouvert, l'airplay de l'onglet Antenne et les fiches ; une liste se relit déjà à son
		ouverture. L'onglet Airplay ouvert suit celui de l'onglet Antenne. Sans la base, rien."""
		if self.lost_database.known:
			return
		if not isinstance(self.ui.tabs.currentWidget(), AirplayScreen):
			self._opened_tab(self.ui.tabs.currentIndex())
		self.home.refresh_airplay()
		titles: defaultdict[Refreshed, list[str]] = defaultdict(list)
		for card in self.cards():
			title = card.title()
			result = card.refresh()
			titles[result].append(title)
			if result is Refreshed.ERASED:
				self._remove(card)
		text = _("Tabs refreshed.")
		if Refreshed.LEFT in titles:
			text = _("{text} Cards left as they are: {titles}.").format(
				text=text, titles=_titles(titles[Refreshed.LEFT])
			)
		if Refreshed.ERASED in titles:
			text = _("{text} Cards closed, their element is no longer in the database: {titles}.").format(
				text=text, titles=_titles(titles[Refreshed.ERASED])
			)
		self.ui.state_bar.showMessage(text)

	def _screens[Screen: QWidget](self, kind: type[Screen]) -> list[Screen]:
		"""Les onglets ouverts qui sont de ce genre d'écran, dans leur ordre."""
		tabs = self.ui.tabs
		return [screen for screen in map(tabs.widget, range(tabs.count())) if isinstance(screen, kind)]

	def cards(self) -> list[Card]:
		return self._screens(Card)

	def _sound_cards(self) -> str:
		"""Les périphériques de l'antenne et de la pré-écoute, tels que le fichier de configuration les donne alors."""
		audio = self.audio
		if self.configuration is not None:
			with contextlib.suppress(InvalidConfiguration, OSError):
				audio = load(self.configuration).audio
		return crash.sound_cards(audio, preview=True)

	def _shown_tab(self) -> str:
		"""Le titre complet de l'onglet au premier plan."""
		index = self.ui.tabs.currentIndex()
		if index < 0:
			return "—"
		return self.tab_manager.full_title(index)

	def _prelistened(self) -> str:
		"""Le fichier ou le stream de la pré-écoute, s'il y en a un."""
		if self.preview is None:
			source = None
		else:
			source = self.preview.player.source
		if source is None:
			return "—"
		return f"{source.title} : {source.address}"

	@property
	def interruptions(self) -> dict[str, QAction]:
		"""Les entrées du menu « Diffusion », recréées si Qt les a détruites
		(https://github.com/dascritch/machincast/issues/658)."""
		return self.on_air_menu.actions

	@property
	def cutoff_by_fallback(self) -> QAction:
		return self.on_air_menu.fallback

	def closeEvent(self, event: QCloseEvent) -> None:
		"""Ferme la fenêtre, sauf si une fiche refuse de se fermer ; les onglets ouverts sont retenus et les écrans arrêtés."""
		if not all(card.can_close() for card in self.cards()):
			event.ignore()
			return
		# Ses entrées se détruisent avec elle : rien d'inattendu (https://github.com/dascritch/machincast/issues/658).
		self.on_air_menu.watched = False
		self.close_key.release()
		self.contextual_help.release()
		self.tab_manager.watched = False
		self.tab_manager.retain_tabs()
		screens: list[Card | List | SearchScreen | SimulationScreen | TransitionScreen] = [
			*self.cards(),
			*self._screens(List),
			*self._screens(SearchScreen),
			*self._screens(SimulationScreen),
			*self._screens(TransitionScreen),
		]
		for screen in screens:
			screen.shut_down()
		self.checker.halt()
		self.full_check.halt()
		self.home.close()
		for key in (SOUND_CARDS, WPCTL_STATUS, PRELISTENED, SHOWN_TAB):
			crash.provide(key, None)
		if self.preview is not None:
			self.preview.close()
		super().closeEvent(event)

	def _reopen(self, key: str) -> None:
		"""Rouvre un onglet retenu ; un onglet fixe l'est déjà, une clé inconnue est ignorée."""
		category, _separator, rest = key.partition(":")
		match category:
			case _ if (category == "list") and (rest in ON_DEMAND) and (rest in self.tab_manager.keys.values()):
				self.tab_manager.open_list(rest)
			case "search":
				self._open_search(rest)
			case "card":
				card_type, _separator, identifier = rest.partition(":")
				if (card_type in self._cards) and (identifier.isascii()) and (identifier.isdecimal()):
					self._reopen_card(card_type, int(identifier))
			case _ if category in self._single_tabs():
				_text, open_tab = self._single_tabs()[category]
				open_tab()

	def _single_tabs(self) -> dict[str, tuple[str, Callable[[], None]]]:
		"""Les onglets offerts qui ne s'ouvrent qu'à la demande, un seul à la fois : l'entrée du menu, et de quoi les
		ouvrir. L'API est celle des comptes de l'intranet (https://github.com/dascritch/machincast/issues/537)."""
		tabs = (
			("simulation" in self.offered, "simulation", _("Open the Simulation tab"), self._open_simulation),
			("crossfades" in self.offered, "transitions", _("Open the Transitions tab"), self._open_transitions),
			(True, "airplay", _("Open the Airplay tab"), self._open_airplay),
			(self.api_offered, "api", _("Open the API tab"), self._open_api),
		)
		return {category: (text, open_tab) for offered, category, text, open_tab in tabs if offered}

	def _reopen_card(self, category: str, identifier: int) -> None:
		"""Seulement si l'élément est en base, et n'est pas supprimé."""
		ports = self.ports.cards.common[category]
		if (ports.card.exists(identifier)) and (ports.deletion.deleted_at(identifier) is None):
			self._open_card(category, identifier)
			return
		log.info(
			_("card {card_type} {identifier} forgotten: the element is no longer in the database").format(
				card_type=category, identifier=identifier
			)
		)

	def _open_card(self, category: str, identifier: int | None) -> None:
		"""Ouvre la fiche d'un élément, ou ramène au premier plan celle déjà ouverte ; None pour un nouvel élément."""
		for opened in self.cards():
			if (identifier is not None) and ((opened.category, opened.identifier) == (category, identifier)):
				self.ui.tabs.setCurrentWidget(opened)
				return
		card = self._cards[category](identifier)
		card.changed_title.connect(lambda title: self._rename(card, title))
		card.requested_opening.connect(self._open)
		card.deleted.connect(lambda: self._remove(card, remembered=False))
		# « Enregistrer » a réussi : l'onglet se ferme (https://github.com/dascritch/machincast/issues/382).
		card.finished.connect(lambda: self._remove(card))
		card.requested_duplication.connect(self._duplicate)
		card.requested_preview.connect(self._preview)
		match card:
			case BankCard():
				card.opened_menu.connect(self._offer_plugin_entries)
			case FeedCard():
				# Le flux tel que la fiche le règle (https://github.com/dascritch/machincast/issues/803).
				card.requested_source.connect(self._preview_source)
				# Une entrée retirée des Paramètres du service garde son feed, que la fiche signale
				# (https://github.com/dascritch/machincast/issues/623).
				card.show_inputs([audio_input.device for audio_input in self.audio.inputs])
			case SoundCard():
				card.requested_check.connect(
					lambda sound, force, card=card: self._check_fully(card, sound, force=force)
				)
				card.requested_transition.connect(self._try_transition)
			case EventCard():
				card.deleted.connect(self._guarantee_background_programming)
				card.saved.connect(self._guarantee_background_programming)
				# Une session rétablie depuis la fiche (https://github.com/dascritch/machincast/issues/295), comme depuis
				# le calendrier : la barre d'état l'annonce, et Machin player relit la grille.
				card.restored_session.connect(self.ui.state_bar.showMessage)
				card.restored_session.connect(self.broadcast.modified_grid)
		# Une fiche enregistrée, supprimée ou restaurée vaut aussitôt à l'antenne
		# (https://github.com/dascritch/machincast/issues/266) : Machin player relit la grille, et ne recalcule que si
		# ce qui règle l'antenne a changé. Un sonore ou une banque supprimé quitte les listes des événements.
		card.saved.connect(self.broadcast.modified_grid)
		card.deleted.connect(self.broadcast.modified_grid)
		# Un fichier réactivé se vérifie aussitôt (https://github.com/dascritch/machincast/issues/1018).
		card.saved.connect(lambda _identifier: self.checker.recheck(card.reenabled, self.silence_threshold))
		# Et un fichier déposé sur la fiche (https://github.com/dascritch/machincast/issues/1146).
		card.saved.connect(lambda _identifier: self.checker.check(card.added_files))
		self.tab_manager.add_tab(card, card.title())
		# Elle vient de se lire : passer au premier plan ne la relit pas (https://github.com/dascritch/machincast/issues/305).
		self._fetched_just = card
		self.ui.tabs.setCurrentWidget(card)
		self._fetched_just = None

	def _offer_plugin_entries(self, menu: QMenu, category: str, identifiers: list[int], clicked: int) -> None:
		"""Les entrées des plugins au clic droit sur des éléments (https://github.com/dascritch/machincast/issues/591) ; ce
		qu'elles ont fait se dit dans la barre d'état (https://github.com/dascritch/machincast/issues/1097)."""
		data = {
			"menu": menu,
			"category": category,
			"identifiers": identifiers,
			"clicked": clicked,
			"parent": menu.parentWidget(),
			"announce": self.ui.state_bar.showMessage,
		}
		self.ports.actions.ask_plugins(CONTEXT_MENU_POINT, data)

	def _duplicate(self, category: str, identifier: int) -> None:
		"""Une nouvelle fiche, copie de l'élément (https://github.com/dascritch/machincast/issues/130) : rien n'est
		enregistré avant « Enregistrer »."""
		self._open_card(category, None)
		card = self.ui.tabs.currentWidget()
		assert isinstance(card, Card)
		card.copy(identifier)

	def _check_fully(self, card: SoundCard, sound: int, *, force: bool = False) -> None:
		"""L'audit complet du sonore, au seuil de silence de la configuration ; sa fiche attend. force : même un fichier
		déjà audité est relu (https://github.com/dascritch/machincast/issues/388)."""
		card.wait_check()
		self.full_check.launch(sound, self.silence_threshold, force=force)

	def _check_sound(self, sound: int) -> None:
		"""L'audit complet du sonore, forcé, demandé par la fenêtre de pré-écoute (https://github.com/dascritch/machincast/issues/823) : sa
		fiche, si elle est ouverte, attend sa fin."""
		for card in self._screens(SoundCard):
			if card.identifier == sound:
				card.wait_check()
		self.full_check.launch(sound, self.silence_threshold, force=True)

	def _full_finished_check(self, sound: int, text: str) -> None:
		"""La barre d'état le dit ; la fiche du sonore, encore ouverte, propose de se rafraîchir."""
		self.ui.state_bar.showMessage(text)
		for card in self._screens(SoundCard):
			if card.identifier == sound:
				card.finished_check(text)

	def changeEvent(self, event: QEvent) -> None:
		"""Le focus revient sur la fenêtre principale : les fiches que la pré-écoute a changées se relisent."""
		super().changeEvent(event)
		if (event.type() == QEvent.Type.ActivationChange) and (self.isActiveWindow()):
			self._refresh_stale_cards()

	def _refresh_stale_cards(self) -> None:
		"""Les fiches de sonore ouvertes dont la pré-écoute a enregistré des réglages se relisent ; une fiche modifiée
		demande, comme toujours, quoi faire de ses modifications."""
		stale, self._stale_cards = self._stale_cards, set()
		for card in self._screens(SoundCard):
			if card.identifier in stale:
				card.refresh()

	def _rename(self, card: QWidget, title: str) -> None:
		self.tab_manager.title_tab(self.ui.tabs.indexOf(card), title)

	def _preview(self, sound: int | None) -> None:
		"""La fenêtre de pré-écoute, au premier plan : le sonore demandé y remplace le précédent ; sans sonore, elle
		garde le sien."""
		preview = self._preview_window()
		if preview is None:
			return
		if (sound is not None) or (not preview.isVisible()):
			preview.preview(sound)
		self._show_preview(preview)

	def _preview_window(self) -> PreviewWindow | None:
		"""La fenêtre de pré-écoute, pas encore montrée : remplie avant, elle s'ouvre à la hauteur de son contenu
		(https://github.com/dascritch/machincast/issues/1150). Elle n'a pas de fenêtre parente (https://github.com/dascritch/machincast/issues/325) : le bureau
		lui donne sa propre entrée dans le gestionnaire des tâches, et ne la garde pas au-dessus de l'interface. Elle se
		ferme avec l'interface (closeEvent), et disparaît avec elle. Désactivée, sur l'entrée « Sortie factice », elle
		ne s'ouvre jamais (https://github.com/dascritch/machincast/issues/339)."""
		if display.disabled_preview():
			return None
		if self.preview is None:
			self.preview = PreviewWindow(
				self.ports.windows.preview,
				self.ports.windows.fine_settings,
				self.audio,
				self.configuration,
				sound_ports=self.sound_ports,
			)
			self.preview.changed_listening.connect(self._show_listening)
			self.preview.requested_check.connect(self._check_sound)
			self.preview.changed_output.connect(self._change_preview_output)
			self.preview.saved.connect(self._stale_cards.add)
			self.full_check.finished.connect(self.preview.fine.finish_audit)
			self.preview.closed.connect(self._refresh_stale_cards)
			self.transition_heard.connect(self.preview.halt)
			self.destroyed.connect(self.preview.deleteLater)
		return self.preview

	def _change_preview_output(self, device: str) -> None:
		"""La sortie choisie dans la fenêtre de pré-écoute vaut pour toute l'interface
		(https://github.com/dascritch/machincast/issues/1279)."""
		self.audio = dataclasses.replace(self.audio, preview=device)
		self.audio_changed.emit(self.audio)

	def _show_preview(self, preview: PreviewWindow) -> None:
		self.preview_shown.emit()
		preview.show()
		preview.raise_()
		preview.activateWindow()

	def _preview_source(self, source: PreviewSource) -> None:
		"""La fenêtre de pré-écoute, au premier plan, sur une source qui n'est pas un sonore en base : le flux d'un feed
		tel que sa fiche le règle (https://github.com/dascritch/machincast/issues/803)."""
		preview = self._preview_window()
		if preview is not None:
			preview.preview_source(source)
			self._show_preview(preview)

	def _switch_listening(self) -> None:
		"""L'entrée d'écoute de l'antenne, ou Alt+P : l'arrête pendant l'écoute, la lance sinon."""
		if (self.preview is not None) and (self.preview.on_air_listening()):
			self.preview.halt()
			return
		self._listen_on_air(launch=True)

	def _show_listening(self, ongoing: bool) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		text, tooltip = LISTENING[ongoing]
		self.listen.setText(text)
		display.set_preview(self.listen, active=True, tooltip=tooltip)
		self.home.ui.monitor.setText(text)
		display.set_preview(self.home.ui.monitor, active=True, tooltip=tooltip)
		self._show_monitor()

	def _show_monitor(self) -> None:
		"""Le bouton du moniteur, dans le cartouche de la diffusion, seulement quand elle tourne, blanc compris, ou
		pendant l'écoute de l'antenne, pour l'arrêter : à l'arrêt, il n'y a rien à écouter
		(https://github.com/dascritch/machincast/issues/604)."""
		listening = (self.preview is not None) and (self.preview.on_air_listening())
		on_air = self.home.state.state in broadcast_status.ON_AIR_STATES
		self.home.ui.monitor.setVisible((on_air) or (listening))

	def _follow_preview(self) -> None:
		"""Sur l'entrée « Sortie factice » de la pré-écoute, ses boutons et ses entrées de menu sont grisés, partout
		(https://github.com/dascritch/machincast/issues/339) : ceux de la fenêtre, de l'onglet Antenne et des fiches de
		sonores ouvertes ; les menus contextuels le sont à leur ouverture."""
		display.disable_preview(disabled=self.audio.disabled_preview())
		display.set_preview(self.preview_action, active=True, tooltip=self.preview_action.text())
		ongoing = (self.preview is not None) and (self.preview.on_air_listening())
		self._show_listening(ongoing)
		self.home.follow_preview()
		cards: list[SoundCard | FeedCard] = [*self._screens(SoundCard), *self._screens(FeedCard)]
		for card in cards:
			card.follow_preview()

	def _listen_on_air(self, launch: bool = False) -> None:  # noqa: FBT001, FBT002  # signal de Qt : le booléen arrive par sa position
		"""Double clic sur le VU-mètre de l'onglet Antenne : l'antenne dans la fenêtre de pré-écoute
		(https://github.com/dascritch/machincast/issues/24) ; par le bouton « Pré-écoute » de la fenêtre, lancée
		aussitôt (https://github.com/dascritch/machincast/issues/223)."""
		preview = self._preview_window()
		if preview is not None:
			preview.listen_on_air(self._public_text, launch=launch)
			self._show_preview(preview)

	def _follow_public_text(self, state: PlaybackState) -> None:
		self._public_text = None
		if state.ongoing is not None:
			self._public_text = state.ongoing.public_text
		if self.preview is not None:
			self.preview.follow_on_air(self._public_text)

	def _next_broadcast_menu(self, menu: QMenu, identifier: int, _name: str) -> None:
		"""Au clic droit sur la prochaine diffusion d'un événement, « Reprogrammer la prochaine diffusion… », inactive
		sans session à décaler, ou pour un événement déjà à l'antenne (https://github.com/dascritch/machincast/issues/670)."""
		now = self.clock.now()
		with self.ports.tabs.calendar.sessions.together():
			broadcast = next_broadcasts(self.ports.tabs.calendar.grid, now).get(identifier)
		reason = refusal(broadcast, now)
		entry = menu.addAction(RESCHEDULE)
		menu.setToolTipsVisible(True)
		entry.setEnabled(reason == "")
		entry.setToolTip(reason)
		if broadcast is not None:
			entry.triggered.connect(lambda _ticked=False: self._reschedule(broadcast))

	def _reschedule(self, broadcast: Broadcast) -> None:
		"""Décale la prochaine diffusion, choisie à côté d'un calendrier réduit à sa semaine, comme « Décaler cette
		session… » du calendrier."""
		reduced = Calendar(self.ports.tabs.calendar, self.clock)
		reduced.setObjectName("reduced_calendar")
		reduced.setMinimumSize(REDUCED_CALENDAR)
		reduced.show_week_of(broadcast.session.start.date())
		moved = move_session(self, self.ports.tabs.calendar, broadcast.session, self.clock.now(), beside=reduced)
		if moved is None:
			return
		text, changed = moved
		if changed:
			self.calendar.refresh()
			self._opened_tab(self.ui.tabs.currentIndex())
			self.broadcast.modified_grid()
		self.ui.state_bar.showMessage(text)

	def _open_calendar(self) -> None:
		"""Le calendrier, onglet fixe, revient au premier plan (https://github.com/dascritch/machincast/issues/307) ;
		sans événement borné, une information dit à quoi sert la grille
		(https://github.com/dascritch/machincast/issues/882)."""
		self._calendar_requested = True
		self.tab_manager.show_calendar(self.calendar, _("Calendar"), shown=True)
		self.ui.tabs.setCurrentWidget(self.calendar)
		if not self._events().bounded:
			dialogs.inform(
				self,
				_("Calendar"),
				_("Welcome to the time grid of your events. Click a time to create an event."),
			)

	def _check_empty_screens(self) -> None:
		"""L'onglet Antenne montre son invitation sans aucun événement, et l'onglet Calendrier n'existe qu'avec un
		événement borné dans le temps, ou une fois appelé par le menu « Affichage »
		(https://github.com/dascritch/machincast/issues/882)."""
		events = self._events()
		shown = kinds.read(self.ports.tabs.kinds)
		self.home.show_kinds(shown)
		self.on_air_menu.show_kinds(shown)
		self.home.show_empty(empty=not events.exist)
		self.tab_manager.show_calendar(
			self.calendar, _("Calendar"), shown=(events.bounded) or (self._calendar_requested)
		)

	def _events(self) -> EventPresence:
		"""Une base injoignable laisse les écrans tels qu'ils seraient avec des événements
		(https://github.com/dascritch/machincast/issues/882)."""
		return read_or(EventPresence(exist=True, bounded=True), self.ports.tabs.presence.events, _("events"))

	def _create_first(self, category: str, preset: str) -> None:
		"""Le bouton d'une invitation ouvre la fiche du premier élément, préremplie pour un événement
		(https://github.com/dascritch/machincast/issues/882)."""
		self._open_card(category, None)
		card = self.ui.tabs.currentWidget()
		if isinstance(card, EventCard):
			card.prefill(preset, self.clock.now())

	def _open_search(self, text: str | None = None) -> None:
		"""Ctrl+F : un nouvel onglet de recherche, le curseur dans son champ ; sur une recherche encore vide, le curseur
		y va seulement (https://github.com/dascritch/machincast/issues/502). Une recherche rouverte, fermée ou retenue
		au lancement, reprend son texte."""
		tabs = self.ui.tabs
		current = tabs.currentWidget()
		if (text is None) and (isinstance(current, SearchScreen)) and (current.title() == EMPTY_SEARCH):
			current.focus()
			return
		opened = SearchScreen(self.searches)
		opened.opened.connect(self._open)
		opened.insertion.connect(self.broadcast.insert)
		opened.opened_menu.connect(self._offer_plugin_entries)
		opened.on_air = self.broadcast.on_air
		self._add_search_fields(opened)
		opened.retitled.connect(lambda: self._title_search(opened))
		self.tab_manager.add_tab(opened, opened.title())
		tabs.setCurrentWidget(opened)
		# L'onglet au premier plan se relit (_opened_tab) : encore vide, il ne cherche rien.
		if text is not None:
			opened.field.setText(text)
		opened.focus()

	def _add_search_fields(self, opened: SearchScreen) -> None:
		"""Les champs des plugins (https://github.com/dascritch/machincast/issues/1099) ; une réponse d'un autre type est
		consignée, et laissée."""
		for plugin, answer in self.ports.actions.ask_plugins(SEARCH_FIELDS_POINT, {"parent": opened}):
			if isinstance(answer, SearchField):
				opened.add_field(answer)
			else:
				log.warning(_("plugin “{plugin}”: a search field is expected").format(plugin=plugin))

	def _title_search(self, search: SearchScreen) -> None:
		"""L'onglet d'une recherche est titré de ce qu'elle cherche, au fil de la frappe."""
		index = self.ui.tabs.indexOf(search)
		if index >= 0:
			self.tab_manager.title_tab(index, search.title())

	def _open_simulation(self) -> None:
		"""Un seul onglet de simulation (https://github.com/dascritch/machincast/issues/37) : celui qui est ouvert
		revient au premier plan, avec son résultat."""
		simulation = next(iter(self._screens(SimulationScreen)), None)
		if simulation is None:
			simulation = SimulationScreen(self.clock, self.configuration, self.ports.tabs.simulated_events)
			self.tab_manager.add_tab(simulation, _("Simulation"))
		self.ui.tabs.setCurrentWidget(simulation)

	def _open_transitions(self) -> None:
		"""Un seul onglet Enchaînements (https://github.com/dascritch/machincast/issues/1006). Il s'écoute sur la sortie de
		pré-écoute : une seule écoute à la fois, la dernière demandée arrête l'autre."""
		transitions = next(iter(self._screens(TransitionScreen)), None)
		if transitions is None:
			ports = TransitionPorts(
				sounds=self.ports.windows.preview,
				plans=self.ports.tabs.on_air(self._metadata()).on_air,
				uses=self.ports.cards.sound.uses,
				saving=SavingPorts(
					self.ports.windows.fine_settings, self.ports.cards.bank.banks, self._change_default_crossfades
				),
				choose=self.ports.actions.choose,
				playback=self.sound_ports.playback,
				excerpts=self.sound_ports.excerpts,
				silence_threshold=lambda: self.silence_threshold,
			)
			transitions = TransitionScreen(ports, self.audio)
			transitions.listening.connect(self.transition_heard)
			transitions.opened_card.connect(partial(self._open_card, "sound"))
			self.preview_shown.connect(transitions.halt)
			self.audio_changed.connect(transitions.change_audio)
			self.tab_manager.add_tab(transitions, _("Transitions"))
		self.ui.tabs.setCurrentWidget(transitions)

	def _try_transition(self, outgoing: Cue, incoming: Cue) -> None:
		"""Deux sonores de l'onglet Antenne (https://github.com/dascritch/machincast/issues/1288), ou celui d'une fiche
		(https://github.com/dascritch/machincast/issues/1304), dans l'onglet Enchaînements."""
		self._open_transitions()
		next(iter(self._screens(TransitionScreen))).put(outgoing, incoming)

	def _open_airplay(self) -> None:
		"""Un seul onglet Airplay (https://github.com/dascritch/machincast/issues/244) : celui qui est ouvert revient au
		premier plan. Il se relit quand l'onglet Antenne voit un nouveau sonore."""
		airplay = next(iter(self._screens(AirplayScreen)), None)
		if airplay is None:
			metadata = self._metadata()
			airplay = AirplayScreen(self.ports.tabs.plays(metadata), self.clock, metadata)
			airplay.opened.connect(self._open)
			airplay.requested_preview.connect(self._preview)
			airplay.announces.connect(self.ui.state_bar.showMessage)
			self.home.reread_airplay.connect(airplay.follow)
			self.tab_manager.add_tab(airplay, _("Airplay"))
		self.ui.tabs.setCurrentWidget(airplay)

	def _open_api(self) -> None:
		"""Un seul onglet « API » : celui qui est ouvert revient au premier plan."""
		api = next(iter(self._screens(ApiScreen)), None)
		if api is None:
			hours = SESSION
			if self.configuration is not None:
				hours = preferences.intranet(self.configuration).session
			api = ApiScreen(
				self.ports.tabs.accounts,
				self.ports.tabs.account_sessions,
				self.ports.tabs.authenticators,
				hours,
				issuer=f"{ISSUER} {self.station}".strip(),
			)
			self.remote_connections.refused.connect(lambda _said: api.refresh_sessions())
			api.announces.connect(self.ui.state_bar.showMessage)
			self.tab_manager.add_tab(api, _("API"))
		self.ui.tabs.setCurrentWidget(api)

	def _metadata(self) -> Metadata:
		"""Le masquage et le texte public de la configuration, pour le texte public des exports de l'airplay."""
		if self.configuration is None:
			return WITHOUT_METADATA
		try:
			return load(self.configuration).metadata
		except (InvalidConfiguration, OSError) as error:
			log.warning(_("unreadable configuration, exports without hiding: {error}").format(error=error))
			return WITHOUT_METADATA

	def _create_event(self, start: datetime) -> None:
		"""Un nouvel événement, à l'heure cliquée dans le calendrier, s'ouvre dans sa fiche si on le confirme."""
		end = start + ONE_HOUR
		text = _("Create an event on {long_date} from {start:%H:%M} to {end:%H:%M}?").format(
			long_date=long_date(start.date()), start=start, end=end
		)
		if not dialogs.confirm_creation(self, text):
			return
		self._open_card("event", None)
		card = self.ui.tabs.currentWidget()
		assert isinstance(card, EventCard)
		card.plan(start, end)

	def _close(self, index: int) -> None:
		card = self.ui.tabs.widget(index)
		if isinstance(card, Calendar):
			# Onglet fixe (https://github.com/dascritch/machincast/issues/307) : il ne se ferme pas.
			return
		if isinstance(card, (SearchScreen, SimulationScreen, TransitionScreen, AirplayScreen, ApiScreen)):
			if isinstance(card, AirplayScreen):
				self.home.reread_airplay.disconnect(card.follow)
			if isinstance(card, (SearchScreen, SimulationScreen, TransitionScreen)):
				card.shut_down()
			self.tab_manager.remove_tab(index)
			card.deleteLater()
			return
		if isinstance(card, List):
			# Une liste à la demande est gardée : rouverte, elle retrouve son filtre et son tri.
			card.shut_down()
			self.tab_manager.remove_tab(index)
			return
		assert isinstance(card, Card), card
		if card.can_close():
			self._remove(card)

	def _remove(self, card: Card, *, remembered: bool = True) -> None:
		"""Ferme l'onglet de la fiche, sans rien lui demander ; celle d'un élément supprimé n'est pas à rouvrir."""
		self.tab_manager.remove_tab(self.ui.tabs.indexOf(card), remembered=remembered)
		card.shut_down()
		card.deleteLater()

	def _act(self, list_: List, key: str, items: list[int]) -> None:
		"""Une action sur la sélection d'une liste (https://github.com/dascritch/machincast/issues/114)."""
		action = groups.action(list_.source.category, key)
		make = {"activer": self._enable}.get(key, self._make)
		self._announce(list_, action.title, partial(make, action, items))

	def _announce(self, list_: List, title: str, make: Callable[[], str | None]) -> None:
		"""Fait l'action de ce titre : la liste se relit, sans plus rien de sélectionné, et la barre d'état annonce ce qui a
		changé. Une action abandonnée, qui rend None, ne change rien."""
		try:
			announces = make()
		except Unreachable as error:
			log.error(_("{title}: impossible: {error}").format(title=title, error=error))
			self.ui.state_bar.showMessage(_("{title}: impossible: {error}").format(title=title, error=error))
			return
		if announces is None:
			return
		self.ui.state_bar.showMessage(announces)
		list_.table.clearSelection()
		list_.refresh()

	def _make(self, action: groups.Action, items: list[int]) -> str | None:
		"""Le choix des banques s'il en faut, la confirmation, puis l'action, d'un bloc, et son annonce ; None si
		le choix est abandonné, ou la confirmation refusée."""
		banks: list[int] = []
		match action.choice:
			case "toutes":
				banks = self.ports.actions.choose(self, "bank", ADDITION_TO_BANKS)
			case "leurs":
				among = self.ports.actions.groups.groups.banks_of(items)
				banks = self.ports.actions.choose(self, "bank", BANK_REMOVAL, among)
		if (action.choice != "") and (banks == []):
			return None
		names = self.ports.actions.groups.groups.bank_names(banks)
		if not dialogs.confirm_action(self, action.title, action.question(len(items), names), action.button):
			return None
		assert action.run is not None
		return action.run(self.ports.actions.groups, items, banks)

	def _enable(self, action: groups.Action, sounds: list[int]) -> str | None:
		"""« Activer maintenant » (https://github.com/dascritch/machincast/issues/962) : la diffusion d'un sonore qui
		devait commencer plus tard commence aussitôt, sauf s'il est laissé en attente de sa date, et alors programmé."""
		now = self.clock.now()
		later = self.ports.actions.groups.states.later_among(sounds, now)
		confirm = partial(dialogs.confirm_action, self, action.title, action.question(len(sounds), []), action.button)
		waiting = dialogs.left_waiting(self, later, confirm)
		if waiting is None:
			return None
		announcement, reenabled = groups.enable(self.ports.actions.groups, sounds, waiting, now)
		self.checker.recheck(reenabled, self.silence_threshold)
		return announcement

	def _offer_undoing(self, list_: List, menu: QMenu, sound: int, name: str) -> None:
		"""Au clic droit sur un sonore qu'« Activer maintenant » a activé, ou laissé en attente, « Annuler l'activation »
		(https://github.com/dascritch/machincast/issues/962)."""
		enabling = self.ports.actions.groups.enablings.enabling(sound)
		if enabling is None:
			return
		undo = partial(self._undo_enabling, sound, name, enabling)
		menu.addAction(dialogs.UNDO_ENABLING).triggered.connect(
			lambda: self._announce(list_, dialogs.UNDO_ENABLING, undo)
		)

	def _undo_enabling(self, sound: int, name: str, enabling: Enabling) -> str | None:
		"""Le sonore, ou tous ceux activés avec lui, retrouvent l'état et la date de début qu'ils avaient."""
		undone = dialogs.ask_undoing(self, sound, name, enabling.instant, enabling.sounds)
		if undone == []:
			return None
		return counted(
			"{count} enabling undone.", "{count} enablings undone.", self.ports.actions.groups.enablings.undo(undone)
		)

	def _add_files(self, list_: List, paths: list[Path]) -> None:
		"""Les fichiers entrent en base à l'état aperçu, puis l'indexeur les vérifie, en tâche de fond."""
		if paths == []:
			return
		# Le service de diffusion, sous son propre compte, doit pouvoir les lire ; jamais dans un répertoire
		# personnel (https://github.com/dascritch/machincast/issues/381).
		screening = service_access.screen(self, paths)
		paths = screening.accepted
		if paths == []:
			self.ui.state_bar.showMessage(screening.text())
			return
		try:
			adding = add_files(self.ports.actions.groups.sounds, paths)
		except Unreachable as error:
			log.error(_("addition of files impossible: {error}").format(error=error))
			self.ui.state_bar.showMessage(_("Addition impossible: {error}").format(error=error))
			return
		self.ui.state_bar.showMessage(" ".join([adding.text(), *screening.messages]))
		list_.refresh()
		self.checker.check(adding.added_list)

	def offer_to_launching(self) -> None:
		"""Une fois la fenêtre montrée : les nouveautés d'une version publiée, si elles n'ont pas encore été montrées
		(https://github.com/dascritch/machincast/issues/208), puis le fil musical garanti (spec § 8.10) ; la prise en main
		d'une installation neuve est celle de Machin prepare (https://github.com/dascritch/machincast/issues/372)."""
		self._show_news()
		self._guarantee_background_programming()

	def _guarantee_background_programming(self) -> None:
		"""Sans fil musical en base, en crée un, permanent et vide, et le dit (spec § 8.10)."""
		try:
			created = guarantee(self.ports.actions.background)
		except Unreachable as error:
			log.error(_("check of the background programming impossible: {error}").format(error=error))
			return
		if created is None:
			return
		text = _(
			"No background programming: “{created}” is created, permanent and without element; its "
			"list is filled in its card."
		).format(created=created)
		log.warning(text)
		self.ui.state_bar.showMessage(text)

	def _maintain_database(self) -> None:
		"""Machin maintenance-db dans un terminal, une fois confirmée, avec l'emplacement de sa sauvegarde, au choix
		(https://github.com/dascritch/machincast/issues/127)."""
		backups = dialogs.confirm_maintenance(self, control.maintenance_backups(self.configuration))
		if backups is None:
			self.statusBar().showMessage(control.ABANDONED_MAINTENANCE)
			return
		self.statusBar().showMessage(control.launch_maintenance(self.configuration, backups))

	def _export_database(self) -> None:
		"""Machin backup-db dans le répertoire des sauvegardes de la configuration, sans terminal ; l'entrée est inactive
		jusqu'à sa fin, que la barre d'état annonce (https://github.com/dascritch/machincast/issues/347)."""
		self.export.setEnabled(False)
		directory = control.maintenance_backups(self.configuration)
		self.statusBar().showMessage(self.exporting.start(self.configuration, directory))

	def _export_parameters(self) -> None:
		"""Copie le machincast.toml dans le répertoire des sauvegardes, et dit où dans la barre d'état
		(https://github.com/dascritch/machincast/issues/853)."""
		directory = control.maintenance_backups(self.configuration)
		self.statusBar().showMessage(parameters_export.run(self.configuration, directory))

	def _exported_database(self, text: str) -> None:
		self.export.setEnabled(True)
		self.statusBar().showMessage(text)

	def _show_indexing_status(self) -> None:
		"""Une seule fenêtre de statut : la rouvrir la ramène au premier plan."""
		if self.status_window is None:
			self.status_window = indexing_status.StatusWindow(self.ports.windows.indexing_status, self)
			secondary_windows.fit(self.status_window, self)
		self.status_window.open_()

	def _index(self, *, full_audit: bool) -> bool:
		"""Lance Machin indexer dans son propre processus, avec sa fenêtre ; le menu ne propose plus ce mode, ni la
		maintenance de la base, tant qu'il tourne. L'autre mode reste proposé
		(https://github.com/dascritch/machincast/issues/401). Vrai s'il est lancé."""
		command = [*self.indexing_command, "--window"]
		if full_audit:
			command.append("--full-audit")
		number = indexer.launch_detached(command)
		if number is None:
			log.error(_("indexing impossible to launch: {list}").format(list=" ".join(command)))
			self.ui.state_bar.showMessage(_("Indexing impossible: Machin indexer could not be launched."))
			return False
		self.launched_indexings[full_audit] = number
		self.indexings[full_audit].setEnabled(False)
		self.database_maintenance.setEnabled(False)
		title = TITLES[full_audit]
		self.ui.state_bar.showMessage(
			_("{title} {launched}, in its own window.").format(title=title, launched=LAUNCHED[full_audit])
		)
		self._indexing_tracking.start()
		return True

	def _follow_indexing(self) -> None:
		def follow_full_audit(*, full_audit: bool, number: int) -> None:
			if indexer.active_process(number):
				return
			del self.launched_indexings[full_audit]
			self.indexings[full_audit].setEnabled(True)
			self.ui.state_bar.showMessage(
				_("{title} {finished}; F5 refreshes the tabs and shows its changes.").format(
					title=TITLES[full_audit], finished=FINISHED[full_audit]
				)
			)

		for full_audit, number in list(self.launched_indexings.items()):
			follow_full_audit(full_audit=full_audit, number=number)
		if self.launched_indexings == {}:
			self._indexing_tracking.stop()
			self.database_maintenance.setEnabled(True)

	def _finished_check(self, text: str) -> None:
		"""La liste, ou la fiche, montrée se relit, sauf une fiche en cours de modification. Un sonore devenu actif peut
		passer à l'antenne : Machin player relit la grille (https://github.com/dascritch/machincast/issues/1146)."""
		self.ui.state_bar.showMessage(text)
		self.broadcast.modified_grid()
		opened = self.ui.tabs.currentWidget()
		if (isinstance(opened, List)) or ((isinstance(opened, Card)) and (not opened.modified)):
			opened.refresh()

	def _opened_tab(self, index: int) -> None:
		"""L'onglet qui passe au premier plan se relit, s'il n'est pas en cours d'édition
		(https://github.com/dascritch/machincast/issues/241) : une liste, les incidents, le calendrier, la recherche,
		les enchaînements, l'airplay, celui de l'onglet Antenne, et une fiche qui n'est pas modifiée, sans rien demander. Une fiche
		modifiée reste telle quelle ; celle d'un élément effacé de la base se ferme. Sans la base, tout reste tel quel."""
		if self.lost_database.known:
			return
		opened = self.ui.tabs.widget(index)
		self._check_empty_screens()
		# Dans le journal, que l'achèvement d'un rapport de crash reprend
		# (https://github.com/dascritch/machincast/issues/413).
		if index >= 0:
			log.info(_("tab shown: {title}").format(title=self.tab_manager.full_title(index)))
		if isinstance(opened, (List, IncidentScreen, Calendar, SearchScreen, TransitionScreen, AirplayScreen)):
			opened.refresh()
		if opened is self.home:
			self.home.refresh_airplay()
		if (not isinstance(opened, Card)) or (opened.modified) or (opened is self._fetched_just):
			return
		title = opened.title()
		if opened.refresh() is Refreshed.ERASED:
			self._remove(opened)
			self.ui.state_bar.showMessage(
				_("Card closed, its element is no longer in the database: “{title}”.").format(title=title)
			)

	def _ask_preferences(self, kind: preferences.Kind) -> None:
		"""Les paramètres du service, le service installé, demandent d'abord le mot de passe d'un administrateur, par
		polkit : sans lui, la fenêtre s'ouvre en consultation (https://github.com/dascritch/machincast/issues/603). Les
		préférences de l'interface, ou un poste sans le service, s'ouvrent aussitôt."""
		self.broadcast.reread_service()
		if (kind != preferences.SERVICE) or (not self.broadcast.service.installed):
			self._preferences(kind)
			return
		self.administrator.ask()

	def _preferences(self, kind: preferences.Kind = preferences.SERVICE, *, read_only: bool = False) -> None:
		"""Les préférences réglées s'enregistrent dans le fichier de configuration, puis valent pour les fiches
		ouvertes ensuite ; un fichier qui ne s'écrit pas les laisse inchangées, et la barre d'état le dit. Un seuil de
		silence changé relance l'audit complet (https://github.com/dascritch/machincast/issues/401). kind : la fenêtre
		des préférences de l'interface, ou celle des paramètres du service ; des paramètres du service changés
		redémarrent la diffusion, et reviennent si elle ne redémarre pas
		(https://github.com/dascritch/machincast/issues/389)."""
		assert self.configuration is not None
		audio = self.audio
		shown_list = preferences.Settings(
			preferences.crossfades(),
			audio.device,
			audio.preview,
			self.silence_threshold,
			self.clipping,
			self.icon,
			preferences.retention(),
			self.dead_air,
			output=audio.output,
			table_rows=preferences.table_rows(),
			daily=self.daily,
			backup_directory=control.maintenance_backups(self.configuration),
			notes=installation_notes.settings(self.configuration).notes,
			team_link=installation_notes.settings(self.configuration).team_link,
			intranet=preferences.intranet(self.configuration),
			plugins=preferences.plugins_enabled(self.configuration),
			inputs=audio.inputs,
			capture_buffers=audio.capture_buffers,
			blank_cards=preferences.blank_cards(),
			first_day=preferences.grid(self.configuration).first_day,
			day_start=preferences.grid(self.configuration).day_start,
			next_countdown=self.home.next_countdown,
			language=preferences.service_language(self.configuration),
			autostart=autostart.enabled(),
			single_instance=installation_notes.settings(self.configuration).single_instance,
		)
		# Les plugins proposés, dans les paramètres du service (https://github.com/dascritch/machincast/issues/587).
		offered: list[plugins_page.Offered] = []
		if kind == preferences.SERVICE:
			offered = self._offered_plugins()
		# L'état du service, lu à l'ouverture : en marche, la carte de l'antenne ne se choisit pas
		# (https://github.com/dascritch/machincast/issues/339).
		self.broadcast.reread_service()
		settings = dialogs.set_preferences(
			self,
			shown_list,
			audio.output,
			self.broadcast.service,
			kind,
			configuration=self.configuration,
			reservation=self.input_reservation,
			offered=offered,
			read_only=read_only,
			api_offered=self.api_offered,
			sound_ports=self.sound_ports,
		)
		if settings is None:
			return
		try:
			former = self.configuration.read_text(encoding="utf-8")
			preferences.write(self.configuration, settings)
		except OSError as error:
			self.statusBar().showMessage(
				_("Preferences not saved in {configuration}: {error}").format(
					configuration=self.configuration, error=error
				)
			)
			return
		changed = preferences.service_changed(shown_list, settings)
		saved = self.apply_preferences(settings, for_player=changed)
		text = saved
		installed = plugins_page.newly_enabled(offered, shown_list.plugins, settings.plugins)
		if installed != []:
			# Les plugins activés s'installent, leurs tables créées après une sauvegarde : la barre d'état dira la fin.
			text = self.plugin_installer.start(
				installed, self.configuration, control.maintenance_backups(self.configuration)
			)
		if preferences.inputs_changed(shown_list, settings):
			text = " ".join([text, *self._input_feeds(settings.inputs)]).strip()
		if hidden_nodes(audio) != hidden_nodes(self.audio):
			self._reserve_cards()
		if preferences.intranet_changed(shown_list, settings, plugins_page.loaded_by("Machin_webserver", offered)):
			# Le serveur intranet prend ses réglages (https://github.com/dascritch/machincast/issues/538).
			chosen = settings.intranet
			self.intranet_switch.apply(enabled=chosen.enabled, addresses=reachable_at(chosen.address, chosen.port))
		if not changed:
			self.statusBar().showMessage(text)
			return
		if self.plugin_installer.running():
			# Machin player refuse un plugin dont les tables ne sont pas encore créées.
			self.statusBar().showMessage(text)
			self.plugin_installer.finished.connect(
				lambda said: self._broadcast_takes(former, shown_list, saved, f"{said}. "),
				Qt.ConnectionType.SingleShotConnection,
			)
			return
		self._broadcast_takes(former, shown_list, text)

	def _broadcast_takes(self, former: str, previous: preferences.Settings, text: str, said: str = "") -> None:
		"""Les plugins de l'interface, puis la diffusion, prennent les paramètres du service enregistrés, et la barre d'état
		le dit, après said ; text, si rien ne redémarre la diffusion."""
		self.follow_plugins()
		if self.broadcast.take_settings(former, previous):
			text = RESTARTING_FOR_SETTINGS
		self.statusBar().showMessage(f"{said}{text}")

	def _input_feeds(self, inputs: Sequence[AudioInput]) -> list[str]:
		"""Chaque entrée nouvelle a son feed et son stream, une entrée renommée renomme son feed
		(https://github.com/dascritch/machincast/issues/623) ; ce que la barre d'état en dira."""
		try:
			said = input_feeds.synchronise(self.ports.actions.input_feeds, inputs)
		except Unreachable as error:
			return [_("Feeds of the audio inputs not saved: {error}").format(error=error)]
		self.broadcast.modified_grid()
		return said

	def _reserve_cards(self) -> None:
		"""Le service installé, la carte de l'antenne et les entrées audio enregistrées se réservent aussitôt à son
		PipeWire, et celles qu'il n'a plus reviennent à la session ; la barre d'état dira ce qu'il en est
		(https://github.com/dascritch/machincast/issues/622, https://github.com/dascritch/machincast/issues/1103). Sans
		service, elles restent dans la session."""
		assert self.configuration is not None
		self.broadcast.reread_service()
		if self.broadcast.service.installed:
			self.input_reservation.start()

	def _feeds_offered(self) -> bool:
		"""Un plugin active les feeds, ou un feed existe déjà : une base qui ne répond pas les offre."""
		return ("feeds" in self.offered) or (read_or(True, self.ports.tabs.presence.feeds, _("feeds")))

	def _api_offered(self) -> bool:
		"""Un plugin active l'API, l'intranet est déjà allumé ou un compte existe : une base qui ne répond pas l'offre."""
		return (
			("api" in self.offered)
			or (self._intranet_on())
			or (read_or(True, self.ports.tabs.presence.accounts, _("accounts")))
		)

	def _intranet_on(self) -> bool:
		return (self.configuration is not None) and (preferences.intranet(self.configuration).enabled)

	def _add_list(self, source: Source, title: str) -> None:
		"""La liste d'un genre d'élément, dans son onglet, ou sans onglet tant qu'on ne la demande pas."""
		list_ = self.ports.tabs.create_list(source)
		list_.opened.connect(self._open)
		list_.requested_creation.connect(lambda category: self._open_card(category, None))
		list_.requested_first.connect(self._create_first)
		list_.requested_duplication.connect(self._duplicate)
		list_.requested_preview.connect(self._preview)
		list_.opened_menu.connect(self._offer_plugin_entries)
		item_menus: dict[str, Callable[[QMenu, int, str], None]] = {
			# https://github.com/dascritch/machincast/issues/323
			"feed": self.broadcast.feed_menu,
			# https://github.com/dascritch/machincast/issues/670
			"event": self._next_broadcast_menu,
			# https://github.com/dascritch/machincast/issues/962
			"sound": partial(self._offer_undoing, list_),
		}
		list_.item_menu = item_menus.get(source.category)
		if source.category == "event":
			list_.item_menu_column = Column.NEXT_BROADCAST
		list_.requested_action.connect(lambda key, items, list_=list_: self._act(list_, key, items))
		list_.requested_addition.connect(lambda list_=list_: self._add_files(list_, dialogs.choose_files(self)))
		list_.dropped_files.connect(lambda paths, list_=list_: self._add_files(list_, paths))
		self.tab_manager.lists.append(list_)
		self.tab_manager.titles[list_] = title
		self.tab_manager.keys[list_] = source.category
		if source.category not in ON_DEMAND:
			self.tab_manager.add_fixed(list_, title)
			return
		# Sans onglet jusqu'à ce qu'on la demande, elle appartient à la fenêtre, cachée : elle ne lui survit pas
		# (https://github.com/dascritch/machincast/issues/262).
		list_.setParent(self)
		list_.hide()

	def _tabs(self) -> list[tuple[str, Source]]:
		"""Les listes de la fenêtre, sans celle des feeds quand elle n'est pas offerte."""
		return [(title, source) for title, source in TABS if (source.category != "feed") or (self.feeds_offered)]

	def _plugins_configuration(self) -> Configuration | None:
		"""La configuration, pour les plugins ; None si elle ne se lit pas."""
		if self.configuration is None:
			return None
		try:
			return load(self.configuration)
		except InvalidConfiguration:
			return None

	def _offered_plugins(self) -> list[plugins_page.Offered]:
		configuration = self._plugins_configuration()
		if configuration is None:
			return []
		return plugins_page.offered(configuration)

	def _fill_plugins_menu(self) -> None:
		if not lost.alive(self.plugins_menu, "Plugins"):
			return
		configuration = self._plugins_configuration()
		if configuration is None:
			self.plugins_menu.clear()
			self.plugins_menu.addAction(plugins_page.NONE_ENABLED).setEnabled(False)
			return
		plugins_page.fill_menu(self.plugins_menu, configuration, self.open_plugin)

	def open_plugin(self, plugin: plugins_page.Offered) -> None:
		"""La fenêtre du plugin : son nom, sa version, sa description, ses réglages et l'onglet qu'il offre."""
		opened = plugins_page.PluginWindow(
			plugin, self, self._plugins_configuration(), outdated=self.broadcast.is_outdated()
		)
		if plugin.name == "crossfades":
			opened.offer_tab(_("Open the Transitions tab"), self._open_transitions)
		if plugin.name == "public_title":
			opened.offer_settings(public_title.SoundsFormat(self.ports.windows.public_format, opened))
		opened.exec()

	def follow_plugins(self) -> None:
		"""Les plugins de l'interface suivent la configuration enregistrée, sans attendre qu'elle redémarre
		(https://github.com/dascritch/machincast/issues/1138)."""
		configuration = self._plugins_configuration()
		if configuration is not None:
			plugins.follow(configuration, plugins_page.INTERFACE)

	def _change_default_crossfades(self, crossfades: Crossfades) -> None:
		"""Les durées par défaut des crossfades changent sans le mot de passe d'un administrateur ni redémarrage de la
		diffusion (https://github.com/dascritch/machincast/issues/1006) ; OSError si la configuration ne s'écrit pas."""
		assert self.configuration is not None
		preferences.write_default_crossfades(self.configuration, crossfades)
		preferences.define(crossfades)
		self.broadcast.tell_default_crossfades()

	def apply_preferences(self, settings: preferences.Settings, *, for_player: bool = False) -> str:
		"""Les réglages valent dans l'interface ; ce qu'en dit la barre d'état, et que Machin player en prendra à son
		prochain démarrage s'il y en a pour lui (for_player)."""
		assert self.configuration is not None
		audio = self.audio
		preferences.define(settings.crossfades)
		self.broadcast.tell_default_crossfades()
		preferences.define_retention(settings.retention)
		self._show_team_link()
		preferences.define_table_rows(settings.table_rows)
		preferences.define_blank_cards(settings.blank_cards)
		# Le premier jour de la semaine (https://github.com/dascritch/machincast/issues/762) et le début d'un jour
		# (https://github.com/dascritch/machincast/issues/787) valent aussitôt dans le calendrier.
		week.configure(settings.first_day)
		week.configure_day(settings.day_start)
		self.calendar.realign()
		self.daily = settings.daily
		new_threshold = settings.silence_threshold != self.silence_threshold
		self.silence_threshold = settings.silence_threshold
		self.dead_air = settings.dead_air
		self.clipping = settings.clipping
		self.home.show_clipping(poster=self.clipping)
		self.home.next_countdown = settings.next_countdown
		icon = ""
		if settings.icon != self.icon:
			icon = self._change_icon(settings.icon)
		if settings.autostart != autostart.enabled():
			icon += self._change_autostart(start=settings.autostart)
		output = (settings.output) or (audio.output)
		self.audio = dataclasses.replace(
			audio, output=output, device=settings.on_air, preview=settings.preview, inputs=settings.inputs
		)
		if self.preview is not None:
			# La pré-écoute repart des nouveaux périphériques à sa prochaine ouverture.
			self.preview.close()
			self.preview.deleteLater()
			self.preview = None
		self.audio_changed.emit(self.audio)
		self._flag_on_air()
		self._follow_preview()
		self.home.change_on_air(self.audio)
		audit = ""
		if new_threshold:
			audit = f" {self._audit_new_threshold()}"
		saved = SETTINGS_SAVED
		if for_player:
			saved = SETTINGS_SAVED_FOR_PLAYER
		return saved.format(configuration=self.configuration, icon=icon) + audit

	def _audit_new_threshold(self) -> str:
		"""Les silences mesurés au seuil précédent ne valent plus : l'audit complet est relancé, avec la configuration
		qui vient d'être enregistrée ; un audit complet lancé d'ici, encore en cours, garde l'ancien seuil
		(https://github.com/dascritch/machincast/issues/401). Ce que la barre d'état en dit."""
		if True in self.launched_indexings:
			return _(
				"Silence threshold changed: the ongoing full audit keeps the former threshold, launch “{title}” again "
				"at its end."
			).format(title=TITLES[True])
		if self._index(full_audit=True):
			return _("Silence threshold changed: full audit launched, in its own window.")
		return _("Silence threshold changed: full audit impossible, Machin indexer could not be launched.")

	def show_status(self) -> None:
		"""Le statut coloré de la diffusion, sur l'onglet Antenne, et le titre de la fenêtre, selon le service et l'état
		de la diffusion (https://github.com/dascritch/machincast/issues/495)."""
		installed = self.broadcast.service.installed
		broadcasting = self.home.state.state == "playing"
		self.home.ui.state_frame.setStyleSheet(broadcast_status.style(installed=installed, broadcasting=broadcasting))
		self._show_monitor()
		indicator = broadcast_status.NOT_BROADCASTING
		# Un blanc à l'antenne garde le témoin de couleur : la diffusion tourne, sans rien à jouer.
		if self.home.state.state in broadcast_status.ON_AIR_STATES:
			indicator = INCOMPLETE_SERVICE
			if installed:
				indicator = INSTALLED_SERVICE
		self.setWindowTitle(broadcast_status.window_title(indicator, self.station))
		# Le même témoin sur la colonne « Antenne » (https://github.com/dascritch/machincast/issues/793).
		self.home.mark_on_air(indicator)

	def _flag_on_air(self) -> None:
		"""Sans périphérique d'antenne, sur une vraie sortie, Machin player refuse de diffuser : la barre d'état le
		dit."""
		self.to_fill_in_on_air.setVisible(self.audio.to_fill_in_on_air())

	def _screen_saver_changed(self) -> None:
		"""La veille de la session ferme le port de monitoring de l'antenne ; son retour le rouvre
		(https://github.com/dascritch/machincast/issues/346)."""
		if self.screen_saver.asleep:
			self.home.monitor.pause()
		else:
			self.home.monitor.resume()

	def _open(self, category: str, identifier: int, _name: str) -> None:
		self.requested_detail.emit(category, identifier)
		self._open_card(category, identifier)


def _upcoming(action: QAction, tickets: str) -> None:
	"""Une infobulle ne porte pas de lien : elle nomme le ticket par son numéro, sans « # »."""
	action.setEnabled(False)
	action.setToolTip(_("Upcoming: {tickets} on GitHub").format(tickets=tickets))


def _titles(titles: list[str]) -> str:
	title_list = []
	for title in titles:
		title_list.append(_("“{title}”").format(title=title))
	return ", ".join(title_list)

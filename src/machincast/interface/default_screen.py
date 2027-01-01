"""Écran par défaut de Machin_interface (https://github.com/dascritch/machincast/issues/23, spec § 8.1).

En un coup d'œil : l'heure, le texte public du sonore en cours entre guillemets, l'état du binaire lecture, l'événement
à l'antenne et ses heures, le sonore en cours et le temps qui lui reste, le prochain sonore, chacun avec son événement,
sa séquence, sa banque et son horaire sur une ligne, puis un seul tableau des sonores, dans l'ordre du temps : les 5
prochains, le plus lointain en haut (https://github.com/dascritch/machincast/issues/228), ceux à l'antenne, et les 10
derniers passés de l'airplay (https://github.com/dascritch/machincast/issues/144,
https://github.com/dascritch/machincast/issues/617). Les boutons de chaque sonore, et un double-clic dans le tableau,
demandent la fiche du sonore, de l'événement, de la séquence ou de la banque (ouverte). Le sonore
en cours, le prochain et les sonores à venir viennent de la socket d'état du binaire lecture (StateClient). L'airplay se
lit en base à l'ouverture, puis à chaque changement de sonore annoncé par la socket : jamais en boucle. La disposition
est dessinée dans ui/default_screen.ui (CONTRIBUTING.md).

https://github.com/dascritch/machincast/issues/793 :

- Les titres des zones « Sonore en cours » et « Prochain sonore » commencent par 🟥 quand leur sonore est en lecture,
  le prochain pendant un fondu déjà commencé, ⛶ sinon ; celui de la colonne « Antenne », par le témoin de la fenêtre
  (https://github.com/dascritch/machincast/issues/322) : ⛶ sans diffusion, 🟩 en diffusion sans le service installé,
  🟥 en diffusion avec lui.
- Tout temps restant est un cartouche, ses chiffres dans la police des décomptes (machincast.interface.cartouche) : au
  milieu de la frise d'un fichier, seul pour un stream. Le prochain sonore a le sien, le décompte avant son début,
  next_countdown secondes avant lui, ou toujours (interface.next_countdown).
- Dans le tableau des sonores, un sonore à l'antenne a ses cellules « Fin », « Durée » et « Incident » sur fond rouge,
  en blanc, et « Artiste », « Titre », « Événement », « Séquence » et « Banque » en couleurs inversées ; « Début » ne
  change pas. Un passage à l'antenne qui n'est plus le sonore en cours fait relire l'airplay toutes les
  AIRPLAY_RECHECK millisecondes, AIRPLAY_RECHECKS fois au plus : sa fin, écrite après l'annonce du sonore suivant,
  finit par y être.
"""

import logging
import math
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import cast

from PySide6.QtCore import QAbstractItemModel, QModelIndex, QPersistentModelIndex, QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import (
	QBrush,
	QCloseEvent,
	QColor,
	QPainter,
	QPalette,
	QResizeEvent,
	QStandardItem,
	QStandardItemModel,
)
from PySide6.QtWidgets import (
	QFormLayout,
	QLabel,
	QLineEdit,
	QMenu,
	QSizePolicy,
	QStyleOptionViewItem,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock
from machincast.configuration import NEXT_COUNTDOWN, Audio
from machincast.devices import input_device
from machincast.i18n import _, decimal, pgettext
from machincast.interface import (
	dialogs,
	display,
	expandable,
	forms,
	icons,
	interruption,
	kinds,
	preferences,
	transition_cues,
)
from machincast.interface.airplay import LAST_LIST
from machincast.interface.audio_inputs import InputLevel
from machincast.interface.broadcast_status import NOT_BROADCASTING, ON_AIR_STATES
from machincast.interface.buffer_gauge import BufferGauge
from machincast.interface.calendar import long_date
from machincast.interface.card_level import CardLevel, service_card
from machincast.interface.cartouche import Cartouche
from machincast.interface.columns import Columns
from machincast.interface.empty_screen import ANTENNA, EmptyScreen
from machincast.interface.monitor import Monitor, port_name
from machincast.interface.on_air_ports import OnAirPorts
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.row_hover import RowHover, banked
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.state import STOP, DisplayedSound, PlaybackState, StateClient
from machincast.interface.stream_trial import StreamTrial, trial_result
from machincast.interface.timeline import Plan, Timeline, WaveShape, plan_of
from machincast.interface.transition_cues import NO_CUE, STREAM, Cue, cue
from machincast.interface.ui.default_screen import Ui_DefaultScreen
from machincast.interface.vu_meter import VuMeter
from machincast.plugins.repository import Unreachable
from machincast.shared.colours import bank_colour, event_colour, readable_text

log = logging.getLogger(__name__)

REFRESH = 100
"""Millisecondes entre deux rafraîchissements de l'horloge et des décomptes, sur un minuteur précis : chaque seconde
se montre une fois, sans saut ni répétition (https://github.com/dascritch/machincast/issues/801)."""
"""Rafraîchissement de l'heure, en millisecondes."""
SHAPE_READING = 100
"""Millisecondes entre deux relèves des formes d'onde en cours de calcul (https://github.com/dascritch/machincast/issues/230)."""
STATES = {"playing": _("Broadcasting"), "dead_air": _("Dead air on air"), "stopped": _("Stopped")}
UPCOMING = 5
"""Les sonores à venir du tableau des sonores : le prochain, puis ceux que Machin player prévoit après lui."""
ON_AIR_AT_MOST = 5
"""Les passages en cours que lit le tableau, en plus des LAST_LIST derniers : un fondu en a deux."""
KIND = Qt.ItemDataRole.UserRole + 2
"""Rôle qui porte, sur chaque cellule du tableau des sonores, ce qu'est sa ligne : COMING, ON_AIR ou PLAYED."""
COMING = "coming"
ON_AIR = "on_air"
PLAYED = "played"
ON_AIR_RED = "#d32f2f"
ON_AIR_TEXT = "#ffffff"
"""Le fond et le texte des cellules « Début », « Fin », « Durée » et « Incident » d'un sonore à l'antenne
(https://github.com/dascritch/machincast/issues/793)."""
RED_COLUMNS = frozenset({"start", "end", "duration", "incident"})
INVERTED_COLUMNS = frozenset({"artist", "title", "event", "sequence", "bank", "public"})
"""Les colonnes d'un sonore à l'antenne en couleurs inversées : le texte du tableau en fond, son fond en texte."""
AIRPLAY_RECHECK = 2000
"""Millisecondes entre deux relectures de l'airplay, tant qu'un passage à l'antenne n'est plus le sonore en cours."""
AIRPLAY_RECHECKS = 15
"""Ces relectures, au plus, après chaque changement : le tableau ne se relit jamais en boucle."""
PLAYING_MARK = "🟥"
"""Le témoin d'un sonore en lecture ; NOT_BROADCASTING, ⛶, sinon (https://github.com/dascritch/machincast/issues/793)."""
COLLAPSED_PANELS = "accueil/encarts-replies"
"""Dans les réglages des vues du compte : les encarts de l'onglet Antenne repliés, dépliés sinon."""
UPCOMING_LINES_AT_LEAST = 2
"""Lignes du tableau des sonores, au moins, sur un écran trop petit."""
ONGOING_TRIAL = _("Stream test running…")
INPUT_HEADING = _("Input")
INPUT_TOOLTIP = _("Modulation of the audio input {device}")
NOT_HEALTHY = _("not healthy")
INCIDENT = _("yes")
"""La colonne Incident d'un passage qui en a eu un."""
"""Colonne « Incident » d'un sonore à venir dont le fichier a posé problème (spec § 4.6)."""
ITEM = Qt.ItemDataRole.UserRole
"""Rôle qui porte, sur une cellule de l'airplay, le genre et l'identifiant de l'élément qu'elle désigne."""
LOCATION = Qt.ItemDataRole.UserRole + 1
"""Rôle qui porte, sur la première cellule d'une ligne de l'airplay ou des sonores à venir, l'emplacement du sonore et
s'il est un stream (https://github.com/dascritch/machincast/issues/344)."""
LIT_LIGHT = (
	"QLabel {{ background: {tint}; color: {text}; border-radius: 3px; font-weight: bold; font-size: {size}pt; }}"
)
OFF_LIGHT = "QLabel {{ font-size: {size}pt; }}"
"""Les voyants « Blanc », « Saturation » et « Muet » de l'antenne : allumés, pleins de leur teinte, leur texte en noir
ou en blanc, le plus lisible sur elle ; éteints, sans fond, leur texte de la couleur de ceux de l'écran
(https://github.com/dascritch/machincast/issues/978)."""
LIGHT_SCALE = 0.8
"""La taille du texte d'un voyant, par rapport à celle de l'écran."""


def light_style(style: str, tint: str, points: float) -> str:
	"""LIT_LIGHT ou OFF_LIGHT, pour un voyant de cette teinte, sur un écran à cette taille de police."""
	return style.format(tint=tint, text=readable_text(tint), size=round(points * LIGHT_SCALE, 1))


PREVIEW_NEXT = _("Listen to the next sound on the pre-listen output, never on air")
"""L'infobulle du bouton « Pré-écoute » du prochain sonore, celle de ecran_par_defaut.ui."""


def _as_seen(state: PlaybackState) -> tuple[DisplayedSound | None, DisplayedSound | None, tuple[DisplayedSound, ...]]:
	"""Le sonore en cours, le suivant et les à venir tels que l'onglet Antenne les montre : pendant un crossfade, le
	sortant encore audible à gauche, l'entrant, qui joue déjà, à droite, et le suivant de l'entrant en tête des à venir
	(https://github.com/dascritch/machincast/issues/955)."""
	if state.outgoing is None:
		return state.ongoing, state.next_, state.upcoming
	upcoming = state.upcoming
	if state.next_ is not None:
		upcoming = (state.next_, *upcoming)
	return state.outgoing, state.ongoing, upcoming


class DefaultScreen(QWidget):
	requested_listening = Signal()
	unavailable_action = Signal(str)
	"""Le VU-mètre est indisponible pour une raison qui demande une action : la barre d'état l'annonce, une fois
	(https://github.com/dascritch/machincast/issues/497)."""
	"""Double clic sur le VU-mètre de l'antenne, disponible : l'écouter en pré-écoute
	(https://github.com/dascritch/machincast/issues/24)."""
	reread_airplay = Signal()
	"""L'airplay de l'onglet Antenne a été relu : un nouveau sonore, ou un rafraîchissement."""
	opened = Signal(str, int, str)
	"""Fiche demandée : genre, identifiant et nom de l'élément."""
	requested_first = Signal(str, str)
	"""Bouton de l'invitation d'une antenne sans événement cliqué : genre de l'élément à créer, et son préréglage
	(https://github.com/dascritch/machincast/issues/882)."""
	requested_preview = Signal(int)
	"""« Pré-écoute… » choisi au clic droit sur une ligne de l'airplay : son sonore
	(https://github.com/dascritch/machincast/issues/226)."""
	requested_skip = Signal()
	"""« Sauter à ce sonore », au clic droit sur le prochain sonore (https://github.com/dascritch/machincast/issues/257)."""
	requested_advance = Signal(int, str)
	"""« Avancer … », au clic droit sur le prochain sonore : l'identifiant et le nom de l'événement suivant annoncé."""
	requested_interruption = Signal(str)
	"""Une interruption du menu « Diffusion », au clic droit sur le prochain sonore : « sequence » ou « evenement »
	(https://github.com/dascritch/machincast/issues/323)."""
	requested_fallback = Signal(object)
	"""« Couper » « par un secours », au clic droit sur le prochain sonore : le secours choisi (interruption.Secours)."""
	requested_insertion = Signal(str, int, str)
	"""« Insérer après ce sonore », au clic droit : le genre (« sequence » ou « bank »), l'identifiant et le nom
	(https://github.com/dascritch/machincast/issues/530)."""
	requested_transition = Signal(object, object)
	"""« ⌤ crossfade » : le sortant et l'entrant (transition_cues.Cue) à essayer dans l'onglet Enchaînements
	(https://github.com/dascritch/machincast/issues/1288)."""
	modified_grid = Signal()
	"""Une entrée d'un plugin du sous-menu « Couper » a changé la grille (https://github.com/dascritch/machincast/issues/473)."""
	announced = Signal(str)
	"""Ce qu'une entrée d'un plugin du sous-menu « Couper » écrit dans la barre d'état."""
	AIRPLAY_COLUMNS = (
		("start", _("Start")),
		("end", _("End")),
		("duration", _("Duration")),
		("artist", _("Artist")),
		("title", _("Title")),
		("event", _("Event")),
		("sequence", _("Sequence")),
		("bank", _("Bank")),
		("public", _("Broadcast public name")),
		("incident", _("Incident")),
	)

	def __init__(
		self,
		ports: OnAirPorts,
		state_socket: Path,
		clock: Clock,
		parent: QWidget | None = None,
		audio: Audio | None = None,
		*,
		sound_ports: SoundPorts,
	) -> None:
		"""audio : la sortie et le périphérique de l'antenne, dont le VU-mètre lit le port de monitoring
		(https://github.com/dascritch/machincast/issues/24) ; sans elle, il est indisponible."""
		super().__init__(parent)
		self.ports = ports
		self.clock = clock
		self.ui = Ui_DefaultScreen()
		self.ui.setupUi(self)
		# Un seul tableau, dans l'ordre du temps : les sonores à venir, ceux à l'antenne, puis les derniers passés
		# (https://github.com/dascritch/machincast/issues/617). Il ne se trie pas.
		self.sounds_model = QStandardItemModel(0, len(self.AIRPLAY_COLUMNS), self)
		titles = []
		for _key, title in self.AIRPLAY_COLUMNS:
			titles.append(title)
		self.sounds_model.setHorizontalHeaderLabels(titles)
		table = self.ui.sounds_table
		table.setModel(self.sounds_model)
		table.setSortingEnabled(False)
		table.setItemDelegate(EventStripe(table))
		self.sounds_columns = Columns(table, "accueil-sonores")
		table.activated.connect(self._open_cell)
		self.sounds_columns.line_menu = lambda position: self.sounds_menu(self.ui.sounds_table.indexAt(position))
		line = table.verticalHeader().defaultSectionSize()
		header = table.horizontalHeader().sizeHint().height() + 2 * table.frameWidth()
		table.setMinimumHeight(header + UPCOMING_LINES_AT_LEAST * line)
		table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Ignored)
		screen_layout = self.layout()
		assert isinstance(screen_layout, QVBoxLayout)
		screen_layout.setStretchFactor(self.ui.sounds_frame, 1)
		# L'encart se replie d'un clic sur son titre ; replié, il le reste pour le compte
		# (https://github.com/dascritch/machincast/issues/244).
		expandable.make_expandable(self.ui.sounds_frame, COLLAPSED_PANELS, expanded=True)
		self.kinds = kinds.Kinds()
		"""Les genres que la base justifie de montrer (show_kinds)."""
		self.empty = EmptyScreen(ANTENNA, self)
		"""L'invitation d'une antenne sans événement, posée sur tout l'onglet (https://github.com/dascritch/machincast/issues/882)."""
		self.empty.setAutoFillBackground(True)
		self.empty.requested.connect(self.requested_first)
		self.empty.setVisible(False)
		self._coming: tuple[DisplayedSound, ...] = ()
		"""Les sonores à venir, du prochain au plus lointain, que publie Machin player."""
		self._plays: list[DisplayedPlay] = []
		"""Les derniers passages de l'airplay, du plus récent au plus ancien, ceux en cours compris."""
		self._ongoing: DisplayedSound | None = None
		self._next: DisplayedSound | None = None
		self._tested_stream: int | None = None
		"""Le stream dont le flux est testé, ou l'a été : son résultat reste tant qu'il est le prochain sonore."""
		ui = self.ui
		self.state: PlaybackState = STOP
		"""Le dernier état reçu de Machin player."""
		self._state_at = clock.now()
		"""Quand il a été reçu, à l'horloge de l'interface (https://github.com/dascritch/machincast/issues/801)."""
		self.next_countdown: int | None = NEXT_COUNTDOWN
		"""Secondes avant le début du prochain sonore où son décompte se montre ; None : toujours
		(interface.next_countdown, https://github.com/dascritch/machincast/issues/793)."""
		self.on_air_mark = NOT_BROADCASTING
		"""Le témoin de la colonne « Antenne », celui du titre de la fenêtre (https://github.com/dascritch/machincast/issues/322)."""
		self._titles = {
			"ongoing": ui.ongoing_frame.title(),
			"next": ui.next_frame.title(),
			"on_air": ui.on_air_column.title(),
		}
		"""Les titres des zones, sans leur témoin."""
		self.ongoing_cartouche = _set_cartouche(ui.ongoing_cartouche_place)
		self.next_cartouche = _set_cartouche(ui.next_cartouche_place)
		self._rechecks = 0
		self._recheck = QTimer(self)
		self._recheck.setSingleShot(True)
		self._recheck.setInterval(AIRPLAY_RECHECK)
		self._recheck.timeout.connect(self._recheck_airplay)
		# Chaque bouton « Fiche… » porte l'icône du genre qu'il ouvre (https://github.com/dascritch/machincast/issues/215).
		for category, buttons in (
			("sound", (ui.open_ongoing_sound, ui.open_next_sound)),
			("event", (ui.open_ongoing_event, ui.open_next_event)),
			("sequence", (ui.open_ongoing_sequence, ui.open_next_sequence)),
			("bank", (ui.open_ongoing_bank, ui.open_next_bank)),
		):
			for button in buttons:
				button.setIcon(icons.icon(category))
		ui.open_ongoing_sound.clicked.connect(lambda: self._open_sound(self._ongoing))
		ui.open_next_sound.clicked.connect(lambda: self._open_sound(self._next))
		ui.open_ongoing_event.clicked.connect(lambda: self._open_event(self._ongoing))
		ui.open_next_event.clicked.connect(lambda: self._open_event(self._next))
		ui.open_ongoing_sequence.clicked.connect(lambda: self._open_sequence(self._ongoing))
		ui.open_next_sequence.clicked.connect(lambda: self._open_sequence(self._next))
		ui.open_ongoing_bank.clicked.connect(lambda: self._open_bank(self._ongoing))
		ui.open_next_bank.clicked.connect(lambda: self._open_bank(self._next))
		self._known_play: datetime | None = None
		"""Début du sonore en cours que l'airplay affiché connaît : il n'est relu que si un autre est annoncé."""
		self._known_state: str | None = None
		"""L'état de Machin player que l'airplay affiché connaît : il est relu à l'arrêt et au démarrage du service
		(https://github.com/dascritch/machincast/issues/674) ; None avant le premier état reçu, que la lecture de
		l'ouverture précède."""
		# Les frises des deux sonores (https://github.com/dascritch/machincast/issues/230) : elles se regardent, sans
		# déplacer de lecture.
		self.ongoing_timeline = _set_timeline(ui.ongoing_timeline_place)
		self.next_timeline = _set_timeline(ui.next_timeline_place)
		# Le VU-mètre de l'entrée audio du sonore en cours, à la place de la mémoire tampon d'un stream, et du prochain
		# sonore (https://github.com/dascritch/machincast/issues/625).
		self.input_levels: dict[str, InputLevel] = {}
		self._input_headings: dict[str, QLabel] = {}
		for which, form, anchor in (
			("ongoing", ui.ongoing_form, ui.ongoing_buffer),
			("next", ui.next_form, ui.next_location),
		):
			heading = QLabel(INPUT_HEADING, self)
			heading.setObjectName(f"{which}_input_heading")
			level = InputLevel(audio, "", self, level_port=sound_ports.levels)
			level.setObjectName(f"{which}_input_level")
			# PySide6 type getWidgetPosition comme un objet : un couple (ligne, rôle).
			position = cast(tuple[int, QFormLayout.ItemRole], form.getWidgetPosition(anchor))
			form.insertRow(position[0] + 1, heading, level)
			heading.hide()
			level.hide()
			self.input_levels[which] = level
			self._input_headings[which] = heading
		forms.align(self)
		# Écouter le prochain sonore, et tester le flux d'un stream (https://github.com/dascritch/machincast/issues/223).
		ui.preview_next.setIcon(icons.icon("preview"))
		ui.preview_next.clicked.connect(self._preview_next)
		# Au double-clic seulement : un clic de trop n'ouvre pas la pré-écoute (https://github.com/dascritch/machincast/issues/732).
		self.next_timeline.double_clicked.connect(self._preview_next)
		ui.crossfade.setText(transition_cues.TRY)
		ui.crossfade.clicked.connect(self._try_transition)
		self.offer_transitions(offered=False)
		self.wave_port = sound_ports.waves
		self.stream_trial = StreamTrial(self, stream_port=sound_ports.streams)
		self.stream_trial.finished.connect(self._finished_stream_trial)
		ui.test_next_stream.clicked.connect(self._test_next_stream)
		self._shapes: dict[tuple[int, str], WaveShape] = {}
		"""Les formes d'onde, par sonore et fichier : celle du prochain sonore sert encore quand il passe à
		l'antenne."""
		self._plans: dict[tuple[int, int | None], Plan | None] = {}
		"""Les plans lus en base, par sonore et banque."""
		self.ongoing_progress = 0
		"""La part jouée du sonore en cours, en pour cent, que montre sa barre de progression ou sa frise."""
		self._shape_reading = QTimer(self)
		self._shape_reading.setInterval(SHAPE_READING)
		self._shape_reading.timeout.connect(self._read_off_shapes)
		# L'heure dans la police des horloges (https://github.com/dascritch/machincast/issues/732).
		self.ui.hour.setFont(display.counter(self.ui.hour.font(), 1.25, bold=True))
		self._show_hour()
		self._clock = QTimer(self)
		self._clock.setTimerType(Qt.TimerType.PreciseTimer)
		self._clock.setInterval(REFRESH)
		self._clock.timeout.connect(self._show_hour)
		self._clock.start()
		self.show_state(PlaybackState("stopped"), reread=False)
		plays = self.refresh_airplay()
		if (len(plays) > 0) and (plays[0].end is None):
			self._known_play = plays[0].start
		self.state = STOP
		# Le clic droit sur le prochain sonore (https://github.com/dascritch/machincast/issues/257).
		self.ui.next_frame.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		self.ui.next_frame.customContextMenuRequested.connect(self._next_menu)
		# Le clic droit sur le sonore en cours : son emplacement (https://github.com/dascritch/machincast/issues/344).
		self.ui.ongoing_frame.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
		self.ui.ongoing_frame.customContextMenuRequested.connect(self._ongoing_menu)
		self.client = StateClient(state_socket, self)
		self.client.received_state.connect(self.show_state)
		self.client.open_connection()
		self.vu_meter = VuMeter(ui.vu_meter_place, vertical=True)
		ui.muted_light.setStyleSheet(light_style(LIT_LIGHT, "#d03030", self.font().pointSizeF()))
		ui.muted_light.hide()
		self._port_tooltip = _("Unknown monitoring port.")
		"""L'infobulle du VU-mètre disponible : le port qu'il écoute."""
		self._announced: str | None = None
		"""La dernière raison annoncée dans la barre d'état, pour ne l'annoncer qu'une fois."""
		arrangement = QVBoxLayout(ui.vu_meter_place)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.vu_meter)
		self.vu_meter.double_clicked.connect(self._listen)
		self.monitor = Monitor(audio, self, level_port=sound_ports.levels)
		self.monitor.changed.connect(self._display_on_air)
		self.card_level = CardLevel(self._watched_card, self)
		self.card_level.changed.connect(self._show_card_level)
		self.change_on_air(audio)

	def change_on_air(self, audio: Audio | None) -> None:
		"""Le VU-mètre lit le port de monitoring de cette antenne, par exemple après les préférences."""
		self.monitor.audio = audio
		for level in self.input_levels.values():
			level.monitor.audio = audio
		tooltip = _("Unknown monitoring port.")
		if audio is not None:
			tooltip = _(
				"Monitoring port: {port_name}. Double-click: listen to the on-air output on the pre-listen."
			).format(port_name=port_name(audio))
		self._port_tooltip = tooltip
		self.vu_meter.setToolTip(tooltip)
		self.monitor.start()
		self.card_level.reread()

	def _watched_card(self) -> str | None:
		"""La carte dont le niveau se relit, tant que le VU-mètre écoute l'antenne."""
		if not self.monitor.active():
			return None
		return service_card(self.monitor.audio)

	def _show_card_level(self) -> None:
		"""La sourdine de la carte, que le VU-mètre ne voit pas, a son voyant ; son niveau est dans l'infobulle
		(https://github.com/dascritch/machincast/issues/1132)."""
		level = self.card_level.level
		self.ui.muted_light.setVisible((level is not None) and (level.muted))
		self._grey_out(self.monitor.unavailable, action=self.monitor.action)

	def _vu_tooltip(self) -> str:
		"""Le port que le VU-mètre écoute, et le niveau de la carte s'il n'est pas entier."""
		level = self.card_level.level
		if (level is None) or (level.volume >= 1):
			return self._port_tooltip
		lowered = _("The on-air card is set to {percent} %: the VU meter does not take it into account.").format(
			percent=round(level.volume * 100)
		)
		return f"{self._port_tooltip}\n{lowered}"

	def show_clipping(self, *, poster: bool) -> None:
		"""Le voyant « Saturation » de la colonne Antenne, affiché ou caché selon les préférences
		(https://github.com/dascritch/machincast/issues/191) ; le VU-mètre montre toujours les crêtes."""
		self.ui.clipping_light.setVisible(poster)

	def _listen(self) -> None:
		if self.monitor.unavailable is None:
			self.requested_listening.emit()

	def _display_on_air(self) -> None:
		ui, monitor = self.ui, self.monitor
		self.vu_meter.display(monitor.levels, monitor.peaks)
		self._grey_out(monitor.unavailable, action=monitor.action)
		for light, lit, tint in (
			(ui.dead_air_light, monitor.dead_air, "#e0a020"),
			(ui.clipping_light, monitor.clipping, "#d03030"),
		):
			if light.property("allume") != lit:
				light.setProperty("allume", lit)
				style = OFF_LIGHT
				if lit:
					style = LIT_LIGHT
				light.setStyleSheet(light_style(style, tint, self.font().pointSizeF()))

	def announce_unavailable(self) -> None:
		"""Annonce de nouveau la raison qui demande une action, pour la barre d'état qui vient de s'y abonner."""
		self._announced = None
		self._grey_out(self.monitor.unavailable, action=self.monitor.action)

	def _grey_out(self, unavailable: str | None, *, action: bool) -> None:
		"""Indisponible, toute la zone du VU-mètre se grise, sans le bouton dessous, la raison en infobulle, sans texte qui
		bouscule la fenêtre ; une raison qui demande une action s'annonce une fois (https://github.com/dascritch/machincast/issues/497)."""
		column = self.ui.on_air_meter
		tooltip = (unavailable) or (self._vu_tooltip())
		column.setEnabled(unavailable is None)
		if self.vu_meter.toolTip() != tooltip:
			self.vu_meter.setToolTip(tooltip)
			column.setToolTip((unavailable) or (""))
		if (action) and (unavailable is not None) and (unavailable != self._announced):
			self.unavailable_action.emit(unavailable)
		self._announced = None
		if action:
			self._announced = unavailable

	def _show_input(self, which: str, sound: DisplayedSound | None) -> None:
		"""Pour le stream d'un feed d'entrée audio, le VU-mètre de l'entrée, qui l'écoute comme celui des Paramètres du
		service ; caché, et sans écoute, pour tout autre sonore (https://github.com/dascritch/machincast/issues/625)."""
		level = self.input_levels.get(which)
		if level is None:
			return
		device = None
		if (sound is not None) and (sound.stream):
			device = input_device(sound.location)
		level.setVisible(device is not None)
		self._input_headings[which].setVisible(device is not None)
		monitor = level.monitor
		if device is None:
			if (monitor.active()) or (monitor.planned_retry()):
				monitor.halt()
			monitor.device = ""
			return
		if (monitor.device != device) or ((not monitor.active()) and (not monitor.planned_retry())):
			monitor.device = device
			level.setToolTip(INPUT_TOOLTIP.format(device=device))
			monitor.start()

	def closeEvent(self, event: QCloseEvent) -> None:
		self._clock.stop()
		self._shape_reading.stop()
		for shape in self._shapes.values():
			shape.halt()
		self.stream_trial.halt()
		self.client.shut_down()
		self.monitor.halt()
		for level in self.input_levels.values():
			level.monitor.halt()
		super().closeEvent(event)

	def _show_hour(self) -> None:
		"""L'heure seule, à la seconde ; la date du jour en infobulle (demandé avec
		https://github.com/dascritch/machincast/issues/191). Tous les dixièmes de seconde, avec le temps qui reste au
		sonore en cours et le décompte du prochain (https://github.com/dascritch/machincast/issues/801)."""
		now = self.clock.now()
		hour = display.hour(now)
		if self.ui.hour.text() != hour:
			self.ui.hour.setText(hour)
			self.ui.hour.setToolTip(long_date(now.astimezone().date()))
		self._show_marks()
		self._show_countdown()
		self._show_rest(self._ongoing)

	# ─── État du binaire lecture ───────────────────────────

	def show_state(self, state: PlaybackState, *, reread: bool = True) -> None:
		"""Montre l'état de la diffusion : sonore en cours, suivant, à venir, avancement, et ce que l'antenne dit de l'état du service."""
		self.state = state
		self._state_at = self.clock.now()
		self.ui.playback_state.setText(STATES.get(state.state, state.state))
		ongoing, next_, upcoming = _as_seen(state)
		self._ongoing, self._next = ongoing, next_
		self._show_sound("ongoing", ongoing)
		self._show_sound("next", next_)
		self._show_progress(ongoing)
		self._show_timeline(self.next_timeline, next_)
		self._forget_shapes()
		self._show_on_air(state.ongoing)
		self._show_upcoming(next_, upcoming)
		self.ui.next_healthy.setText(display.EMPTY)
		if next_ is not None:
			self.ui.next_healthy.setText(display.yes_no(value=next_.healthy, unknown=_("not tested")))
		self._offer_listened(next_)
		transition_cues.offer(self.ui.crossfade, cue(ongoing), cue(next_))
		self._show_marks()
		self._show_countdown()
		start = None
		if state.ongoing is not None:
			start = state.ongoing.start
		# Relu au début et à la fin de la lecture d'un sonore, à l'arrêt et au démarrage du service
		# (https://github.com/dascritch/machincast/issues/674), jamais en boucle.
		changed_state = (self._known_state is not None) and (state.state != self._known_state)
		if reread:
			self._known_state = state.state
		if (reread) and ((start != self._known_play) or (changed_state)):
			self._known_play = start
			self._rechecks = 0
			self.refresh_airplay()

	def _show_sound(self, which: str, sound: DisplayedSound | None) -> None:
		"""Titre, événement, séquence, banque, horaire sur une ligne et, pour un stream seulement, emplacement d'un des
		deux sonores : celui d'un fichier se copie ou s'ouvre par le clic droit
		(https://github.com/dascritch/machincast/issues/344)."""
		ui = self.ui
		fields = []
		for name in ("title", "event", "sequence", "bank", "schedule"):
			fields.append(getattr(ui, f"{which}_{name}"))
		title, event, sequence, bank, schedule = fields
		_show_location(getattr(ui, f"{which}_location"), sound)
		stream = (sound is not None) and (sound.stream)
		getattr(ui, f"{which}_location").setVisible(stream)
		getattr(ui, f"{which}_location_heading").setVisible(stream)
		if which == "ongoing":
			_show_buffer(ui.ongoing_buffer, ui.ongoing_buffer_heading, sound)
		self._show_input(which, sound)
		getattr(ui, f"open_{which}_sound").setEnabled(sound is not None)
		getattr(ui, f"open_{which}_event").setEnabled((sound is not None) and (sound.id_event is not None))
		getattr(ui, f"open_{which}_sequence").setEnabled((sound is not None) and (sound.sequence_id is not None))
		getattr(ui, f"open_{which}_bank").setEnabled((sound is not None) and (sound.id_bank is not None))
		getattr(ui, f"{which}_gain").hide()
		if sound is None:
			for field in fields:
				field.setText(display.EMPTY)
			return
		title.setText(display.artist_and_title(sound.artist, sound.title))
		event.setText((sound.shown_event) or (display.EMPTY))
		sequence.setText((sound.sequence) or (display.EMPTY))
		bank.setText((sound.bank) or (display.EMPTY))
		schedule.setText(_schedule(sound))
		self._show_gain(getattr(ui, f"{which}_gain"), sound)

	def _show_progress(self, sound: DisplayedSound | None) -> None:
		"""Le temps qui reste au sonore en cours, plutôt qu'un pourcentage, dans un cartouche : au milieu de la frise
		d'un fichier (https://github.com/dascritch/machincast/issues/230), seul pour un stream, qui n'a pas de frise
		(https://github.com/dascritch/machincast/issues/793)."""
		stream = (sound is not None) and (sound.stream)
		self.ui.ongoing_cartouche_place.setVisible(stream)
		self._show_rest(sound)
		self._show_timeline(self.ongoing_timeline, sound)

	def _show_gain(self, gain: QLabel, sound: DisplayedSound) -> None:
		"""Le gain appliqué au fichier, si le plugin de normalisation du niveau en range un non nul : « Gain +2,3 dB »,
		en dB signé, aligné à droite de la ligne d'horaire, sous les boutons à icônes
		(https://github.com/dascritch/machincast/issues/941)."""
		text = ""
		plan = self._plan(sound)
		if (plan is not None) and (plan.gain):
			text = _("Gain {gain} dB").format(gain=decimal(f"{plan.gain:+.1f}"))
		gain.setText(text)
		gain.setVisible(text != "")

	def _show_rest(self, sound: DisplayedSound | None) -> None:
		"""Le temps qui reste : en diffusion, la position du dernier état de Machin player, avancée du temps passé
		depuis à l'horloge de l'interface. Ses états, publiés à peu près chaque seconde, ne font que la recaler : aucune
		seconde ne saute (https://github.com/dascritch/machincast/issues/801)."""
		live = sound
		if (sound is not None) and (sound.position is not None) and (self._broadcasting()):
			elapsed = max(0.0, (self.clock.now() - self._state_at).total_seconds())
			live = replace(sound, position=sound.position + elapsed)
		text, value = _progress(live)
		self.ongoing_progress = value
		self.ongoing_cartouche.show_text(text)
		legend = ""
		if (sound is not None) and (not sound.stream):
			legend = text
		self.ongoing_timeline.show_legend(legend)

	# ─── Témoins et décompte (https://github.com/dascritch/machincast/issues/793) ───

	def mark_on_air(self, mark: str) -> None:
		"""Le témoin de la colonne « Antenne » : celui du titre de la fenêtre, ⛶, 🟩 ou 🟥."""
		self.on_air_mark = mark
		self._show_marks()

	def _broadcasting(self) -> bool:
		return self.state.state in ON_AIR_STATES

	def _next_started(self) -> bool:
		"""Le prochain sonore a commencé, en fondu sous le sonore en cours."""
		next_ = self._next
		return (next_ is not None) and (next_.start is not None) and (next_.start <= self.clock.now())

	def _show_marks(self) -> None:
		ui = self.ui
		ongoing = NOT_BROADCASTING
		if (self._broadcasting()) and (self._ongoing is not None):
			ongoing = PLAYING_MARK
		next_mark = NOT_BROADCASTING
		if (self._broadcasting()) and (self._next_started()):
			next_mark = PLAYING_MARK
		for frame, mark, which in (
			(ui.ongoing_frame, ongoing, "ongoing"),
			(ui.next_frame, next_mark, "next"),
			(ui.on_air_column, self.on_air_mark, "on_air"),
		):
			title = f"{mark} {self._titles[which]}"
			if frame.title() != title:
				frame.setTitle(title)

	def countdown(self) -> str:
		"""« début dans 0:08 » : le décompte avant le début du prochain sonore, en diffusion, quand il reste au plus
		next_countdown secondes, ou toujours ; vide sinon."""
		next_ = self._next
		if (not self._broadcasting()) or (next_ is None) or (next_.start is None):
			return ""
		rest = math.ceil((next_.start - self.clock.now()).total_seconds())
		if rest <= 0:
			return ""
		if (self.next_countdown is not None) and (rest > self.next_countdown):
			return ""
		return _("starts in {duration}").format(duration=display.duration(rest))

	def _show_countdown(self) -> None:
		"""Au milieu de la frise d'un fichier, seul pour un stream."""
		text = self.countdown()
		next_ = self._next
		file = (next_ is not None) and (not next_.stream) and (next_.location is not None)
		legend, alone = "", text
		if file:
			legend, alone = text, ""
		self.next_timeline.show_legend(legend)
		self.next_cartouche.show_text(alone)
		self.ui.next_cartouche_place.setVisible(alone != "")

	# ─── Frises (https://github.com/dascritch/machincast/issues/230) ───

	def _show_timeline(self, timeline: Timeline, sound: DisplayedSound | None) -> None:
		"""La frise d'un fichier : son plan tel que la diffusion le joue, sa forme d'onde, et pour le sonore en cours,
		la tête de lecture, la position jouée comptée depuis le début détecté d'un sonore rogné. Rien pour un stream."""
		file = (sound is not None) and (not sound.stream) and (sound.location is not None)
		place = timeline.parentWidget()
		assert place is not None
		place.setVisible(file)
		if (sound is None) or (not file):
			timeline.display(None, None)
			timeline.show_shape(None)
			timeline.show_sliders({})
			return
		plan = self._plan(sound)
		duration, sliders = sound.duration, {}
		if plan is not None:
			duration, sliders = plan.duration, plan.sliders()
		if (timeline.plan is not plan) or (timeline.duration != duration):
			timeline.display(plan, duration)
		shape = self._shape(sound)
		if timeline.shape is not shape:
			timeline.show_shape(shape)
		timeline.show_sliders(sliders)
		timeline.show_tone(bank_colour((sound.bank) or (""), timeline=True))
		# Le sonore entrant d'un crossfade, à droite, a sa tête de lecture dès qu'il joue
		# (https://github.com/dascritch/machincast/issues/955) ; un sonore annoncé n'a pas de position.
		head = sound.position
		# La position se compte depuis le début de la lecture, qui suit les silences et la position du fade-in.
		if (head is not None) and (plan is not None):
			head += plan.part()[0]
		timeline.put_head(head)
		timeline.emphasize_head(emphasis=timeline is self.next_timeline)

	def _plan(self, sound: DisplayedSound) -> Plan | None:
		"""Lu en base une fois par sonore et par banque ; une base injoignable laisse la frise sans plan."""
		key = (sound.sound, sound.id_bank)
		if key not in self._plans:
			try:
				stored = self.ports.on_air.stored_plan(sound.sound, sound.id_bank)
			except Unreachable as error:
				log.error(_("unreadable plan of sound {sound}: {error}").format(sound=sound.sound, error=error))
				return None
			self._plans[key] = None
			if stored is not None:
				self._plans[key] = plan_of(stored, preferences.crossfades())
		return self._plans[key]

	def _shape(self, sound: DisplayedSound) -> WaveShape:
		"""Calculée en tâche de fond une seule fois par sonore et fichier."""
		key = (sound.sound, str(sound.location))
		shape = self._shapes.get(key)
		if shape is None:
			shape = WaveShape(Path(str(sound.location)), sound.duration, cache=preferences.waveform_cache())
			self._shapes[key] = shape
			self._shape_reading.start()
			self._start_next_shape()
		return shape

	def _start_next_shape(self) -> None:
		"""Les décodages se font l'un après l'autre, dans l'ordre où les frises les demandent : deux à l'ouverture, en
		même temps, gelaient l'interface (https://github.com/dascritch/machincast/issues/943)."""
		waiting = []
		for shape in self._shapes.values():
			if (shape.started) and (not shape.finished):
				return
			if not shape.started:
				waiting.append(shape)
		if waiting:
			waiting[0].start(self.wave_port)

	def _forget_shapes(self) -> None:
		"""Seules restent les formes et les plans des deux sonores montrés ; un calcul en cours d'un autre s'arrête."""
		kept_list = set()
		for timeline in (self.ongoing_timeline, self.next_timeline):
			kept_list.add(timeline.shape)
		for file, shape in list(self._shapes.items()):
			if shape not in kept_list:
				shape.halt()
				del self._shapes[file]
		plans = set()
		for sound in (self._ongoing, self._next):
			if sound is not None:
				plans.add((sound.sound, sound.id_bank))
		key_list = []
		for key in self._plans:
			if key not in plans:
				key_list.append(key)
		for forgotten in key_list:
			del self._plans[forgotten]

	def _read_off_shapes(self) -> None:
		for shape in self._shapes.values():
			if shape.read_off():
				for timeline in (self.ongoing_timeline, self.next_timeline):
					if timeline.shape is shape:
						timeline.update()
		self._start_next_shape()
		every_one = True
		for shape in self._shapes.values():
			if not (shape.finished):
				every_one = False
				break
		if every_one:
			self._shape_reading.stop()

	def _show_on_air(self, sound: DisplayedSound | None) -> None:
		"""Le texte public entre guillemets, et l'événement à l'antenne avec ses heures."""
		ui = self.ui
		ui.public_text.setText(display.EMPTY)
		ui.on_air_event.setText(display.EMPTY)
		if sound is None:
			return
		if sound.public_text:
			ui.public_text.setText(_("“{text}”").format(text=sound.public_text))
		if sound.event is not None:
			ui.on_air_event.setText(f"{sound.shown_event}, {_event_hours(sound)}")

	def _open_sound(self, sound: DisplayedSound | None) -> None:
		if sound is not None:
			self.opened.emit("sound", sound.sound, display.artist_and_title(sound.artist, sound.title))

	def _open_event(self, sound: DisplayedSound | None) -> None:
		if (sound is not None) and (sound.id_event is not None):
			self.opened.emit("event", sound.id_event, str(sound.event))

	def _open_sequence(self, sound: DisplayedSound | None) -> None:
		if (sound is not None) and (sound.sequence_id is not None):
			self.opened.emit("sequence", sound.sequence_id, str(sound.sequence))

	def _open_bank(self, sound: DisplayedSound | None) -> None:
		if (sound is not None) and (sound.id_bank is not None):
			self.opened.emit("bank", sound.id_bank, str(sound.bank))

	def show_kinds(self, shown: kinds.Kinds) -> None:
		"""Les genres que la base justifie : les autres n'ont ni colonne, ni ligne pour le sonore en cours et le suivant,
		ni entrée dans les menus de l'antenne (https://github.com/dascritch/machincast/issues/898)."""
		self.kinds = shown
		self.sounds_columns.absent(shown.missing([key for key, _title in self.AIRPLAY_COLUMNS]))
		for form in (self.ui.ongoing_form, self.ui.next_form):
			for row, kind in enumerate(("event", "sequence", "bank")):
				form.setRowVisible(row, getattr(shown, kind))

	def show_empty(self, *, empty: bool) -> None:
		"""Sans aucun événement, l'invitation prend tout l'onglet, et ce qu'elle cache n'a plus le focus
		(https://github.com/dascritch/machincast/issues/882)."""
		self.empty.setVisible(empty)
		self.empty.raise_()
		for child in self.findChildren(QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly):
			child.setEnabled(not empty)
		# Un VU-mètre indisponible reste grisé (https://github.com/dascritch/machincast/issues/1023).
		self.ui.on_air_meter.setEnabled(self.monitor.unavailable is None)
		self.empty.setEnabled(True)

	def content_enabled(self) -> bool:
		"""L'écran par défaut se montre, au lieu de l'invitation."""
		return self.ui.sounds_frame.isEnabled()

	def resizeEvent(self, event: QResizeEvent) -> None:
		super().resizeEvent(event)
		self.empty.setGeometry(self.rect())

	def _open_cell(self, index: QModelIndex) -> None:
		"""Un double-clic sur une cellule qui désigne un élément demande sa fiche ; ailleurs, il ne fait rien."""
		item = index.data(ITEM)
		if item is not None:
			category, identifier, name = item
			self.opened.emit(category, identifier, name)

	def sounds_menu(self, index: QModelIndex) -> QMenu | None:
		"""Le menu du clic droit sur une ligne du tableau des sonores : « Pré-écoute… » de son sonore, puis son
		emplacement ; aucun hors d'une ligne, ou pour un sonore supprimé depuis sans emplacement
		(https://github.com/dascritch/machincast/issues/226, https://github.com/dascritch/machincast/issues/617)."""
		return line_menu(
			self,
			self.sounds_model,
			index,
			self.requested_preview.emit,
			lambda menu: self._offer_transition_of_line(menu, index.row()),
		)

	# ─── Essayer un enchaînement (https://github.com/dascritch/machincast/issues/1288) ───

	def offer_transitions(self, *, offered: bool) -> None:
		"""« ⌤ crossfade » ne se montre qu'avec l'onglet Enchaînements, celui d'un plugin."""
		self.transitions = offered
		self.ui.crossfade.setVisible(offered)

	def _try_transition(self) -> None:
		"""Le sonore en cours, et le prochain."""
		self.requested_transition.emit(cue(self._ongoing), cue(self._next))

	def _offer_transition_of_line(self, menu: QMenu, row: int) -> None:
		"""Le sonore d'une ligne entre ; celui de la ligne d'en dessous, joué juste avant lui, sort."""
		if not self.transitions:
			return
		outgoing, incoming = line_cue(self.sounds_model, row + 1), line_cue(self.sounds_model, row)
		entry = menu.addAction(transition_cues.TRY)
		entry.triggered.connect(lambda _ticked=False: self.requested_transition.emit(outgoing, incoming))
		transition_cues.offer(entry, outgoing, incoming)
		menu.setToolTipsVisible(True)

	def next_menu(self) -> QMenu:
		"""Le menu du clic droit sur le prochain sonore : sa pré-écoute, y sauter aussitôt, et avancer l'événement
		suivant que Machin player annonce (https://github.com/dascritch/machincast/issues/257). Une entrée inactive dit
		pourquoi dans son infobulle."""
		menu = QMenu(self)
		menu.setToolTipsVisible(True)
		entries = interruption.offer_to_next(self.state)
		skip = menu.addAction(icons.icon("skip"), entries["sound"].text)
		skip.triggered.connect(lambda _ticked=False: self.requested_skip.emit())
		following = self.state.following_event
		advances = menu.addAction(icons.icon("skip"), entries["advance"].text)
		if following is not None:
			advances.triggered.connect(
				lambda _ticked=False, following=following: self.requested_advance.emit(following.id, following.name)
			)
		# Les sous-menus du menu « Diffusion » (https://github.com/dascritch/machincast/issues/530), avant l'avance.
		self._on_air_entries(menu)
		menu.addAction(advances)
		for action, entry in ((skip, entries["sound"]), (advances, entries["advance"])):
			action.setEnabled(entry.proposal.active)
			action.setToolTip(entry.proposal.tooltip)
		if self._next is not None:
			display.offer_preview(menu, self._next.sound, self.requested_preview.emit)
			display.offer_location(menu, self._next.location, stream=self._next.stream, open_folder=_open_folder)
		return menu

	def ongoing_menu(self) -> QMenu | None:
		"""Le menu du clic droit sur le sonore en cours : revenir au début du sonore ou de l'événement à l'antenne,
		comme le menu « Diffusion » (https://github.com/dascritch/machincast/issues/366) ; puis, après un trait, copier
		son emplacement, ouvrir son dossier, s'il est connu (https://github.com/dascritch/machincast/issues/344). Aucun
		sans sonore en cours."""
		sound = self._ongoing
		if sound is None:
			return None
		menu = QMenu(self)
		menu.setToolTipsVisible(True)
		self._on_air_entries(menu)
		# Un trait sépare l'emplacement, s'il est connu.
		display.offer_location(menu, sound.location, stream=sound.stream, open_folder=_open_folder)
		return menu

	def _on_air_entries(self, menu: QMenu) -> interruption.OnAirMenu:
		"""Les sous-menus « Recommencer », « Sauter », « Insérer après ce sonore » et « Couper », comme ceux du menu
		« Diffusion » (https://github.com/dascritch/machincast/issues/530)."""
		on_air = interruption.OnAirMenu(
			menu,
			self.ports.insertions,
			self.ports.ask_plugins,
			interruption.Requests(
				self.requested_interruption.emit,
				self.requested_fallback.emit,
				self.requested_insertion.emit,
				self.modified_grid.emit,
				self.announced.emit,
				self.requested_preview.emit,
			),
			menu,
		)
		on_air.kinds = self.kinds
		on_air.offer(self.state, interruption.read_fallback(self.ports.cuts))
		return on_air

	def _ongoing_menu(self, position: QPoint) -> None:
		menu = self.ongoing_menu()
		if menu is None:
			return
		menu.exec(self.ui.ongoing_frame.mapToGlobal(position))
		menu.deleteLater()

	def _next_menu(self, position: QPoint) -> None:
		menu = self.next_menu()
		menu.exec(self.ui.next_frame.mapToGlobal(position))
		menu.deleteLater()

	# ─── Écouter le prochain sonore ────────────────────────

	def _offer_listened(self, next_: DisplayedSound | None) -> None:
		"""La pré-écoute, s'il y a un prochain sonore ; le test du flux, pour un stream. Un autre prochain sonore
		efface le résultat du test précédent."""
		ui = self.ui
		display.set_preview(ui.preview_next, active=next_ is not None, tooltip=PREVIEW_NEXT)
		# Une entrée audio ne se teste pas comme un flux : son VU-mètre la montre
		# (https://github.com/dascritch/machincast/issues/625).
		stream = (next_ is not None) and (next_.stream) and (input_device(next_.location) is None)
		ui.test_next_stream.setVisible(stream)
		ui.test_next_stream.setEnabled((stream) and (not self.stream_trial.ongoing()))
		if next_ is None:
			sound = None
		else:
			sound = next_.sound
		if sound != self._tested_stream:
			self._tested_stream = None
			ui.next_stream.clear()
		ui.next_stream.setVisible(ui.next_stream.text() != "")

	def follow_preview(self) -> None:
		"""Le bouton « Pré-écoute » du prochain sonore suit la pré-écoute, désactivée sur la sortie factice
		(https://github.com/dascritch/machincast/issues/339)."""
		self._offer_listened(self._next)

	def _preview_next(self) -> None:
		if (self._next is not None) and (not display.disabled_preview()):
			self.requested_preview.emit(self._next.sound)

	def _test_next_stream(self) -> None:
		next_ = self._next
		if (next_ is None) or (next_.location is None):
			return
		self._tested_stream = next_.sound
		self.ui.test_next_stream.setEnabled(False)
		self.ui.next_stream.setText(ONGOING_TRIAL)
		self.ui.next_stream.setVisible(True)
		self.stream_trial.launch(next_.location)

	def _finished_stream_trial(self, answers: bool, detail: str) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		if self._tested_stream is not None:
			self.ui.next_stream.setText(trial_result(answers=answers, detail=detail))
		self._offer_listened(self._next)

	# ─── Sonores à venir ───────────────────────────────────

	def _show_upcoming(self, next_: DisplayedSound | None, sounds: tuple[DisplayedSound, ...]) -> None:
		"""Les 5 prochains sonores, le prochain annoncé compris, en tête du tableau des sonores."""
		coming = list(sounds)
		if next_ is not None:
			coming.insert(0, next_)
		self._coming = tuple(coming[:UPCOMING])
		self._fill_sounds()

	# ─── Airplay ───────────────────────────────────────────

	def refresh_airplay(self) -> list[DisplayedPlay]:
		"""Relit les derniers passages de l'airplay, ceux en cours et les LAST_LIST précédents
		(https://github.com/dascritch/machincast/issues/244), jamais d'avant le dernier lancement de Machin player
		(https://github.com/dascritch/machincast/issues/674) ; une base injoignable laisse le tableau tel qu'il était.
		reread_airplay le dit, pour l'onglet Airplay."""
		try:
			plays = self.ports.on_air.latest_plays(LAST_LIST + ON_AIR_AT_MOST)
		except Unreachable as error:
			log.error(_("unreadable airplay: {error}").format(error=error))
			return []
		self._plays = plays
		self._fill_sounds()
		self.reread_airplay.emit()
		self._plan_recheck()
		return plays

	def stale_plays(self) -> bool:
		"""Un passage à l'antenne n'est pas le sonore en cours : un fondu qui finit, ou une fin pas encore lue
		(https://github.com/dascritch/machincast/issues/793)."""
		ongoing = None
		if (self._broadcasting()) and (self._ongoing is not None):
			ongoing = self._ongoing.start
		return any((play.end is None) and (not _same_start(play.start, ongoing)) for play in self._plays)

	def _plan_recheck(self) -> None:
		if (self.stale_plays()) and (self._rechecks < AIRPLAY_RECHECKS):
			self._recheck.start()
			return
		self._recheck.stop()

	def _recheck_airplay(self) -> None:
		self._rechecks += 1
		self.refresh_airplay()

	# ─── Le tableau des sonores ────────────────────────────

	def _fill_sounds(self) -> None:
		"""Dans l'ordre du temps, le plus vieux en bas : les sonores à venir, le plus lointain en haut, ceux à
		l'antenne, entourés de rouge, puis les LAST_LIST derniers passés, du plus récent au plus ancien
		(https://github.com/dascritch/machincast/issues/617)."""
		self.sounds_model.setRowCount(0)
		for sound in reversed(self._coming):
			self._add_row(_upcoming_cells(sound), _upcoming_items(sound), (sound.location, sound.stream), COMING)
		past = 0
		for play in self._plays:
			if play.end is None:
				self._add_row(play_cells(play), play_items(play), play_location(play), ON_AIR)
			else:
				if past < LAST_LIST:
					past += 1
					self._add_row(play_cells(play), play_items(play), play_location(play), PLAYED)

	def _add_row(
		self, texts: list[str], items: dict[int, tuple[str, int, str]], location: tuple[str | None, bool], kind: str
	) -> None:
		cells = []
		palette = self.ui.sounds_table.palette()
		for (key, _title), text in zip(self.AIRPLAY_COLUMNS, texts, strict=True):
			cell = QStandardItem(text)
			cell.setData(kind, KIND)
			if kind == ON_AIR:
				_on_air_colours(cell, key, palette)
			cells.append(cell)
		for column, item in items.items():
			cells[column].setData(item, ITEM)
		cells[0].setData(location, LOCATION)
		banked(cells[BANK_COLUMN], texts[BANK_COLUMN])
		self.sounds_model.appendRow(cells)


EVENT_COLUMN, BANK_COLUMN = 5, 7
"""Les colonnes de l'événement et de la banque, dans les tableaux d'airplay (AIRPLAY_COLUMNS)."""
STRIPE = 4
"""La largeur, en pixels, du trait de la couleur d'un événement dans sa cellule
(https://github.com/dascritch/machincast/issues/635)."""


def stripe_colour(index: QModelIndex | QPersistentModelIndex) -> str | None:
	"""La couleur « #rrggbb » qu'un plugin donne à l'événement de la cellule, s'il en est un ; None sinon."""
	if index.column() != EVENT_COLUMN:
		return None
	item = index.data(ITEM)
	if (item is None) or (item[0] != "event"):
		return None
	return event_colour(int(item[1]), None)


class EventStripe(RowHover):
	"""La couleur d'un événement, par un trait épais à gauche, à l'intérieur de sa cellule, le texte décalé d'autant
	(https://github.com/dascritch/machincast/issues/635)."""

	def colour(self, index: QModelIndex | QPersistentModelIndex) -> str | None:
		return (stripe_colour(index)) or (super().colour(index))

	def paint(
		self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
	) -> None:
		"""La cellule, puis, pour un événement coloré, son trait."""
		colour = stripe_colour(index)
		if colour is None:
			super().paint(painter, option, index)
			return
		shifted = QStyleOptionViewItem(option)
		shifted.rect = QRect(option.rect).adjusted(STRIPE + 2, 0, 0, 0)
		super().paint(painter, shifted, index)
		rect = QRect(option.rect)
		painter.fillRect(QRect(rect.left() + 1, rect.top() + 2, STRIPE, rect.height() - 4), QColor(colour))


def _show_buffer(bar: BufferGauge, heading: QLabel, sound: DisplayedSound | None) -> None:
	"""Sous l'adresse du stream d'un feed en cours, le remplissage de sa mémoire tampon, « 1,2 s sur 2 s »
	(https://github.com/dascritch/machincast/issues/351, machincast.interface.buffer_gauge) ; caché pour tout autre
	sonore."""
	level, target = None, None
	if sound is not None:
		level, target = sound.buffer_level, sound.buffer_target
	heading.setVisible(bar.show_level(level, target))


def _open_folder(folder: Path) -> None:
	"""Par le module, pour que les scénarios remplacent le gestionnaire de fichiers."""
	dialogs.open_folder(folder)


def play_location(play: DisplayedPlay) -> tuple[str | None, bool]:
	"""L'emplacement d'un passage de l'airplay, et s'il est l'adresse d'un stream."""
	if play.location is None:
		return None, False
	return play.location, display.is_stream_location(play.location)


def line_items(model: QAbstractItemModel, row: int) -> dict[str, int]:
	"""Les éléments que désignent les cellules d'une ligne, par genre."""
	items = [model.index(row, column).data(ITEM) for column in range(model.columnCount())]
	return {category: int(identifier) for category, identifier, _name in filter(None, items)}


def line_cue(model: QAbstractItemModel, row: int) -> Cue:
	"""Le sonore d'une ligne, et la banque dont il sort."""
	items = line_items(model, row)
	if "sound" not in items:
		return NO_CUE
	_location, stream = model.index(row, 0).data(LOCATION)
	return Cue(items["sound"], items.get("bank"), STREAM * stream)


def _nothing(_menu: QMenu) -> None:
	"""Rien de plus à offrir."""


def line_menu(
	parent: QWidget,
	model: QAbstractItemModel,
	index: QModelIndex,
	ask_preview: Callable[[int], None],
	offer: Callable[[QMenu], None] = _nothing,
) -> QMenu | None:
	"""Le menu du clic droit sur une ligne de l'airplay ou des sonores à venir : « Pré-écoute… » de son sonore, ce qu'offre
	l'onglet (offer), puis son emplacement (https://github.com/dascritch/machincast/issues/344) ; aucun hors d'une ligne, ni pour une ligne
	sans sonore en base ni emplacement."""
	if not index.isValid():
		return None
	sound = line_items(model, index.row()).get("sound")
	location, stream = (model.index(index.row(), 0).data(LOCATION)) or ((None, False))
	if (sound is None) and (location is None):
		return None
	menu = QMenu(parent)
	if sound is not None:
		display.offer_preview(menu, sound, ask_preview)
	offer(menu)
	display.offer_location(menu, location, stream=stream, open_folder=_open_folder)
	return menu


def _show_location(field: QLineEdit, sound: DisplayedSound | None) -> None:
	"""Chemin du fichier ou adresse du stream, dans un champ en lecture seule : un long chemin ne pousse pas la mise
	en page, sa fin (le nom du fichier) reste visible, et l'infobulle le donne en entier."""
	location = None
	if sound is not None:
		location = (sound.location) or (pgettext("masculine", "unknown"))
	field.setText((location) or (display.EMPTY))
	field.setToolTip((location) or (""))


def play_cells(play: DisplayedPlay, *, dated: bool = False) -> list[str]:
	"""Les cellules du tableau des passages : début, fin, durée, artiste, titre, événement, séquence, banque, nom public diffusé et incident.
	dated : le début et la fin en ISO 8601, date et heure, pour les archives de l'onglet Airplay
	(https://github.com/dascritch/machincast/issues/629)."""
	shown = display.hour
	if dated:
		shown = display.dated_hour
	end = _("ongoing")
	duration = ""
	if play.end is not None:
		end = shown(play.end)
		duration = display.duration(play.duration)
	incident = ""
	if play.without_incident is False:
		incident = INCIDENT
	return [
		shown(play.start),
		end,
		duration,
		(play.artist) or (""),
		(play.title) or (""),
		(play.event) or (""),
		(play.sequence) or (""),
		(play.bank) or (""),
		(play.public_text) or (""),
		incident,
	]


def play_items(play: DisplayedPlay) -> dict[int, tuple[str, int, str]]:
	"""Les cellules qui désignent un élément, par colonne : artiste et titre le sonore, puis événement, séquence et
	banque ; un élément supprimé depuis n'en désigne plus."""
	items: dict[int, tuple[str, int, str]] = {}
	if play.id_sound is not None:
		title = (play.title) or (display.artist_and_title(play.artist, play.title))
		items[3] = items[4] = ("sound", play.id_sound, title)
	for column, category, identifier, name in (
		(5, "event", play.id_event, play.event),
		(6, "sequence", play.sequence_id, play.sequence),
		(7, "bank", play.id_bank, play.bank),
	):
		if identifier is not None:
			items[column] = (category, identifier, str(name))
	return items


def _upcoming_cells(sound: DisplayedSound) -> list[str]:
	"""Les colonnes de l'airplay, pour un sonore à venir : son début et sa fin estimés, sa durée."""
	duration = ""
	if sound.duration is not None:
		duration = display.duration(sound.duration)
	health = ""
	if sound.healthy is False:
		health = NOT_HEALTHY
	return [
		display.hour(sound.start, ""),
		display.hour(sound.estimated_end, ""),
		duration,
		(sound.artist) or (""),
		(sound.title) or (""),
		(sound.shown_event) or (""),
		(sound.sequence) or (""),
		(sound.bank) or (""),
		(sound.public_text) or (""),
		health,
	]


def _upcoming_items(sound: DisplayedSound) -> dict[int, tuple[str, int, str]]:
	"""Les cellules qui désignent un élément, par colonne, comme dans l'airplay."""
	title = (sound.title) or (display.artist_and_title(sound.artist, sound.title))
	items: dict[int, tuple[str, int, str]] = {
		3: ("sound", sound.sound, title),
		4: ("sound", sound.sound, title),
	}
	for column, category, identifier, name in (
		(5, "event", sound.id_event, sound.event),
		(6, "sequence", sound.sequence_id, sound.sequence),
		(7, "bank", sound.id_bank, sound.bank),
	):
		if identifier is not None:
			items[column] = (category, identifier, str(name))
	return items


def _schedule(sound: DisplayedSound) -> str:
	"""« 20:00:00 → 20:03:34 (3:34) » : début, fin et durée sur une ligne ; « 20:00:00, durée inconnue » sans durée.
	Un sonore qu'un événement coupera finit à la coupure : « 20:00:00 → 20:02:00 (coupé par « Journal », sur 3:34) »
	(https://github.com/dascritch/machincast/issues/169)."""
	start = display.hour(sound.start, pgettext("masculine", "unknown"))
	if sound.cut_by is not None:
		duration = _("unknown duration")
		if sound.duration is not None:
			duration = _("out of {duration}").format(duration=display.duration(sound.duration))
		return _("{start} → {hour} (cut by “{cut_by}”, {duration})").format(
			start=start, hour=display.hour(sound.estimated_end), cut_by=sound.cut_by, duration=duration
		)
	if (sound.duration is None) and (sound.estimated_end is not None):
		# Un stream finit avec son événement (https://github.com/dascritch/machincast/issues/242).
		return _("{start} → {hour} (end of the event)").format(start=start, hour=display.hour(sound.estimated_end))
	if sound.duration is None:
		return _("{start}, unknown duration").format(start=start)
	return f"{start} → {display.hour(sound.estimated_end)} ({display.duration(sound.duration)})"


def _on_air_colours(cell: QStandardItem, key: str, palette: QPalette) -> None:
	"""Les couleurs d'une cellule d'un sonore à l'antenne (https://github.com/dascritch/machincast/issues/793)."""
	if key in RED_COLUMNS:
		cell.setBackground(QBrush(QColor(ON_AIR_RED)))
		cell.setForeground(QBrush(QColor(ON_AIR_TEXT)))
	if key in INVERTED_COLUMNS:
		cell.setBackground(QBrush(palette.color(QPalette.ColorRole.Text)))
		cell.setForeground(QBrush(palette.color(QPalette.ColorRole.Base)))


def _same_start(first: datetime, second: datetime | None) -> bool:
	"""Le même début, à la seconde près : celui de l'airplay et celui de la socket d'état."""
	return (second is not None) and (abs((first - second).total_seconds()) < 1)


def _set_cartouche(place: QWidget) -> Cartouche:
	"""Un cartouche dans sa place, cachée tant qu'il n'a rien à dire."""
	shown = Cartouche(place)
	arrangement = QVBoxLayout(place)
	arrangement.setContentsMargins(0, 0, 0, 0)
	arrangement.addWidget(shown)
	place.hide()
	return shown


def _set_timeline(place: QWidget) -> Timeline:
	timeline = Timeline(place, interactive=False, locked=True)
	arrangement = QVBoxLayout(place)
	arrangement.setContentsMargins(0, 0, 0, 0)
	arrangement.addWidget(timeline)
	return timeline


def _progress(sound: DisplayedSound | None) -> tuple[str, int]:
	"""Le temps qui reste au sonore en cours, et la part jouée en pour cent : « — » sans sonore, « durée inconnue »
	sans fin estimée. Un sonore qui dépasse sa durée est à 100 %."""
	if sound is None:
		return display.EMPTY, 0
	length = _length(sound)
	if (length is None) or (sound.position is None):
		return _("unknown duration"), 0
	value = 100
	if length > 0:
		value = min(100, round(sound.position / length * 100))
	# Le temps qui reste se compte à la seconde entamée : « reste 0:01 » jusqu'à la fin, puis « reste 0:00 ».
	rest = math.ceil(max(0.0, length - sound.position))
	text = _("{duration} left").format(duration=display.duration(rest))
	if sound.cut_by is not None:
		text = _("{text} before “{cut_by}”").format(text=text, cut_by=sound.cut_by)
	return text, value


def _length(sound: DisplayedSound) -> float | None:
	"""Combien de secondes le sonore passera, de son début à sa fin estimée : sa durée, ou jusqu'à la coupure annoncée ;
	None sans fin estimée, pour un stream que rien ne coupera."""
	if (sound.start is None) or (sound.estimated_end is None):
		return None
	return (sound.estimated_end - sound.start).total_seconds()


def _event_hours(sound: DisplayedSound) -> str:
	"""« de 20:00 à 22:00 », « depuis 19:00 » pour une occurrence sans fin, « permanent » pour un fil musical."""
	start, end = sound.start_event, sound.end_event
	if start is None:
		return "permanent"
	if end is None:
		return _("since {start:%H:%M}").format(start=start)
	return _("from {start:%H:%M} to {end:%H:%M}").format(start=start, end=end)

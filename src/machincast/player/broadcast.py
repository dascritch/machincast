"""Boucle de diffusion de Machin player (https://github.com/dascritch/machincast/issues/88, spec § 5).

Assemble l'ordonnanceur (machincast.player.rundown), le moteur audio (machincast.player.engine), la vérification
des fichiers (machincast.player.files) et l'enregistrement (machincast.player.saving). La diffusion
avance par pas, à l'heure de son horloge ; à chaque pas :

1. les voies finies, ou en erreur, terminent leur passage dans l'airplay ;
2. pendant un sonore, l'ordonnanceur dit s'il faut le couper net (début d'un événement) : toutes les voies
   s'arrêtent, et le sonore de l'événement démarre aussitôt, sans fondu ;
3. quand le sonore atteint le début de son crossfade de fin (enchainement), l'ordonnanceur donne le suivant. Si les
   deux sonores se superposent (chacun son crossfade), le suivant démarre aussitôt avec sa montée ; sinon, le
   sonore en cours joue jusqu'au bout à plein volume, et le suivant attend sa fin ;
4. sans rien sur la sortie, le sonore en attente démarre, ou celui que l'ordonnanceur donne ; sinon, un blanc.

Avant de jouer un sonore, son fichier est vérifié : introuvable, il est écarté par l'ordonnanceur, et le suivant
est demandé. L'arrêt termine les passages en cours, sans incident, puis consigne l'arrêt.

Streams (https://github.com/dascritch/machincast/issues/16, spec § 4.7) :

- à la fin de son événement, le stream s'éteint pendant son crossfade de fin ; le sonore suivant se superpose s'il a
  un crossfade de début, sinon il attend la fin du fondu ;
- un flux qui s'arrête ou qui ne répond pas, avant la fin de son événement, est tombé : son passage se termine en
  incident « flux tombé », et l'ordonnanceur remplace l'événement (Ordonnanceur.suspendre). Une sonde, voie
  muette, retente la connexion tous les reconnection_delay ; dès que le flux arrive, le stream monte pendant son
  crossfade de début et les sonores de remplacement s'éteignent pendant ce temps (coupure nette sans crossfade de
  début), et l'incident « reprise du flux » donne la durée de la panne ;
- si l'événement du stream n'est plus actif, la reconnexion est abandonnée.

Blanc dans un sonore (https://github.com/dascritch/machincast/issues/122, engine.Track.blanc) : le sonore en cours qui
reste DeadAirSettings.duree sous DeadAirSettings.seuil est noté en incident « blanc dans un sonore », avec sa position
et son
niveau moyen. Avec DeadAirSettings.secours, un fichier laisse aussitôt l'antenne au sonore suivant, son passage
terminé en
incident ; un stream la laisse à son secours, comme un flux tombé, mais sa voie reste ouverte, muette, comme sonde : il
reprend l'antenne, en fondu, dès que son son revient (Voie.entendue). Sans DeadAirSettings.secours, le blanc est
seulement
noté. À ne pas confondre avec l'alerte « blanc », rien à diffuser, ni avec un silence, qui borne un fichier
(https://github.com/dascritch/machincast/issues/291).

Playlist immédiate (https://github.com/dascritch/machincast/issues/228) : après le prochain sonore, réservé au début
du sonore en cours, la diffusion prévoit les UPCOMING sonores suivants (upcoming), chacun à l'heure où il serait choisi,
en tenant compte des coupures par les événements qui commencent. Ils sont engagés : à chaque changement de sonore, si
c'est le prochain sonore qui a démarré, que la grille n'a pas changé et que la coupure du sonore en cours est celle
qui était prévue, le premier sonore à venir devient le prochain, et un nouveau est prévu au bout de la liste ; sinon,
sur un imprévu, le prochain sonore et toute la liste sont recalculés. Un sonore à venir qui n'est plus jouable à son
tour est remplacé par la décision de l'ordonnanceur, qui fait recalculer la liste.

Interruption manuelle (https://github.com/dascritch/machincast/issues/104,
https://github.com/dascritch/machincast/issues/228, interrompre) : demandée par l'interface sur la socket d'état, et
traitée au début du pas suivant. Le sonore en cours s'éteint aussitôt pendant le crossfade de fin par défaut de la
configuration, ou s'arrête net sans lui ; son passage se termine sans incident, et le suivant démarre avec le crossfade
de début par défaut, ou à plein volume : le prochain sonore pour un sonore, le premier sonore prévu après la séquence
pour une séquence (les sonores à venir qui le suivent sont gardés), le fil musical pour un événement
(Ordonnanceur.return_to_background_programming). Le log note l'info « interruption manuelle », avec ce qui est
interrompu. Sans
rien à l'antenne, hors d'une séquence pour une séquence, ou dans le fil musical pour un événement, la demande est
ignorée et signalée dans le journal du binaire.

Coupure par le secours ou par un feed (https://github.com/dascritch/machincast/issues/323, cut_by_fallback,
cut_by_feed) : demandée de même, et traitée comme une interruption de l'événement : le sonore en cours s'éteint,
une séquence en cours ne continue pas, et le remplacement de l'ordonnanceur (Ordonnanceur.cut_by) tient l'antenne
jusqu'à la fin prévue de l'événement coupé, ou, sous le fil musical, jusqu'à l'événement suivant. Le log note
l'« interruption manuelle », avec ce qui est coupé et par quoi. Sans rien à l'antenne, avec un secours inconnu,
supprimé ou qui n'est pas de priorité secours, ou un feed qu'aucun stream actif ne suit, la demande est ignorée et
signalée dans le journal du binaire. Un feed qui tombe rend l'antenne à la grille, sans reconnexion.

Expiration (https://github.com/dascritch/machincast/issues/18, machincast.player.expiry) : chaque passage qui
commence vérifie si son sonore a atteint son maximum de lectures ; tous les sonores sont vérifiés au démarrage, puis
toutes les EXPIRY_CHECK, pour les périodes de diffusion terminées.
"""

from __future__ import annotations

import dataclasses
import json
import logging
import signal
import threading
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from types import FrameType
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
	from machincast.player.outputs import Outputs

import psycopg
from psycopg.rows import TupleRow

from machincast import crash
from machincast.clock import Clock, SystemClock
from machincast.configuration import Crossfades, DeadAirSettings, Metadata
from machincast.conversion import boolean_or_none
from machincast.i18n import N_, _
from machincast.player import plugin_points, queries
from machincast.player.airplay_repository import AirplayRepository
from machincast.player.analysis import PER_STEP, Analyser, files_ahead
from machincast.player.broadcast_plan import (
	_buffer,
	_continues_sequence,
	_estimated_end,
	_following_instant,
	_following_start,
	_horizon,
	_horizon_of,
	_lender_id,
	_occurrence_end,
	_on_air_event,
	_planned_play,
	_play_item,
	_progress,
	_same_cutoff,
	_seconds,
	_without_progress,
)
from machincast.player.broadcast_text import (
	SOUNDS_ON_AIR,
	_announces,
	_dead_air_message,
	_display,
	_event_announcement,
	crash_text,
)
from machincast.player.broadcast_types import (
	PRELOAD,
	WITHOUT_DEFECTS,
	Parameters,
	Planned,
	Playback,
	Preload,
	Probe,
	Reserve,
)
from machincast.player.engine import (
	GUARD_DELAY,
	Engine,
	PlaybackTrack,
	TrackOptions,
	entry_fade,
	overlay,
)
from machincast.player.history import IN_DATABASE, History
from machincast.player.interruptions import Interruptions
from machincast.player.publication import state_message
from machincast.player.publisher import AirplayPublisherPort
from machincast.player.repositories import postgres_repositories
from machincast.player.rundown import INSERTED, Choice, Cutoff, Decision, Ongoing, Scheduler
from machincast.player.saving import Play, PlayStart
from machincast.player.schedule_repository import ScheduleRepository
from machincast.player.sound_repository import PlayParameters, SoundRepository
from machincast.player.state import (
	ADVANCE,
	CUT_BY_FALLBACK,
	CUT_BY_FEED,
	INSERT,
	MINIMAL_PUBLICATION,
	REGENERATE,
	REREAD_GRID,
	BusyStateSocket,
	Request,
	StateSocket,
	is_healthy,
)
from machincast.player.state import instant as iso
from machincast.plugins import Live
from machincast.plugins.points import Points
from machincast.randomness import Randomness, create_randomness
from machincast.shared.fades import NO_CROSSFADE
from machincast.shared.grid import Occurrence, wall_hour

log = logging.getLogger(__name__)

PAUSE = 0.05
EVENT_START, EVENT_END = N_("event start"), N_("event end")
SEQUENCE_START, SEQUENCE_END = N_("sequence start"), N_("sequence end")
"""Natures, au niveau info, des débuts et des fins à l'antenne (https://github.com/dascritch/machincast/issues/153)."""
"""Les priorités, en anglais, dans les messages du log."""
UPCOMING = 5
"""Sonores prévus après le prochain : la playlist immédiate (https://github.com/dascritch/machincast/issues/228)."""
RECONNECTION_DELAY = timedelta(seconds=5)
"""Délai entre deux tentatives de reconnexion d'un stream tombé."""
BLANK = timedelta(seconds=5)
"""Le blanc qu'une insertion demande, avant ce qui est inséré ou après (https://github.com/dascritch/machincast/issues/594)."""

EXPIRY_CHECK = timedelta(minutes=1)
"""Intervalle entre deux vérifications de tous les sonores (fin de période de diffusion)."""

STOPPED_STREAM = N_("the stream stopped before the end of its event")
DROPPED_STREAM = N_("dropped stream")
STREAM_ADDRESS_FAILED = N_("stream address without sound")
"""Une adresse du feed d'un stream sans son, laissée pour la suivante (https://github.com/dascritch/machincast/issues/805)."""
FROZEN_STREAM = N_(
	"no sound for {guard_delay:g} seconds, without a player error: the connection stays open, "
	"but nothing arrives any more"
).format(guard_delay=GUARD_DELAY.total_seconds())
"""Le message d'un stream gelé (https://github.com/dascritch/machincast/issues/278)."""
STREAM_RESUMPTION = N_("stream resumption")
DEAD_AIR_IN_SOUND = N_("dead air in a sound")
"""Incident d'un sonore qui ne donne plus de son à l'antenne (https://github.com/dascritch/machincast/issues/122)."""
BLOCKED_PLAYBACK = N_("blocked playback")
"""Incident d'un sonore dont le lecteur n'a pas démarré (https://github.com/dascritch/machincast/issues/281)."""
BLOCKED_PLAYER = N_("no sound {guard_delay:g} seconds after its start, the next sound is played").format(
	guard_delay=GUARD_DELAY.total_seconds()
)


def _buffered_stream(parameters: Parameters) -> str | None:
	"""L'adresse d'un stream qui se charge avant son tour, avec sa mémoire tampon ; None pour un sonore ou un stream
	sans tampon."""
	if (parameters.stream) and (parameters.buffer is not None):
		return parameters.address
	return None


@dataclass
class Broadcast:
	"""La diffusion de la grille sur la sortie audio, pas à pas.

	La connexion a endossé le rôle de la lecture (machincast.database.open_connection). Les heures de l'airplay et du
	log
	viennent de l'horloge ; le moment d'enchaîner vient de la position de la voie dans le sonore.
	"""

	connection: psycopg.Connection[TupleRow] | None = None
	"""La connexion de production ; `None` en simulation, où les dépôts suffisent."""
	engine: Engine | None = None
	"""Le moteur audio : il est exigé à la diffusion, sauf en simulation qui le fournit."""
	clock: Clock = field(default_factory=SystemClock)
	randomness: Randomness = field(default_factory=create_randomness)
	reconnection_delay: timedelta = RECONNECTION_DELAY
	outputs: Outputs | None = None
	"""Modules de sortie : journal, CSV, .pls et HTML (https://github.com/dascritch/machincast/issues/19)."""
	state: StateSocket | None = None
	"""Socket d'état pour l'interface (https://github.com/dascritch/machincast/issues/20)."""
	history: History = IN_DATABASE
	"""Où se lisent et s'écrivent passages et log : la base, ou la mémoire en simulation."""
	minimal_publication: float = MINIMAL_PUBLICATION
	"""Intervalle maximal entre deux publications de l'état, en secondes, pour suivre la progression."""
	metadata: Metadata | None = None
	"""Masquage et texte public par défaut, pour le texte public de la socket d'état ; à défaut, ceux des sorties."""
	crossfades: Crossfades = WITHOUT_DEFECTS
	"""Crossfades par défaut des sonores qui n'en ont pas de paramétré (https://github.com/dascritch/machincast/issues/145)."""
	analyser: Analyser | None = None
	"""Analyse du prochain sonore qui n'a pas été vérifié en entier
	(https://github.com/dascritch/machincast/issues/181) ; aucune en simulation."""
	schedule_port: ScheduleRepository = field(init=False)
	"""Les dépôts résolus : ceux qui sont injectés, à défaut ceux de la connexion."""
	sound_port: SoundRepository = field(init=False)
	airplay_port: AirplayRepository = field(init=False)
	dead_air: DeadAirSettings = field(default_factory=DeadAirSettings)
	"""Ce que fait un blanc dans un sonore (https://github.com/dascritch/machincast/issues/122) : le moteur le mesure,
	la diffusion le note, et passe au secours si BlancAntenne.secours."""
	points: Points | None = None
	"""Les points d'extension des plugins, prévenus de ce qui se joue (machincast.player.plugin_points,
	https://github.com/dascritch/machincast/issues/589) ; aucun en simulation."""
	choice_points: Points | None = None
	"""Ceux où les plugins changent le choix d'un sonore, si ce ne sont pas les précédents : en simulation, où aucun
	plugin n'est prévenu de ce qui se joue (https://github.com/dascritch/machincast/issues/1155)."""
	live: Live | None = None
	"""Le dernier état de l'antenne, tel que la socket d'état le publie, que les plugins lisent (Context.playing,
	https://github.com/dascritch/machincast/issues/123) ; aucun en simulation."""
	secrets_key: str | None = None
	"""La clé parameters.key de machincast.toml, qui déchiffre l'authentification des feeds
	(https://github.com/dascritch/machincast/issues/804) ; aucune en simulation."""
	schedule_repository: ScheduleRepository | None = None
	"""Les dépôts ; à défaut, ceux de la connexion."""
	sound_repository: SoundRepository | None = None
	airplay_repository: AirplayRepository | None = None
	publisher: AirplayPublisherPort | None = None
	scheduler: Scheduler = field(init=False)
	interruptions: Interruptions = field(init=False)
	"""Les demandes d'interruption de l'antenne (machincast.player.interruptions)."""
	current: Playback | None = field(default=None, init=False)
	outgoing_list: list[Playback] = field(default_factory=list, init=False)
	"""Sonores qui finissent leur crossfade de fin sous le sonore courant."""
	in_waiting: Choice | None = field(default=None, init=False)
	"""Sonore suivant, qui attend la fin du sonore courant faute de superposition."""
	blank_until: datetime | None = field(default=None, init=False)
	"""La fin du blanc demandé par une insertion, que tient la sortie avant le sonore en attente
	(https://github.com/dascritch/machincast/issues/594)."""
	probe: Probe | None = field(default=None, init=False)
	"""Reconnexion du stream tombé, s'il y en a un."""
	checked_expiries: datetime | None = field(default=None, init=False)
	"""Heure de la dernière vérification de tous les sonores."""
	reserve: Reserve | None = field(default=None, init=False)
	"""Prochain sonore, réservé au début du sonore en cours : il sera joué s'il est encore valable."""
	preload: Preload | None = field(default=None, init=False)
	"""La voie muette du prochain sonore, un stream de feed, qui se charge avant de prendre l'antenne
	(https://github.com/dascritch/machincast/issues/351)."""
	_publication: tuple[str, datetime | None] = field(default=("", None), init=False)
	"""Dernier état publié sur la socket, sans ce qui change à chaque pas, et heure de sa publication."""
	_unpublished: str | None = field(default=None, init=False)
	"""Pourquoi le dernier état n'a pas pu être publié ; None s'il l'a été."""
	_grid_reread: datetime | None = field(default=None, init=False)
	"""La dernière demande de relire la grille, que publie l'état (https://github.com/dascritch/machincast/issues/1121)."""
	_reserved_details: tuple[Reserve, dict[str, Any]] | None = field(default=None, init=False)
	_public_context: dict[tuple[int, int | None, int | None, int], tuple[str | None, tuple[bool | None, ...]]] = field(
		default_factory=dict, init=False
	)
	"""Le nom public et le masquage de ce qui joue, par événement, séquence, banque et sonore, lus une fois."""
	"""Contexte du sonore réservé, lu une fois pour lui."""
	_on_air: Choice | None = field(default=None, init=False)
	"""Le dernier passage commencé, pour noter les débuts et les fins d'événements et de séquences."""
	_on_air_occurrence: Occurrence | None = field(default=None, init=False)
	"""L'occurrence à l'antenne : celle du dernier passage, ou celle qui lui prête son nom
	(https://github.com/dascritch/machincast/issues/399)."""
	lender: Occurrence | None = field(default=None, init=False)
	"""L'occurrence qui prête son nom à l'antenne, selon la dernière décision de l'ordonnanceur."""
	_crash_current: dict[str, Any] | None = field(default=None, init=False)
	"""Le sonore en cours, tel que le dernier rapport de crash l'a noté : le précédent du suivant."""
	_announced_lender: Occurrence | None = field(default=None, init=False)
	"""Celle que les sorties et le log connaissent : un changement s'y annonce dès l'heure, sans attendre de passage."""
	_on_air_sequence: str = field(default="", init=False)
	"""Le message de la séquence à l'antenne, gardé pour sa fin."""
	upcoming: list[Planned] = field(default_factory=list, init=False)
	"""Les sonores prévus après le prochain, dans l'ordre (https://github.com/dascritch/machincast/issues/228)."""
	_expected: Choice | None = field(default=None, init=False)
	"""Le prochain sonore, pris pour être joué : s'il démarre, les sonores à venir avancent d'un cran."""
	_fingerprint: str | None = field(default=None, init=False)
	"""Empreinte de la grille quand les sonores à venir ont été prévus (EMPREINTE_DE_LA_GRILLE)."""
	_following: tuple[datetime, Occurrence | None] | None = field(default=None, init=False)
	"""L'événement suivant publié, et l'heure où il a été cherché ; None pour le chercher de nouveau
	(https://github.com/dascritch/machincast/issues/257)."""
	_lenders: dict[datetime, Occurrence | None] = field(default_factory=dict, init=False)
	"""Qui prêtera son nom à un sonore annoncé pour cet instant ; cherché de nouveau avec l'événement suivant
	(https://github.com/dascritch/machincast/issues/780)."""
	_told_sounds: dict[uuid.UUID, dict[str, Any]] = field(default_factory=dict, init=False)
	"""Ce que les plugins savent du début de chaque passage en cours, pour leur en dire la fin."""
	_told_event: dict[str, Any] | None = field(default=None, init=False)
	"""Ce que les plugins savent de l'événement à l'antenne."""
	_told_sequence: dict[str, Any] | None = field(default=None, init=False)
	"""Ce que les plugins savent de la séquence à l'antenne."""

	@property
	def _audio(self) -> Engine:
		"""Le moteur audio ; la diffusion ne peut pas jouer sans lui."""
		if self.engine is None:
			raise ValueError("la diffusion exige le moteur audio")
		return self.engine

	def __post_init__(self) -> None:
		schedule, sound, airplay = self.schedule_repository, self.sound_repository, self.airplay_repository
		if self.connection is not None:
			repos = postgres_repositories(self.connection, self.points, history=self.history)
			if schedule is None:
				schedule = repos.schedule
			if sound is None:
				sound = repos.sound
			if airplay is None:
				airplay = repos.airplay
		if (schedule is None) or (sound is None) or (airplay is None):
			raise ValueError(
				"la diffusion exige les dépôts de l'ordonnanceur, des sons et de l'airplay : "
				"la connexion les construit, ou ils sont injectés"
			)
		self.schedule_port = schedule
		self.sound_port = sound
		self.airplay_port = airplay
		self.scheduler = Scheduler(
			self.connection,
			self.randomness,
			self.history,
			repository=schedule,
			sound_repository=sound,
			airplay_repository=airplay,
			points=(self.choice_points) or (self.points),
		)
		self.interruptions = Interruptions(self)

	def start(self) -> None:
		"""Ouvre la socket d'état ; lève BusyStateSocket si un autre Machin player diffuse déjà. Le démarrage du binaire
		se note au log par machincast.runs (https://github.com/dascritch/machincast/issues/342). Avant tout, les passages
		qu'un arrêt brutal a laissés sans fin se ferment (https://github.com/dascritch/machincast/issues/674)."""
		instant = self.clock.now()
		self.airplay_port.close_unfinished(instant)
		if self.state is not None:
			try:
				self.state.open_()
			except BusyStateSocket:
				raise
			except OSError as error:
				self.airplay_port.record(
					"warning",
					N_("state socket unavailable"),
					N_("{path}: {error}").format(path=self.state.path, error=error),
					instant,
				)
				self.state = None
		self._check_expiries(instant)
		self._tell(plugin_points.SERVICE_START, {"instant": iso(instant)})
		self._publish(instant)

	def step(self) -> None:
		"""Un pas de la diffusion : les messages du moteur, les fins de voie, les silences et blocages, les demandes de l'interface, puis la décision pour l'instant."""
		instant = self.clock.now()
		self._check_expiries(instant)
		self._audio.handle_messages()
		self._note_switched_addresses(instant)
		self._finish_stopped_tracks(instant)
		self._discard_blocked_playback(instant)
		self._discard_frozen_stream(instant)
		self._handle_dead_air(instant)
		self._pump_analyses(instant)
		if self.state is not None:
			for asks in self.state.requests():
				self.interruptions.asked = asks
				self.interruptions.refusal = None
				self._ask(asks)
				# La réponse au client de l'intranet qui l'attend (https://github.com/dascritch/machincast/issues/593).
				asks.respond(self.interruptions.refusal)
				self.interruptions.asked = None
		current = self.current
		if current is not None:
			decision = self._decide(instant, current.ongoing)
			if decision.cut:
				reserve = self.reserve
				self._cut(instant)
				self._play_decision(decision, reserve, instant)
			else:
				if decision.switch_off:
					self._switch_off(current, (self._take_reserve(instant)) or (decision.play), instant)
				else:
					if (not current.following_requested) and (self._to_end_crossfade(current)):
						current.following_requested = True
						self._prepare_following(current, instant)
					if (current.entering is not None) and (self._entry_reached(current)):
						choice, _ = current.entering
						current.entering = None
						self._play(choice, instant, current.parameters.end_crossfade)
		else:
			if not self.outgoing_list:
				self._without_track(instant)
		self._follow_probe(instant)
		self._preload(instant)
		self._follow_lender(instant)
		self._publish(instant)

	def _without_track(self, instant: datetime) -> None:
		"""Rien sur la sortie : le sonore en attente, le réservé, ou la décision de l'ordonnanceur ; tant qu'un stream
		s'éteint sans superposition, le suivant attend. Avant ou après ce qu'une insertion fait jouer, le blanc qu'elle
		demande (https://github.com/dascritch/machincast/issues/594) : le sonore suivant attend BLANK."""
		blank_over = False
		if self.blank_until is not None:
			if instant < self.blank_until:
				return
			self.blank_until, blank_over = None, True
		reserve = self.reserve
		choice, self.in_waiting = self.in_waiting, None
		choice = (choice) or (self._take_reserve(instant))
		previous = self._on_air
		if (
			(choice is not None)
			and (not blank_over)
			and (previous is not None)
			and (self._blank_between(previous, choice))
		):
			self.in_waiting, self.blank_until = choice, instant + BLANK
			self._publish(instant)
			return
		if choice is not None:
			self._play(choice, instant)
		else:
			self._play_decision(self._decide(instant, None), reserve, instant)

	def _blank_between(self, previous: Choice, following: Choice) -> bool:
		"""Un blanc sépare-t-il ces deux sonores, à la demande de l'insertion
		(https://github.com/dascritch/machincast/issues/594) : avant le premier sonore inséré, ou après le dernier ?"""
		insertion = self.scheduler.insertion
		if insertion is None:
			return False
		inserted_before, inserted_after = previous.item.id == INSERTED, following.item.id == INSERTED
		before = (insertion.blank_before) and (inserted_after) and (not inserted_before)
		after = (insertion.blank_after) and (inserted_before) and (not inserted_after)
		return (before) or (after)

	def _decide(self, instant: datetime, ongoing: Ongoing | None) -> Decision:
		"""La décision de l'ordonnanceur, dont l'occurrence qui prête alors son nom est retenue."""
		decision = self.scheduler.decide(instant, ongoing)
		self.lender = decision.lender
		return decision

	def _lent(self, choice: Choice, start: datetime | None = None) -> Choice:
		"""Le sonore, au nom de l'occurrence qui prête alors le sien à son événement, s'il y en a une
		(https://github.com/dascritch/machincast/issues/399) ; pour un sonore à venir qui commencera à start, si le prêt
		dure encore. Un sonore réservé avant le début du prêt, ou après sa fin, suit ainsi le prêt du moment ; un sonore
		à venir prend celui que l'ordonnanceur lit à l'heure de son début
		(https://github.com/dascritch/machincast/issues/858)."""
		lender = self.lender
		if start is not None:
			lender = self._announced_lender_at(start)
		if (lender is not None) and (lender.event.id == choice.occurrence.event.id):
			lender = None
		if (
			(lender is not None)
			and (start is not None)
			and (lender.end is not None)
			and (wall_hour(start) >= lender.end)
		):
			lender = None
		if lender is None:
			current_key = None
		else:
			current_key = lender.key
		if choice.lender is None:
			lender_key = None
		else:
			lender_key = choice.lender.key
		if current_key == lender_key:
			# Le même objet : le prochain sonore attendu se reconnaît à lui (_reserve).
			return choice
		return dataclasses.replace(choice, lender=lender)

	def _announced_lender_at(self, start: datetime) -> Occurrence | None:
		"""La décision de cet instant, prise à blanc, lit la grille et toute une banque : elle vaut pour les pas suivants,
		jusqu'à ce que quelque chose ait pu la changer (Interruptions.the_following_event)."""
		if start not in self._lenders:
			self._lenders[start] = self.scheduler.lender_at(start)
		return self._lenders[start]

	def _follow_lender(self, instant: datetime) -> None:
		"""Une occurrence commence ou cesse de prêter son nom pendant un sonore : le log, le journal, la page publique
		et la socket d'état le disent dès l'heure, sans couper le sonore (https://github.com/dascritch/machincast/issues/399)."""
		lender, announced = self.lender, self._announced_lender
		if lender is None:
			lender_key = None
		else:
			lender_key = lender.key
		if announced is None:
			announced_key = None
		else:
			announced_key = announced.key
		if lender_key == announced_key:
			return
		self._announced_lender = lender
		current = self.current
		if current is None:
			return
		current.choice = self._lent(current.choice)
		current.details = None
		self._note_events(current.choice, instant)
		if (self.outputs is not None) and (self.connection is not None):
			self.outputs.lend(self.connection, _lender_id(current.choice), instant)

	def _preload(self, instant: datetime) -> None:
		"""PRELOAD avant son début estimé, le prochain stream d'un feed, le prochain sonore ou l'un des sonores à venir,
		se charge, muet (https://github.com/dascritch/machincast/issues/351) : sa mémoire tampon est pleine quand il
		prend l'antenne. Une voie préchargée qui tombe est abandonnée : le stream démarrera comme un autre."""
		preload = self.preload
		if (preload is not None) and (preload.track.state != "playing"):
			self._drop_preload()
		reserve, current = self.reserve, self.current
		if (self.preload is not None) or (reserve is None) or (current is None):
			return
		planned = [(reserve.choice, reserve.parameters)] + [(item.choice, item.parameters) for item in self.upcoming]
		starts = self._preload_starts(reserve, current)
		for (choice, parameters), start in zip(planned, starts, strict=False):
			if (start is None) or (start - instant > PRELOAD):
				return
			address = _buffered_stream(parameters)
			if address is not None:
				self._start_preload(choice, parameters, address)
				return

	def _preload_starts(self, reserve: Reserve, current: Playback) -> list[datetime | None]:
		"""Débuts estimés pour le préchargement : ceux de _starts, mais le stream réservé qui commence sur une coupure
		démarre à la coupure du sonore en cours."""
		starts = self._starts()
		if (reserve.early) and (current.cutoff is not None) and (starts != []):
			starts[0] = current.cutoff.instant
		return starts

	def _start_preload(self, choice: Choice, parameters: Parameters, address: str) -> None:
		"""Ouvre la voie muette du stream, avec sa mémoire tampon."""
		track = self._audio.play(
			address,
			None,
			TrackOptions(
				silent=True,
				buffer=parameters.buffer,
				authentication=parameters.authentication,
				fallback_urls=parameters.fallback_urls,
			),
		)
		self.preload = Preload(choice.sound, track)

	def _planned_sounds(self) -> set[int]:
		reserve = self.reserve
		if reserve is None:
			return set()
		return {reserve.choice.sound} | {item.choice.sound for item in self.upcoming}

	def _drop_preload(self, sound: int | None = None) -> None:
		"""Abandonne la voie préchargée, sauf celle de ce sonore."""
		preload = self.preload
		if (preload is None) or (preload.sound == sound):
			return
		preload.track.shut_down()
		self.preload = None

	def halt(self) -> None:
		"""Arrête la sortie : les passages en cours se terminent sans incident, puis l'arrêt est consigné."""
		instant = self.clock.now()
		self._audio.handle_messages()
		self._finish_stopped_tracks(instant)
		self._audio.cut()
		for playback in self._plays():
			self._finish(playback.play, instant)
		self.current, self.outgoing_list, self.in_waiting, self.probe, self.reserve = None, [], None, None, None
		self.blank_until = None
		self.preload = None
		self.upcoming = []
		self._note_on_air(None, instant)
		self.airplay_port.record("info", N_("stop"), N_("stop requested"), instant)
		self._tell(plugin_points.SERVICE_STOP, {"instant": iso(instant), "error": None})
		self._publish(instant, stop=True)
		if self.state is not None:
			self.state.shut_down()

	def reread_grid(self) -> None:
		"""La grille a pu changer, et le changement doit valoir aussitôt
		(https://github.com/dascritch/machincast/issues/273, https://github.com/dascritch/machincast/issues/266) : si
		ce qui règle l'antenne a changé (queries.GRID_FINGERPRINT), la coupure du sonore en cours, le prochain sonore et
		les sonores à venir sont recalculés, comme au début d'un sonore ; sinon, rien ne change. Rien à recalculer sans
		sonore à l'antenne, ni quand le suivant est déjà lancé, au crossfade de fin : la grille se relit alors au pas
		suivant, comme toujours."""
		current = self.current
		self._public_context = {}
		if (current is None) or (current.following_requested):
			return
		instant = self.clock.now()
		if self._grid_fingerprint() == self._fingerprint:
			if self._refresh_announced():
				self._publish(instant)
			return
		self._expected = None
		self._reserve(instant)
		self._publish(instant)

	def _announced_text(self, choice: Choice, parameters: Parameters) -> str | None:
		"""Ce que les auditeurs verront du sonore annoncé, masquage appliqué, au nom de l'événement qui lui prête le sien
		(https://github.com/dascritch/machincast/issues/858) ; None sans base, en simulation."""
		if self.connection is None:
			return None
		from machincast.player.outputs import first_public_name, shown_text

		event = choice.occurrence.event.id
		if choice.lender is not None:
			event = choice.lender.event.id
		key = (event, choice.item.sequence, choice.bank, choice.sound)
		known = self._public_context.get(key)
		if known is None:
			with self.connection.transaction():
				line = queries.public_context(self.connection, *key)
			assert line is not None
			known = (first_public_name(*line[:3]), tuple(boolean_or_none(hiding) for hiding in line[3:]))
			self._public_context[key] = known
		return shown_text(parameters.artist, parameters.title, known[0], known[1], self._metadata())

	def regenerate(self) -> None:
		"""Refait le tirage du prochain sonore et des sonores à venir, même si rien n'a changé dans la grille
		(https://github.com/dascritch/machincast/issues/858) : comme au début d'un sonore, hors un sonore déjà lancé,
		au crossfade de fin."""
		current = self.current
		if (current is None) or (current.following_requested):
			return
		instant = self.clock.now()
		self._expected = None
		self._public_context = {}
		self._reserve(instant)
		self._publish(instant)

	def _refresh_announced(self) -> bool:
		"""Le prochain sonore et les sonores à venir gardent leur tirage, mais relisent ce qu'il faut pour les jouer :
		artiste, titre, durée jouée, points de lecture, crossfades (https://github.com/dascritch/machincast/issues/858).
		Vrai si l'un d'eux a changé."""
		reserve = self.reserve
		if reserve is None:
			return False
		renewed = self.sound_port.reading_parameters(reserve.choice, self.crossfades, self.secrets_key)
		upcoming = [
			dataclasses.replace(
				planned,
				parameters=self.sound_port.reading_parameters(planned.choice, self.crossfades, self.secrets_key),
			)
			for planned in self.upcoming
		]
		if (renewed == reserve.parameters) and (upcoming == self.upcoming):
			return False
		self.reserve = dataclasses.replace(reserve, parameters=renewed)
		self.upcoming = upcoming
		return True

	# ─── Étapes ────────────────────────────────────────────

	def _plays(self) -> list[Playback]:
		if self.current is None:
			ongoing = []
		else:
			ongoing = [self.current]
		return ongoing + self.outgoing_list

	def _note_switched_addresses(self, instant: datetime) -> None:
		"""Une adresse de stream qui n'a donné aucun son, laissée pour la suivante du feed : le log le note, avec
		l'adresse essayée ensuite (https://github.com/dascritch/machincast/issues/805), sauf pendant une reconnexion."""
		watched: list[tuple[PlaybackTrack, int | None]] = []
		for playback in self._plays():
			watched.append((playback.track, playback.play.sound))
		if self.preload is not None:
			watched.append((self.preload.track, self.preload.sound))
		# La sonde d'un stream tombé réessaie toutes ses adresses à chaque reconnexion : le log ne le répète pas, le flux
		# tombé est déjà noté.
		for track, sound in watched:
			for address, reason, following in track.switched():
				self.airplay_port.record(
					"warning",
					STREAM_ADDRESS_FAILED,
					N_("{address}: {reason}, the next address of the feed is tried, {following}").format(
						address=address, reason=reason, following=following
					),
					instant,
					sound=sound,
				)

	def _finish_stopped_tracks(self, instant: datetime) -> None:
		def finish_playback(playback: Playback) -> None:
			if playback.track.state not in ("finished", "error"):
				return
			if (playback.parameters.stream) and (not playback.off):
				# Un stream n'a pas de fin : arrêté avant son extinction, il est tombé.
				error = N_("{path}: {error}").format(
					path=playback.parameters.address, error=(playback.track.error) or (STOPPED_STREAM)
				)
				self._finish(playback.play, instant, error=error, kind=DROPPED_STREAM)
				self._suspend(playback, instant)
			else:
				self._finish(playback.play, instant, error=playback.track.error)

		for playback in self._plays():
			finish_playback(playback)
		outgoing_playing = []
		for s in self.outgoing_list:
			if s.track.state == "playing":
				outgoing_playing.append(s)
		self.outgoing_list = outgoing_playing
		if (self.current is not None) and (self.current.track.state != "playing"):
			self.current = None

	def _discard_blocked_playback(self, instant: datetime) -> None:
		"""Un sonore dont le lecteur n'a pas démarré ne jouera rien : son passage se termine en incident, et le sonore
		suivant prend sa place, comme après un sonore fini (https://github.com/dascritch/machincast/issues/281). Un
		stream a son propre délai de connexion, et sa chute son repli : il n'est pas concerné."""
		current = self.current
		if (current is None) or (current.parameters.stream) or (not current.track.blocked()):
			return
		current.track.cut()
		self._finish(
			current.play,
			instant,
			error=N_("{path}: {error}").format(path=current.parameters.location, error=BLOCKED_PLAYER),
			kind=BLOCKED_PLAYBACK,
		)
		self.current = None

	def _discard_frozen_stream(self, instant: datetime) -> None:
		"""Un stream qui ne donne plus de son pendant le délai de garde est tombé, même si le lecteur ne le dit pas
		(https://github.com/dascritch/machincast/issues/278) : comme pour un flux arrêté, son passage se termine en
		incident, le secours ou l'événement inférieur prend l'antenne, et la sonde le reconnectera."""
		current = self.current
		if (current is None) or (not current.parameters.stream) or (current.off) or (not current.track.frozen()):
			return
		current.track.cut()
		error = N_("{path}: {error}").format(path=current.parameters.address, error=FROZEN_STREAM)
		self._finish(current.play, instant, error=error, kind=DROPPED_STREAM)
		self._suspend(current, instant)
		self.current = None

	def _handle_dead_air(self, instant: datetime) -> None:
		"""Un blanc dans le sonore en cours est noté (https://github.com/dascritch/machincast/issues/122) ; avec
		DeadAirSettings.secours, le fichier laisse l'antenne au sonore suivant, et le stream à son secours, sa voie
		gardée
		pour reprendre l'antenne quand son son revient. Un sonore sortant, comme un stream qui s'éteint à la fin de son
		événement, n'est pas concerné : il laisse déjà l'antenne."""
		current = self.current
		if current is None:
			return
		dead_air = current.track.dead_air()
		if dead_air is None:
			return
		parameters = current.parameters
		message = _dead_air_message(dead_air, parameters)
		if not self.dead_air.fallback:
			self.airplay_port.record(
				"incident",
				DEAD_AIR_IN_SOUND,
				message,
				instant,
				sound=current.choice.sound,
				event=current.choice.occurrence.event.id,
			)
			return
		if not parameters.stream:
			current.track.cut()
			self._finish(
				current.play,
				instant,
				error=N_("{message}, the next sound is played").format(message=message),
				kind=DEAD_AIR_IN_SOUND,
			)
			self.current = None
			return
		# La voie se tait, mais reste ouverte : elle sert de sonde, et reprendra l'antenne avec son son.
		current.track.fade(0.0, NO_CROSSFADE)
		error = N_("{message}, the stream leaves the on-air output until its sound comes back").format(message=message)
		self._finish(current.play, instant, error=error, kind=DEAD_AIR_IN_SOUND)
		self._suspend(current, instant)
		probe = self.probe
		assert probe is not None
		probe.track, probe.dead_air = current.track, True
		self.current = None

	@staticmethod
	def _entry_reached(playback: Playback) -> bool:
		"""Le sonore entrant démarre à la fin du sortant moins son fade-in (https://github.com/dascritch/machincast/issues/823)."""
		duration = playback.parameters.duration
		assert (duration is not None) and (playback.entering is not None)
		return playback.track.position() >= duration - playback.entering[1].start_crossfade

	@staticmethod
	def _to_end_crossfade(playback: Playback) -> bool:
		duration = playback.parameters.duration
		return (duration is not None) and (playback.track.position() >= duration - playback.parameters.end_crossfade)

	def _take_reserve(self, instant: datetime) -> Choice | None:
		"""Le sonore réservé, s'il est encore valable ; la réserve est vidée dans tous les cas."""
		reserve, self.reserve = self.reserve, None
		if (reserve is not None) and (not reserve.early) and (self.scheduler.validate(reserve.choice, instant)):
			self._expected = reserve.choice
			return reserve.choice
		return None

	def _play_decision(self, decision: Decision, reserve: Reserve | None, instant: datetime) -> None:
		"""Joue le sonore de la décision ; à la coupure par un événement, ou quand le sonore coupé a fini plus tôt, le
		sonore réservé pour cet événement est joué à sa place, même tiré au hasard, s'il est encore valable."""
		choice = decision.play
		if (
			(choice is not None)
			and (reserve is not None)
			and (reserve.early)
			and (reserve.choice.occurrence.key == choice.occurrence.key)
			and (self.scheduler.validate(reserve.choice, instant))
		):
			choice = reserve.choice
			self._expected = choice
		if choice is not None:
			self._play(choice, instant)

	def _reserve(self, instant: datetime) -> None:
		"""Au début du sonore en cours, réserve le prochain sonore, puis prévoit les sonores à venir.

		Si c'est le prochain sonore attendu qui a démarré, que la grille n'a pas changé et que la coupure du sonore en
		cours est celle qui était prévue, le premier sonore à venir devient le prochain
		(https://github.com/dascritch/machincast/issues/228). Sinon, le prochain est choisi : si un événement doit
		couper le sonore en cours, c'est celui que cet événement jouera, anticipé à l'instant de la coupure
		(https://github.com/dascritch/machincast/issues/169) ; et les sonores à venir sont recalculés."""
		current = self.current
		expected, self._expected = self._expected, None
		self._following = None
		cutoff = None
		if current is not None:
			cutoff = self.scheduler.cutoff(current.ongoing, instant, _horizon(current, instant))
			current.cutoff = cutoff
		fingerprint = self._grid_fingerprint()
		engaged = (
			(current is not None)
			and (expected is not None)
			and (expected is current.choice)
			and (self.upcoming != [])
			and (fingerprint == self._fingerprint)
			and (_same_cutoff(self.upcoming[0].cutoff, cutoff))
		)
		self._fingerprint = fingerprint
		if engaged:
			planned = self.upcoming.pop(0)
			self._engage(planned, instant)
			self.reserve = Reserve(planned.choice, planned.parameters, planned.healthy, planned.cutoff is not None)
		else:
			self.upcoming = []
			self.reserve = self._choose_reserve(cutoff, instant)
		self._extend(instant)
		self._plan_analyses(instant)
		# Les sonores prévus ont pu changer : la voie préchargée d'un stream qui n'y est plus ne sert plus.
		preload = self.preload
		if (preload is not None) and (preload.sound not in self._planned_sounds()):
			self._drop_preload()
		self._note_for_crash(instant)

	def _note_for_crash(self, instant: datetime) -> None:
		"""Pour un rapport de crash (https://github.com/dascritch/machincast/issues/342) : les sonores précédent, en
		cours et les CRASH_UPCOMING suivants annoncés, à chaque début de sonore, en mémoire : le rapport d'une exception
		les donne ; après un signal fatal, le journal donne les sonores joués
		(https://github.com/dascritch/machincast/issues/413). Seulement pendant un lancement surveillé, et sans jamais
		gêner la diffusion."""
		if crash.current() is None:
			return
		try:
			message = self._state(instant, stop=False)
		except Exception as error:  # le contexte d'un rapport ne doit pas arrêter l'antenne
			log.debug(_("crash report context unavailable: {error}").format(error=error))
			return
		previous, self._crash_current = self._crash_current, message["current"]
		crash.note(SOUNDS_ON_AIR, crash_text(previous, message))

	def _engage(self, planned: Planned, instant: datetime) -> None:
		"""Le sonore prévu devient le prochain : ce que sa décision a terminé l'est pour de bon, et ce qu'elle
		consignerait est consigné, à l'heure où le prochain sonore est réservé."""
		self.scheduler.engage(planned.finished_list)
		for records in planned.recorded_list:
			self.airplay_port.record(instant=instant, **records)

	def _choose_reserve(self, cutoff: Cutoff | None, instant: datetime) -> Reserve | None:
		"""Le prochain sonore, choisi au début du sonore en cours ; pour un stream qui s'éteindra à la fin de son
		événement, choisi pour cette fin, où un autre événement reprendra l'antenne
		(https://github.com/dascritch/machincast/issues/242) ; après une coupure, anticipé à son instant."""
		if cutoff is None:
			moment = instant
			current = self.current
			if (current is not None) and (current.parameters.stream):
				moment = (_occurrence_end(current.choice.occurrence)) or (instant)
			choice = self.scheduler.reserve(max(instant, moment))
		else:
			choice = self.scheduler.anticipate(cutoff.instant)
		if choice is None:
			return None
		return Reserve(
			choice,
			self.sound_port.reading_parameters(choice, self.crossfades, self.secrets_key),
			is_healthy(self.sound_port.health(choice.sound)),
			cutoff is not None,
		)

	def _grid_fingerprint(self) -> str:
		return self.schedule_port.grid_fingerprint()

	def _extend(self, instant: datetime) -> None:
		"""Prévoit les sonores à venir jusqu'à UPCOMING, au bout de la liste : chacun est choisi à l'heure où le
		précédent appellera son suivant, ou à celle de l'événement qui le coupera. La liste s'arrête sur un blanc, ou
		après un sonore dont la fin est inconnue."""
		current, reserve = self.current, self.reserve
		if (current is None) or (reserve is None):
			self.upcoming = []
			return
		starts = self._starts()
		upcoming_list = [(upcoming.choice, upcoming.parameters) for upcoming in self.upcoming]
		string = [(reserve.choice, reserve.parameters)] + upcoming_list
		if any(known_start is None for known_start in starts):
			return
		planned_list = [
			_planned_play(planned_choice, planned_start)
			for (planned_choice, _parameters), planned_start in zip(string, starts, strict=True)
			if planned_start
		]
		previous, parameters = string[-1]
		start = starts[-1]
		finished_list: frozenset[tuple[int, datetime | None]] = frozenset()
		if self.upcoming != []:
			finished_list = self.upcoming[-1].finished_list
		with self.scheduler.forecast(planned_list, finished_list) as forecast:
			while (len(self.upcoming) < UPCOMING) and (start is not None):
				occurrence = previous.occurrence
				ongoing = Ongoing(
					occurrence, start, start + ((parameters.duration) or (timedelta(0))), parameters.stream
				)
				horizon = _horizon_of(start, parameters, occurrence, instant)
				cutoff = self.scheduler.cutoff(ongoing, start, horizon)
				moment = _following_instant(start, parameters, occurrence, cutoff)
				if moment is None:
					return
				already = len(forecast.recorded_list)
				choice = self.scheduler.reserve(moment)
				if choice is None:
					return
				incoming = self.sound_port.reading_parameters(choice, self.crossfades, self.secrets_key)
				planned = Planned(
					choice,
					incoming,
					is_healthy(self.sound_port.health(choice.sound)),
					cutoff,
					frozenset(self.scheduler.finished_list),
					self._details(choice, None),
					tuple(forecast.recorded_list[already:]),
				)
				self.upcoming.append(planned)
				start = _following_start(start, parameters, occurrence, cutoff, incoming)
				if start is not None:
					planned_list.append(_planned_play(choice, start))
				previous, parameters = choice, incoming

	def _starts(self, reserve: Reserve | None = None) -> list[datetime | None]:
		"""Débuts estimés du prochain sonore et des sonores à venir, enchaînés depuis le sonore en cours ; None à partir
		d'un sonore dont la fin est inconnue. reserve : le prochain sonore, la réserve sauf pendant l'attente de celui que
		l'ordonnanceur a déjà donné."""
		current = self.current
		reserve = (reserve) or (self.reserve)
		if (current is None) or (reserve is None):
			return []
		remainder = [(reserve.choice, reserve.parameters)] + [
			(planned.choice, planned.parameters) for planned in self.upcoming
		]
		cutoffs = [current.cutoff] + [planned.cutoff for planned in self.upcoming]
		start: datetime | None = current.play.start
		parameters, previous = current.parameters, current.choice
		starts: list[datetime | None] = []
		for (choice, incoming), cutoff in zip(remainder, cutoffs, strict=True):
			if start is not None:
				start = self._start_after(start, (previous, parameters), (choice, incoming), cutoff)
			starts.append(start)
			parameters, previous = incoming, choice
		return starts

	def _start_after(
		self,
		start: datetime,
		previous: tuple[Choice, Parameters],
		following: tuple[Choice, Parameters],
		cutoff: Cutoff | None,
	) -> datetime | None:
		"""Le début estimé du sonore following, après previous, qui commence à start : sans superposition, et 5
		secondes plus tard, quand une insertion demande un blanc entre eux
		(https://github.com/dascritch/machincast/issues/594)."""
		choice, parameters = previous
		incoming_choice, incoming = following
		if (cutoff is not None) or (not self._blank_between(choice, incoming_choice)):
			return _following_start(start, parameters, choice.occurrence, cutoff, incoming)
		end = _following_start(
			start, parameters, choice.occurrence, None, dataclasses.replace(incoming, start_crossfade=NO_CROSSFADE)
		)
		if end is None:
			return None
		return end + BLANK

	def _plan_analyses(self, instant: datetime) -> None:
		"""Les sonores à faire analyser, dans l'ordre où ils joueront : le prochain, ceux à venir, puis les fichiers des
		événements des heures suivantes (https://github.com/dascritch/machincast/issues/646)."""
		analyser = self.analyser
		if analyser is None:
			return
		ordered: list[tuple[int, str | None]] = []
		if self.reserve is not None:
			ordered.append((self.reserve.choice.sound, self.reserve.parameters.location))
		for planned in self.upcoming:
			ordered.append((planned.choice.sound, planned.parameters.location))
		with self.schedule_port.transaction(), self.sound_port.transaction():
			ordered.extend(files_ahead(self.schedule_port, self.sound_port, instant))
		analyser.plan(ordered)
		self._pump_analyses(instant)

	def _pump_analyses(self, instant: datetime) -> None:
		"""Lance les analyses suivantes, tant qu'il en tourne moins que le maximum ; à chaque pas de la diffusion."""
		analyser = self.analyser
		examined = 0
		while (analyser is not None) and (analyser.queue != []) and (examined < PER_STEP) and (not analyser.busy()):
			sound, location = analyser.queue.pop(0)
			examined += 1
			self._analyse(sound, location, instant)

	def _analyse(self, sound: int, location: str | None, instant: datetime) -> None:
		"""Fait analyser un sonore à jouer s'il n'a pas été vérifié en entier, ou pas mesuré, sans attendre l'analyse
		(https://github.com/dascritch/machincast/issues/181, https://github.com/dascritch/machincast/issues/646)."""
		analyser = self.analyser
		if (analyser is None) or (not analyser.to_ask(sound, instant)):
			return
		with self.sound_port.transaction():
			if not self.sound_port.needs_audit(sound):
				return
		try:
			analyser.launch(sound, instant)
		except OSError as error:
			self.airplay_port.record(
				"warning",
				N_("analysis impossible"),
				N_("{path}: {error}").format(path=location, error=error),
				instant,
				sound=sound,
			)
			return
		self.airplay_port.record(
			"info",
			N_("analysis of the next sound"),
			N_("{location}: full audit by Machin indexer, before its playback").format(location=location),
			instant,
			sound=sound,
		)

	def _prepare_following(self, current: Playback, instant: datetime) -> None:
		choice = (self._take_reserve(instant)) or (self._decide(instant, None).play)
		if choice is None:
			# Rien ensuite : le sonore finit avec son fondu, et le prochain pas sans voie redemande.
			return
		parameters = self.sound_port.reading_parameters(choice, self.crossfades, self.secrets_key)
		current.announced = Reserve(choice, parameters, is_healthy(self.sound_port.health(choice.sound)))
		# Un blanc demandé par une insertion : le sonore courant joue jusqu'au bout, sans fondu, et le suivant attend.
		blank = self._blank_between(current.choice, choice)
		if (overlay(current.parameters.end_crossfade, parameters.start_crossfade)) and (not blank):
			if parameters.start_crossfade < current.parameters.end_crossfade:
				current.entering = (choice, parameters)
				return
			self._play(choice, instant, current.parameters.end_crossfade)
		else:
			current.track.delete_output_fade()
			self.in_waiting = choice

	def _switch_off(
		self,
		current: Playback,
		choice: Choice | None,
		instant: datetime,
		fade: timedelta | None = None,
		rise: timedelta | None = None,
	) -> None:
		"""Fin de l'événement d'un stream : le sonore s'éteint pendant son crossfade de fin, et le sonore choisi
		enchaîne. Pour une interruption manuelle, le sonore s'éteint pendant fondu, aussitôt sans durée, et le sonore
		choisi monte pendant montee : il démarre aussitôt, sauf s'il doit attendre la fin d'un fondu sans montée."""
		if fade is None:
			fade = current.parameters.end_crossfade
		current.off = True
		self.reserve = None
		current.track.switch_off(fade)
		self.current = None
		self.outgoing_list.append(current)
		self._finish_stopped_tracks(instant)
		if choice is None:
			return
		entry = rise
		if entry is None:
			entry = self.sound_port.reading_parameters(choice, self.crossfades, self.secrets_key).start_crossfade
		if ((rise is not None) and (fade <= timedelta(0))) or (overlay(fade, entry)):
			self._play(choice, instant, fade, rise)
		else:
			self.in_waiting = choice

	def _suspend(self, playback: Playback, instant: datetime) -> None:
		"""Stream tombé : l'ordonnanceur le remplace, et la sonde le reconnectera. Un stream qui tombe pendant la
		suspension d'un autre, comme son secours quand le réseau tombe, remplace sa suspension : la sonde du premier se
		ferme, et le log le dit (https://github.com/dascritch/machincast/issues/565)."""
		previous = self.probe
		if previous is not None:
			if previous.track is not None:
				previous.track.shut_down()
			self.airplay_port.record(
				"info",
				N_("reconnection abandoned"),
				N_("{address}: another stream dropped during its suspension").format(
					address=previous.parameters.address
				),
				instant,
				sound=previous.choice.sound,
				event=previous.choice.occurrence.event.id,
			)
		self.scheduler.suspend(playback.choice.occurrence, playback.parameters.fallback)
		self.upcoming = []
		self.probe = Probe(playback.choice, playback.parameters, instant + self.reconnection_delay, instant)

	def _follow_probe(self, instant: datetime) -> None:
		probe = self.probe
		if probe is None:
			return
		suspension = self.scheduler.suspension
		if (suspension is None) or (suspension.occurrence.key != probe.choice.occurrence.key):
			if probe.track is not None:
				probe.track.shut_down()
			self.probe = None
			self.airplay_port.record(
				"info",
				N_("reconnection abandoned"),
				N_("{address}: the event of the stream is no longer on air").format(address=probe.parameters.address),
				instant,
				sound=probe.choice.sound,
				event=probe.choice.occurrence.event.id,
			)
			return
		if probe.track is None:
			if (instant >= probe.next_attempt) and (probe.parameters.address is not None):
				probe.track = self._audio.play(
					probe.parameters.address,
					None,
					TrackOptions(
						silent=True,
						buffer=probe.parameters.buffer,
						authentication=probe.parameters.authentication,
						fallback_urls=probe.parameters.fallback_urls,
					),
				)
			return
		probe.track.handle()
		# Le même délai de garde : une tentative qui ne donne aucun son est abandonnée, puis reprise.
		if (probe.track.state != "playing") or (probe.track.frozen()):
			probe.track.shut_down()
			probe.track = None
			probe.next_attempt = instant + self.reconnection_delay
		else:
			if (probe.track.position() > timedelta(0)) and ((not probe.dead_air) or (probe.track.heard())):
				self._resume(probe, probe.track, instant)

	def _resume(self, probe: Probe, track: PlaybackTrack, instant: datetime) -> None:
		"""Le flux est revenu : crossfade immédiat vers le stream, pendant son crossfade de début."""
		fade = probe.parameters.start_crossfade
		track.fade(1.0, fade)
		for playback in self._plays():
			if fade > timedelta(0):
				playback.off = True
				playback.track.switch_off(fade)
			else:
				playback.track.cut()
				self._finish(playback.play, instant)
		playback_list = []
		for ongoing in self._plays():
			if ongoing.track.state == "playing":
				playback_list.append(ongoing)
		self.outgoing_list = playback_list
		self.in_waiting, self.probe = None, None
		self.blank_until = None
		self.scheduler.resume()
		self.lender = self.scheduler.lender(instant)
		choice = self._lent(probe.choice)
		play = self._begin(choice, instant, probe.parameters)
		self.current = Playback(choice, probe.parameters, track, play)
		self.airplay_port.expire(instant, choice.sound)
		self._reserve(instant)
		breakdown = round((instant - probe.since).total_seconds())
		self.airplay_port.record(
			"incident",
			STREAM_RESUMPTION,
			N_("{address}: the stream came back after {breakdown} s of failure").format(
				address=probe.parameters.address, breakdown=breakdown
			),
			instant,
			sound=choice.sound,
			event=choice.occurrence.event.id,
		)

	def _cut(self, instant: datetime) -> None:
		"""Coupe net les voies à l'antenne et celle de la reprise d'un stream tombé, pas la voie préchargée du sonore
		qui coupe (https://github.com/dascritch/machincast/issues/351)."""
		for playback in self._plays():
			playback.track.cut()
		if (self.probe is not None) and (self.probe.track is not None):
			self.probe.track.cut()
		for playback in self._plays():
			self._finish(playback.play, instant, cut=True)
		self.current, self.outgoing_list, self.in_waiting, self.reserve = None, [], None, None
		self.blank_until = None

	def _play_parameters(self, choice: Choice) -> PlayParameters | None:
		"""Ce qu'il faut pour jouer le sonore choisi : ses paramètres de lecture et le chemin de sa voie, lus par le
		dépôt des sons."""
		return self.sound_port.play_parameters(choice, self.crossfades, self.secrets_key, self.history)

	def _play(
		self,
		choice: Choice,
		instant: datetime,
		previous_end_crossfade: timedelta = timedelta(0),
		rise: timedelta | None = None,
	) -> None:
		"""Démarre le sonore ; un fichier introuvable est écarté, et l'ordonnanceur donne le suivant. montee : la durée
		de la montée, imposée par une interruption manuelle ; sinon, son crossfade de début s'il se superpose au
		précédent."""
		found = self._first_playable(choice, instant)
		if found is None:
			return
		following, parameters, path = found
		if (not parameters.stream) and (self.analyser is not None):
			# Un sonore qui démarre sans avoir été réservé, au démarrage ou après une coupure, n'a pas été analysé.
			self.analyser.first(following.sound, parameters.location)
			self._pump_analyses(instant)
		# Un sonore réservé commence sans nouvelle décision : le prêt de nom se relit à son début.
		self.lender = self.scheduler.lender(instant)
		following = self._lent(following)
		if rise is None:
			rise = entry_fade(previous_end_crossfade, parameters.start_crossfade)
		preload = self.preload
		if (preload is not None) and (preload.sound == following.sound):
			# Le stream préchargé prend l'antenne, sa mémoire tampon pleine ; une autre voie préchargée attend son
			# tour, ou est abandonnée si son stream n'est plus prévu (_reserve).
			track = preload.track
			self.preload = None
			track.take_air()
			track.fade(1.0, rise)
		else:
			track = self._open_track(following, parameters, path, rise)
		play = self._begin(following, instant, parameters)
		if self.current is not None:
			self.outgoing_list.append(self.current)
		self.current = Playback(following, parameters, track, play)
		self.airplay_port.expire(instant, following.sound)
		self._reserve(instant)

	def _first_playable(self, choice: Choice, instant: datetime) -> tuple[Choice, Parameters, Path | str] | None:
		"""Le premier sonore jouable à partir de choice, avec ses paramètres et le chemin de sa voie ; None si aucun."""
		following: Choice | None = choice
		tried: set[int] = set()
		# Chaque sonore n'est essayé qu'une fois : la boucle s'arrête même si l'ordonnanceur le redonne.
		while (following is not None) and (following.sound not in tried):
			played = self._play_parameters(following)
			if (played is not None) and (played.path is not None):
				return following, played.parameters, played.path
			tried.add(following.sound)
			self.scheduler.exclude(following.sound, instant)
			following = self._decide(instant, None).play
		return None

	def _open_track(
		self, following: Choice, parameters: Parameters, path: Path | str, rise: timedelta
	) -> PlaybackTrack:
		"""La voie du sonore, à la sortie : son gain et ses effets, sauf pour un stream qui n'a pas de connexion."""
		gain = 0.0
		effects = None
		if self.connection is not None:
			if not parameters.stream:
				gain = plugin_points.sound_gain(self.connection, self.points, following)
			effects = plugin_points.sound_effects(self.connection, self.points, following, stream=parameters.stream)
		return self._audio.play(
			path,
			parameters.duration,
			TrackOptions(
				start_crossfade=rise,
				end_crossfade=parameters.end_crossfade,
				offset=parameters.offset,
				departure=parameters.departure_volume,
				arrival=parameters.arrival_volume,
				buffer=parameters.buffer,
				gain=gain,
				effects=effects,
				authentication=parameters.authentication,
				fallback_urls=parameters.fallback_urls,
			),
		)

	def _begin(self, choice: Choice, instant: datetime, parameters: Parameters) -> Play:
		self._note_on_air(choice, instant)
		line = choice.line
		if line is None:
			sequence = None
		else:
			sequence = line.sequence
		if line is None:
			sequence_item = None
		else:
			sequence_item = line.id
		start = PlayStart(
			choice.sound,
			choice.bank,
			choice.occurrence.event.id,
			_play_item(choice),
			instant,
			sequence,
			sequence_item,
			_lender_id(choice),
		)
		play = self.airplay_port.begin_play(start)
		self._announced_lender = self.lender
		if self.publisher is not None:
			self.publisher.lend(_lender_id(choice))
			self.publisher.started_play(play)
		else:
			if (self.outputs is not None) and (self.connection is not None):
				self.outputs.lend(self.connection, _lender_id(choice))
				self.outputs.started_play(self.connection, play)
		if self._listened(plugin_points.SOUND_START, plugin_points.SOUND_STOP):
			told = plugin_points.sound_data(play, parameters, instant)
			told["public_text"] = self._public_text(play, choice)
			self._told_sounds[play.id] = told
			self._tell(plugin_points.SOUND_START, told)
		return play

	def _finish(
		self,
		play: Play,
		instant: datetime,
		*,
		cut: bool = False,
		error: str | None = None,
		kind: str = N_("interrupted playback"),
	) -> None:
		self.airplay_port.finish_play(play, instant, cut=cut, error=error, kind=kind)
		if self.publisher is not None:
			self.publisher.finished_play(play, instant)
		else:
			if (self.outputs is not None) and (self.connection is not None):
				self.outputs.finished_play(self.connection, play, instant)
		told = self._told_sounds.pop(play.id, None)
		if told is not None:
			self._tell(
				plugin_points.SOUND_STOP, plugin_points.stopped_sound(told, play.start, instant, cut=cut, error=error)
			)

	def _ask(self, asks: Request) -> None:
		"""Une demande d'un client de la socket d'état, ou de celle de l'intranet."""
		if asks.command == REGENERATE:
			self.regenerate()
			return
		if asks.command == REREAD_GRID:
			self.reread_grid()
			self._grid_reread = self.clock.now()
			# Un nom, un nom public ou une session ont pu changer, hors de l'empreinte de la grille : les plugins qui
			# la publient la relisent (https://github.com/dascritch/machincast/issues/303).
			self._tell(plugin_points.GRID_REREAD, {"instant": iso(self._grid_reread)})
			return
		if asks.command == ADVANCE:
			self.interruptions.advance(asks.event)
			return
		if asks.command == CUT_BY_FALLBACK:
			self.interruptions.cut_by_fallback(asks.event)
			return
		if asks.command == CUT_BY_FEED:
			self.interruptions.cut_by_feed(asks.feed)
			return
		if asks.command == INSERT:
			self.interruptions.insert(asks.sequence, asks.bank, asks.blank, sound=asks.sound)
			return
		self.interruptions.interrupt(asks.item)

	# ─── Socket d'état (https://github.com/dascritch/machincast/issues/20) ───

	def _publish(self, instant: datetime, *, stop: bool = False) -> None:
		"""Publie l'état s'il a changé, ou si le dernier date de minimal_publication, pour la progression."""
		if (self.state is None) and (self.live is None):
			return
		message = self._state(instant, stop=stop)
		stable = json.dumps(
			{
				**message,
				"current": _without_progress(message["current"]),
				"outgoing": _without_progress(message["outgoing"]),
			},
			default=str,
		)
		previous, published_to = self._publication
		old = (published_to is None) or (instant - published_to >= timedelta(seconds=self.minimal_publication))
		if (stop) or (stable != previous) or (old):
			self._spread({"timestamp": iso(instant), **message})
			self._publication = (stable, instant)

	def _spread(self, published: dict[str, Any]) -> None:
		"""Donne l'état aux clients de la socket et aux plugins, dans les mots du contrat
		(https://github.com/dascritch/machincast/issues/1090). Un état qu'il ne peut pas dire ne coupe pas l'antenne : le
		journal le dit, une fois par raison."""
		try:
			state = state_message(published)
		except (KeyError, TypeError, ValueError) as error:
			reason = repr(error)
			if reason != self._unpublished:
				log.error(_("state not published: {error}").format(error=reason))
			self._unpublished = reason
			return
		self._unpublished = None
		if self.state is not None:
			self.state.publish(state)
		if self.live is not None:
			self.live.set(state)

	def _announced(self, current: Playback | None) -> Reserve | None:
		"""Le prochain sonore à annoncer : la réserve, ou, quand l'ordonnanceur l'a déjà donné au début du fondu et qu'il
		attend son démarrage, celui-là (https://github.com/dascritch/machincast/issues/955)."""
		if (self.reserve is None) and (current is not None):
			return current.announced
		return self.reserve

	def _announcements(self, current: Playback | None) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
		"""Le prochain sonore et les sonores à venir, tels que la socket d'état les annonce, avec le blanc qu'une
		insertion demande avant l'un d'eux (https://github.com/dascritch/machincast/issues/594)."""
		next_ = None
		upcoming: list[dict[str, Any]] = []
		reserve = self._announced(current)
		if reserve is None:
			return next_, upcoming
		if (self._reserved_details is None) or (self._reserved_details[0] is not reserve):
			self._reserved_details = (reserve, self._details(reserve.choice, None))
		starts = self._starts(reserve)
		if starts == []:
			starts = [None]
		# La fin de chaque sonore : le début de l'événement qui coupera le suivant, sinon sa durée.
		cutoffs = [planned.cutoff for planned in self.upcoming] + [None]
		remainder = [(reserve.choice, reserve.parameters, reserve.healthy, self._reserved_details[1])] + [
			(planned.choice, planned.parameters, planned.healthy, planned.details) for planned in self.upcoming
		]
		announcements = []
		previous = None
		if current is not None:
			previous = current.choice
		for (choice, announced_parameters, healthy, announced_details), start, cutoff in zip(
			remainder, starts, cutoffs, strict=False
		):
			lent = self._lent(choice, start)
			announced = _announces(
				lent,
				announced_parameters,
				public_text=self._announced_text(lent, announced_parameters),
				healthy=healthy,
				details=announced_details,
				start=start,
				cutoff=cutoff,
			)
			# Le blanc qu'une insertion demande avant ce sonore (https://github.com/dascritch/machincast/issues/594).
			if (previous is not None) and (self._blank_between(previous, choice)):
				announced["blank_before"] = _seconds(BLANK)
			announcements.append(announced)
			previous = choice
		next_, upcoming = announcements[0], announcements[1:]
		return next_, upcoming

	def _playing(self, current: Playback) -> dict[str, Any]:
		"""Un sonore sur la sortie, tel que la socket d'état le donne : en cours, ou sortant encore audible."""
		parameters = current.parameters
		position = current.track.position()
		duration = parameters.duration
		if current.details is None:
			current.details = self._details(current.choice, current.play)
		playing = {
			**_display(current.choice, parameters),
			**current.details,
			"start": iso(current.play.start),
			"duration": _seconds(duration),
			"estimated_end": iso(_estimated_end(current)),
			"cut_by": None,
			"cut_by_id": None,
			"position": round(position.total_seconds(), 3),
			"progress": _progress(position, duration),
			"buffer": _buffer(current.track, parameters),
		}
		if current.cutoff is not None:
			event = current.cutoff.occurrence.event
			playing |= {"cut_by": event.name, "cut_by_id": event.id}
		return playing

	def _state(self, instant: datetime, *, stop: bool) -> dict[str, Any]:
		current = self.current
		ongoing = None
		outgoing = None
		if current is not None:
			ongoing = self._playing(current)
			if self.outgoing_list:
				outgoing = self._playing(self.outgoing_list[-1])
		following = None
		if not stop:
			following = _event_announcement(self.interruptions.the_following_event(instant))
		next_, upcoming = self._announcements(current)
		if stop:
			running = "stopped"
		else:
			if (current is not None) or (self.outgoing_list) or (self.blank_until is not None):
				running = "playing"
			else:
				running = "dead_air"
		blank = None
		if (self.blank_until is not None) and (not stop):
			blank = {"end": iso(self.blank_until)}
		return {
			"state": running,
			"current": ongoing,
			"outgoing": outgoing,
			"blank": blank,
			"next": next_,
			"upcoming": upcoming,
			"next_event": following,
			"grid_reread": iso(self._grid_reread),
		}

	def _note_on_air(self, choice: Choice | None, instant: datetime) -> None:
		"""Avant le passage qui commence, ou à l'arrêt (None) : la fin de la séquence et de l'événement qu'il ne
		continue pas, puis le début des siens, dans le log et le journal du binaire
		(https://github.com/dascritch/machincast/issues/153). Les heures sont celles de l'antenne. L'événement à
		l'antenne est celui qui prête son nom, s'il y en a un (https://github.com/dascritch/machincast/issues/399)."""
		previous, self._on_air = self._on_air, choice
		same_occurrence = (
			(previous is not None) and (choice is not None) and (previous.occurrence.key == choice.occurrence.key)
		)
		remainder = (same_occurrence) and (_continues_sequence(previous, choice))
		if (previous is not None) and (previous.line is not None) and (not remainder):
			self._note(SEQUENCE_END, self._on_air_sequence, previous.occurrence.event.id, instant)
			self._tell_end(plugin_points.SEQUENCE_STOP, "_told_sequence", instant)
		self._note_events(choice, instant)
		if choice is None:
			return
		if (choice.line is not None) and (not remainder):
			# Dans sa propre transaction : la connexion n'en laisse jamais une ouverte, qui retiendrait l'airplay.
			assert self.connection is not None
			with self.connection.transaction():
				line = queries.sequence_name(self.connection, choice.line.sequence)
			name = str(choice.line.sequence)
			if line is not None:
				name = str(line[0])
			self._on_air_sequence = N_("“{name}”, in “{name2}”").format(name=name, name2=choice.occurrence.event.name)
			self._note(SEQUENCE_START, self._on_air_sequence, choice.occurrence.event.id, instant)
			if self._listened(plugin_points.SEQUENCE_START, plugin_points.SEQUENCE_STOP):
				self._told_sequence = plugin_points.sequence_data(
					self.connection, choice.line.sequence, choice.occurrence, instant
				)
				self._tell(plugin_points.SEQUENCE_START, self._told_sequence)

	def _note_events(self, choice: Choice | None, instant: datetime) -> None:
		"""La fin de l'événement à l'antenne, puis le début du nouveau, s'il change : au début d'un passage, ou quand
		une occurrence commence ou cesse de prêter son nom pendant un sonore."""
		if choice is None:
			on_air = None
		else:
			on_air = (choice.lender) or (choice.occurrence)
		previous, self._on_air_occurrence = self._on_air_occurrence, on_air
		same = (previous is not None) and (on_air is not None) and (previous.key == on_air.key)
		if (previous is not None) and (not same):
			self._note(EVENT_END, N_("“{name}”").format(name=previous.event.name), previous.event.id, instant)
			self._tell_end(plugin_points.EVENT_STOP, "_told_event", instant)
		if (choice is None) or (on_air is None) or (same):
			return
		message = _on_air_event(on_air)
		if choice.lender is not None:
			message = N_("{on_air}, lending its name to “{name}”").format(
				on_air=message, name=choice.occurrence.event.name
			)
		self._note(EVENT_START, message, on_air.event.id, instant)
		if self._listened(plugin_points.EVENT_START, plugin_points.EVENT_STOP):
			assert self.connection is not None
			told = plugin_points.event_data(self.connection, on_air, instant)
			told["playing"] = None
			if choice.lender is not None:
				told["playing"] = choice.occurrence.event.id
			self._told_event = told
			self._tell(plugin_points.EVENT_START, told)

	# ─── Points d'extension des plugins (https://github.com/dascritch/machincast/issues/589) ───

	def _listened(self, *points: str) -> bool:
		"""Un plugin est abonné à l'un de ces points : ce qu'ils disent vaut d'être lu."""
		if self.points is None:
			return False
		return any(self.points.subscribers(point) != [] for point in points)

	def _tell(self, point: str, data: dict[str, Any]) -> None:
		"""Prévient les plugins abonnés, sans les attendre ; rien en simulation."""
		if self.points is not None:
			self.points.notify(point, data)

	def _tell_end(self, point: str, attribute: str, instant: datetime) -> None:
		"""La fin de l'événement ou de la séquence dont les plugins ont su le début : ce qu'ils en savent, à l'instant
		de sa fin."""
		told = getattr(self, attribute)
		setattr(self, attribute, None)
		if told is not None:
			self._tell(point, {**told, "instant": iso(instant)})

	def tell_failure(self, error: BaseException) -> None:
		"""La diffusion s'arrête sur une erreur : les plugins le savent, avec elle."""
		self._tell(plugin_points.SERVICE_STOP, {"instant": iso(self.clock.now()), "error": str(error)})

	def _note(self, kind: str, message: str, event: int, instant: datetime) -> None:
		self.airplay_port.record("info", kind, message, instant, event=event)
		if self.publisher is not None:
			self.publisher.announce(kind, message)
		else:
			if self.outputs is not None:
				self.outputs.announce(kind, message)

	def _details(self, choice: Choice, play: Play | None) -> dict[str, Any]:
		"""Le contexte d'un sonore pour la socket d'état (https://github.com/dascritch/machincast/issues/144) :
		l'occurrence de son événement, sa séquence et sa banque ; pour le sonore en cours, le texte que la page
		publique affiche de son passage, masquage appliqué."""
		occurrence = choice.occurrence
		sequence = choice.item.sequence
		sequence_name: str | None = None
		bank_name: str | None = None
		# Sans base (diffusion simulée), les noms et le texte public ne sont pas lus : ils restent vides.
		if self.connection is not None:
			with self.connection.transaction():
				names = queries.sequence_and_bank_names(self.connection, sequence, choice.bank)
			assert names is not None
			sequence_name = names[0]
			bank_name = names[1]
		details: dict[str, Any] = {
			"event_id": occurrence.event.id,
			"event_priority": occurrence.event.priority.value,
			"event_start": iso(occurrence.start),
			"event_end": iso(occurrence.end),
			"sequence": sequence_name,
			"sequence_id": sequence,
			"bank": bank_name,
			"bank_id": choice.bank,
		}
		if (play is not None) and (self.connection is not None):
			from machincast.player.outputs import public_text, read_plays

			lines = read_plays(self.connection, 1, play.id, ongoing_lender=(_lender_id(choice),))
			details["public_text"] = None
			if lines != []:
				details["public_text"] = public_text(lines[0], self._metadata())
		return details

	def _public_text(self, play: Play, choice: Choice) -> str | None:
		"""Ce que la page publique affiche du passage, masquage appliqué (https://github.com/dascritch/machincast/issues/123)."""
		from machincast.player.outputs import public_text, read_plays

		assert self.connection is not None
		lines = read_plays(self.connection, 1, play.id, ongoing_lender=(_lender_id(choice),))
		if lines == []:
			return None
		return public_text(lines[0], self._metadata())

	def _metadata(self) -> Metadata:
		if self.metadata is not None:
			return self.metadata
		if self.outputs is not None:
			return self.outputs.metadata
		return Metadata(hide=False, public_text="")

	def _check_expiries(self, instant: datetime) -> None:
		last = self.checked_expiries
		if (last is None) or (instant - last >= EXPIRY_CHECK):
			self.checked_expiries = instant
			self.airplay_port.expire(instant)


def install_stop() -> threading.Event:
	"""SIGTERM (arrêt du service) et SIGINT (Ctrl-C) demandent l'arrêt de la diffusion, sans l'interrompre en
	plein pas : la boucle le voit à la fin du pas, et arrête proprement."""
	stop = threading.Event()

	def ask(number: int, frame: FrameType | None) -> None:
		stop.set()

	signal.signal(signal.SIGTERM, ask)
	signal.signal(signal.SIGINT, ask)
	return stop


def air(
	broadcast: Broadcast, stop: threading.Event, pause: float = PAUSE, alive: Callable[[], None] = lambda: None
) -> None:
	"""Fait tourner la diffusion jusqu'à la demande d'arrêt, puis l'arrête proprement. alive donne signe de vie, à chaque
	pas.

	Sur une erreur (base de données perdue, par exemple), la sortie est coupée, la socket d'état fermée et effacée,
	pour que l'interface voie aussitôt l'arrêt (https://github.com/dascritch/machincast/issues/187), et l'erreur
	remonte.
	"""
	broadcast.start()
	try:
		while not stop.is_set():
			broadcast.step()
			alive()
			stop.wait(pause)
	except BaseException as error:
		if broadcast.engine is not None:
			broadcast.engine.cut()
		broadcast.tell_failure(error)
		if broadcast.state is not None:
			broadcast.state.shut_down()
		raise
	broadcast.halt()

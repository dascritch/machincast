"""Les données de la boucle de diffusion (https://github.com/dascritch/machincast/issues/440) : ce que le moteur doit
savoir d'un sonore (Parameters, read_parameters), le sonore en cours (Playback), le prochain (Reserve), ceux prévus
(Planned, Preload) et la sonde d'un stream tombé (Probe). machincast.player.broadcast les assemble."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any

import psycopg
from psycopg.rows import TupleRow

from machincast.configuration import Crossfades
from machincast.conversion import integer_or_none, text_or_none
from machincast.i18n import N_
from machincast.player import queries
from machincast.player.rundown import Choice, Cutoff, Ongoing
from machincast.player.saving import Play
from machincast.shared import crossfade_peak
from machincast.shared.fades import Placement, chosen, crossfade, points, put, receding
from machincast.shared.feed_access import Authentication, fallback_urls, read_authentication, without_key
from machincast.shared.grid import Priority
from machincast.shared.result import Err, Ok

if TYPE_CHECKING:
	from machincast.player.engine import PlaybackTrack

log = logging.getLogger(__name__)

PRIORITIES = {
	Priority.BREAKING: N_("breaking"),
	Priority.SPECIAL: N_("special"),
	Priority.SHOW: N_("show"),
	Priority.BACKGROUND_PROGRAMMING: N_("background programming"),
	Priority.FALLBACK: N_("fallback"),
}
WITHOUT_DEFECTS = Crossfades()
"""Une configuration sans crossfades par défaut."""
CUTOFF_HORIZON = timedelta(hours=12)
"""Jusqu'où chercher l'événement qui coupera un sonore de durée inconnue, un stream
(https://github.com/dascritch/machincast/issues/169)."""


@dataclass(frozen=True)
class Parameters:
	"""Ce que le moteur audio doit savoir d'un sonore."""

	duration: timedelta | None
	start_crossfade: timedelta
	end_crossfade: timedelta
	stream: bool = False
	address: str | None = None
	"""Adresse d'un stream : directe, ou celle de son feed."""
	location: str | None = None
	"""Chemin du fichier, ou adresse du stream, comme dans l'airplay
	(https://github.com/dascritch/machincast/issues/23)."""
	fallback: int | None = None
	"""Événement de secours d'un stream."""
	artist: str | None = None
	title: str | None = None
	offset: timedelta | None = None
	"""Sonore rogné par la détection de silence (https://github.com/dascritch/machincast/issues/146) : d'où part la
	lecture du fichier, selon la position de son fade-in (https://github.com/dascritch/machincast/issues/234) ; sa durée
	est alors celle de la partie jouée. None : joué en entier."""
	departure_volume: float = 0.0
	"""Volume au début de la lecture, quand le fade-in déborde avant le début du fichier ; 0 sinon."""
	arrival_volume: float = 0.0
	"""Volume à la fin de la lecture, quand le fade-out déborde après la fin du fichier ; 0 sinon."""
	buffer: timedelta | None = None
	"""Mémoire tampon du stream d'un feed (https://github.com/dascritch/machincast/issues/351) ; None sinon."""
	authentication: Authentication | None = None
	"""L'authentification du feed du stream, son secret déchiffré (https://github.com/dascritch/machincast/issues/804) ;
	None sans elle."""
	fallback_urls: tuple[str, ...] = ()
	"""Les adresses de secours du feed du stream (https://github.com/dascritch/machincast/issues/805)."""


PRELOAD = timedelta(seconds=30)
"""Le stream d'un feed se charge, muet, cette avance avant de prendre l'antenne
(https://github.com/dascritch/machincast/issues/351) : sa mémoire tampon est pleine quand il commence, sans blanc."""


@dataclass
class Preload:
	"""La voie muette du prochain sonore, un stream de feed, qui se charge avant de prendre l'antenne."""

	sound: int
	track: PlaybackTrack


@dataclass
class Playback:
	"""Un sonore sur la sortie : son choix, sa voie et son passage dans l'airplay."""

	choice: Choice
	parameters: Parameters
	track: PlaybackTrack
	play: Play
	following_requested: bool = False
	"""L'ordonnanceur a déjà donné le sonore suivant, au début du crossfade de fin."""
	entering: tuple[Choice, Parameters] | None = None
	"""Le sonore qui suit, donné au début du fondu de sortie, et qui attend son propre fade-in pour démarrer
	(https://github.com/dascritch/machincast/issues/823)."""
	announced: Reserve | None = None
	"""Le sonore qui suit, tel que la socket d'état l'annonce tant qu'il n'a pas démarré : la réserve est vidée quand
	l'ordonnanceur le donne, et il ne devait pas disparaître de la droite de l'onglet Antenne
	(https://github.com/dascritch/machincast/issues/955)."""
	off: bool = False
	"""La voie s'éteint en fondu et s'arrêtera d'elle-même : la fin du passage est normale."""
	details: dict[str, Any] | None = None
	"""Ce que la socket d'état dit de son contexte, lu une fois (Diffusion._details)."""
	cutoff: Cutoff | None = None
	"""L'événement qui le coupera net, cherché à sa réservation (https://github.com/dascritch/machincast/issues/169)."""

	@property
	def ongoing(self) -> Ongoing:
		start = self.play.start
		planned_end = start + ((self.parameters.duration) or (timedelta(0)))
		return Ongoing(self.choice.occurrence, start, planned_end, self.parameters.stream)


@dataclass(frozen=True)
class Reserve:
	"""Prochain sonore, réservé au début du sonore en cours (https://github.com/dascritch/machincast/issues/20)."""

	choice: Choice
	parameters: Parameters
	healthy: bool | None
	"""Indicateur « sain » (spec § 4.6) ; None pour un stream."""
	early: bool = False
	"""Réservé pour après une coupure : seulement annoncé, il sera choisi par la décision prise à la coupure, qui
	consigne ce qu'il faut (https://github.com/dascritch/machincast/issues/169)."""


@dataclass(frozen=True)
class Planned:
	"""Un sonore à venir, après le prochain (https://github.com/dascritch/machincast/issues/228) : engagé, il sera joué
	si rien d'imprévu n'arrive."""

	choice: Choice
	parameters: Parameters
	healthy: bool | None
	cutoff: Cutoff | None
	"""L'événement qui coupe net le sonore précédent, au début duquel celui-ci démarre ; None s'il enchaîne."""
	finished_list: frozenset[tuple[int, datetime | None]]
	"""Occurrences terminées par l'ordonnanceur une fois ce sonore choisi (Ordonnanceur.engager)."""
	details: dict[str, Any] = field(default_factory=dict, compare=False)
	"""Ce que la socket d'état dit de son contexte (Diffusion._details), lu une fois."""
	recorded_list: tuple[dict[str, Any], ...] = field(default=(), compare=False)
	"""Ce que sa décision consignerait, comme un élément sauté : consigné quand il devient le prochain sonore."""


@dataclass
class Probe:
	"""Reconnexion d'un stream tombé : une voie muette, retentée tous les reconnection_delay."""

	choice: Choice
	parameters: Parameters
	next_attempt: datetime
	since: datetime
	"""Heure de la panne."""
	track: PlaybackTrack | None = None
	dead_air: bool = False
	"""Le stream a laissé l'antenne sur un blanc (https://github.com/dascritch/machincast/issues/122) : sa voie,
	gardée ouverte, ne reprend qu'avec du son."""


def read_parameters(
	connection: psycopg.Connection[TupleRow],
	choice: Choice,
	defects: Crossfades = WITHOUT_DEFECTS,
	key: str | None = None,
) -> Parameters:
	"""Ce qu'il faut pour jouer le sonore choisi. Ses crossfades suivent les règles de la banque qui l'a fourni
	(https://github.com/dascritch/machincast/issues/143), puis, s'il n'en a pas de paramétré, les crossfades par défaut
	de la configuration (https://github.com/dascritch/machincast/issues/145). Un fichier qui active la détection de
	silence, ou fourni par une banque qui l'active, est joué sans ses silences détectés
	(https://github.com/dascritch/machincast/issues/146, machincast.shared.fades.put). Le stream d'un feed a son
	authentification, son secret déchiffré par la clé parameters.key (https://github.com/dascritch/machincast/issues/804) ;
	une clé qui ne le déchiffre pas le laisse vide, et le serveur refusera le flux."""
	with connection.transaction():
		line = queries.playing_parameters(connection, choice.bank, choice.sound)
	if line is None:
		return Parameters(None, timedelta(0), timedelta(0))
	duration, start, end, sound_type, address, fallback, artist, title, location, *remainder = line
	detection, detected_start, detected_end, start_rule, bank_start, end_rule, bank_end, buffer, properties, *own = (
		remainder
	)
	sound_properties, bank_properties, edited_fields = own
	authentication = None
	match read_authentication(connection, properties, key):
		case Ok(value=value):
			authentication = value
		case Err(error=error):
			log.warning(str(error))
			authentication = without_key(properties)
	start_crossfade = crossfade(start, start_rule, bank_start, defects.start)
	end_crossfade = crossfade(end, end_rule, bank_end, defects.end)
	peaks = crossfade_peak.limited(
		sound_properties, bank_properties, defects.peak_limit, start_crossfade, end_crossfade
	)
	start_crossfade, end_crossfade = peaks.start, peaks.end
	entry, output = chosen(sound_properties, defects.entry, defects.output)
	# Sans durée connue (un stream), les crossfades restent tels quels.
	manual = ("detected_start" in ((edited_fields) or ([])), "detected_end" in ((edited_fields) or ([])))
	placement = Placement(timedelta(0), None, start_crossfade, 0.0, end_crossfade, 0.0)
	played_duration = None
	if isinstance(duration, timedelta):
		placement = put(
			duration,
			_interval(detected_start),
			_interval(detected_end),
			without_silences=(detection is True) and (sound_type == "file"),
			start_crossfade=start_crossfade,
			end_crossfade=end_crossfade,
			entry=entry,
			output=output,
			first_peak=peaks.first,
			last_peak=peaks.last,
			manual_start=manual[0],
			manual_end=manual[1],
			own_points=points(sound_properties),
			recede=receding(defects.recede, sound_properties, manual),
		)
		played_duration = placement.duration
	return Parameters(
		played_duration,
		placement.entry_fade,
		placement.output_fade,
		stream=sound_type == "stream",
		address=text_or_none(address),
		fallback=integer_or_none(fallback),
		artist=text_or_none(artist),
		title=text_or_none(title),
		location=text_or_none(location),
		offset=placement.offset,
		departure_volume=placement.departure,
		arrival_volume=placement.arrival,
		buffer=_interval(buffer),
		authentication=authentication,
		fallback_urls=fallback_urls(properties),
	)


def _interval(value: object) -> timedelta | None:
	if isinstance(value, timedelta):
		return value
	return None

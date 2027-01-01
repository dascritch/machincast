"""Position des fondus par rapport aux silences détectés (https://github.com/dascritch/machincast/issues/234,
spec § 5.1).

Un sonore joué sans ses silences détectés (https://github.com/dascritch/machincast/issues/146) ne commence plus
forcément à son début détecté, ni ne s'arrête à sa fin détectée : ses fondus se placent par rapport à eux.

- Le fade-in « commence », « est en cours » ou « se termine » au début détecté : il part du début détecté, de la
  moitié de sa durée avant lui, ou de toute sa durée avant lui. Par défaut, il se termine au début détecté : le son
  arrive à plein volume.
- Le fade-out « commence », « est en cours » ou « se termine » à la fin détectée : il part de la fin détectée, de la
  moitié de sa durée avant elle, ou de toute sa durée avant elle. Par défaut, il commence à la fin détectée : le son va
  à plein volume jusqu'à sa fin, et s'éteint sur le silence qui suit.

La lecture va du début du fade-in à la fin du fade-out : elle s'étend dans les silences d'autant que les fondus y
débordent. Un fondu qui sortirait du fichier n'est pas joué hors du fichier : la lecture commence, ou s'arrête, au
bord du fichier, au volume qu'aurait le fondu à cet instant, comme s'il avait déjà commencé. Le fondu qui reste dans
le fichier garde sa pente. Un réglage (Recede, https://github.com/dascritch/machincast/issues/1287) fait plutôt reculer
ce fondu dans le son, de ce qui le ferait sortir du fichier : il garde alors sa durée. Un sonore joué avec ses silences l'est en entier, ses fondus aux bouts du fichier ; des
silences qui ne laissent rien du sonore sont ignorés, comme pour le rognage.
"""

from bisect import bisect_right
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from typing import Any, Literal, cast

from machincast.i18n import _

Position = Literal["starts", "ongoing", "ends"]
POSITIONS: tuple[Position, ...] = ("starts", "ongoing", "ends")
"""Les positions d'un fondu, telles qu'elles s'écrivent dans la configuration (crossfades.fade_in_position et
position_sortie)."""
LABELS: dict[Position, str] = {"starts": _("starts"), "ongoing": _("is ongoing"), "ends": _("ends")}
"""Ce que dit chaque position, dans « le fade-in se termine au début détecté »."""
DEFAULT_ENTRY: Position = "ends"
DEFAULT_OUTPUT: Position = "starts"
ADVANCE: dict[Position, float] = {"starts": 0.0, "ongoing": 0.5, "ends": 1.0}
"""La part du fondu qui précède le silence détecté : rien s'il y commence, la moitié s'il y est en cours, tout s'il s'y
termine."""


Recede = Literal["always", "unless_edited", "never"]
"""Quand un fondu recule dans le son, si le silence où il se joue est trop court pour lui
(https://github.com/dascritch/machincast/issues/1287)."""
RECEDE_LABELS: dict[Recede, str] = {
	"always": _("always"),
	"unless_edited": _("except for manual editing"),
	"never": _("never"),
}
DEFAULT_RECEDE: Recede = "never"


ENTRY_KEY = "fade_in_position"
OUTPUT_KEY = "fade_out_position"
"""Les clés de la position d'un fondu dans les propriétés d'un sonore (https://github.com/dascritch/machincast/issues/823),
sans nouvelle colonne."""


def _position(properties: Mapping[str, Any] | None, key: str, default: Position) -> Position:
	"""La position propre du sonore, si c'en est une ; sinon celle de la configuration."""
	own = ((properties) or ({})).get(key)
	if own in POSITIONS:
		return cast(Position, own)
	return default


POINT_ENTRY_KEY = "fade_in_point"
POINT_OUTPUT_KEY = "fade_out_point"
"""Les clés du point d'un fondu, en secondes, dans les propriétés d'un sonore (https://github.com/dascritch/machincast/issues/823),
sans nouvelle colonne : celui du fade-in se compte depuis le début du fichier, celui du fade-out depuis sa fin."""


def fade_point(position: float, seconds: float, where: Position, *, entry: bool, duration: float) -> float:
	"""Le point d'un fondu qui finit (fade-in) ou commence (fade-out) à cette position du fichier, selon la position
	du fondu (https://github.com/dascritch/machincast/issues/937) : depuis le début du fichier pour le fade-in, depuis
	sa fin pour le fade-out."""
	advance = ADVANCE[where]
	if entry:
		return max(0.0, position - seconds * (1 - advance))
	return max(0.0, duration - position - seconds * advance)


def points(properties: Mapping[str, Any] | None) -> tuple[timedelta | None, timedelta | None]:
	"""Les points propres du fade-in et du fade-out d'un sonore ; None : le fondu se place autour du silence détecté."""
	own = (properties) or ({})
	return _point(own.get(POINT_ENTRY_KEY)), _point(own.get(POINT_OUTPUT_KEY))


def receding(
	rule: Recede, properties: Mapping[str, Any] | None, manual: tuple[bool, bool] = (False, False)
) -> tuple[bool, bool]:
	"""Si le fade-in, et le fade-out, reculent dans le son faute de silence. manual : le début, et la fin, de la lecture sont
	réglés à la main ; le point et la position propres d'un fondu le sont aussi."""
	own = (properties) or ({})
	entry = (own.get(ENTRY_KEY), own.get(POINT_ENTRY_KEY))
	output = (own.get(OUTPUT_KEY), own.get(POINT_OUTPUT_KEY))
	edited = (manual[0]) or (entry != (None, None)), (manual[1]) or (output != (None, None))
	recedes = {"always": (True, True), "unless_edited": (not edited[0], not edited[1]), "never": (False, False)}
	return recedes[rule]


def _point(value: object) -> timedelta | None:
	if value is None:
		return None
	return timedelta(seconds=float(str(value)))


def chosen(properties: Mapping[str, Any] | None, entry: Position, output: Position) -> tuple[Position, Position]:
	"""Les positions du fade-in et du fade-out d'un sonore : les siennes (properties → fade_in_position et
	fade_out_position), sinon celles de la configuration. Une valeur inconnue est ignorée."""
	return _position(properties, ENTRY_KEY, entry), _position(properties, OUTPUT_KEY, output)


@dataclass(frozen=True)
class Placement:
	"""La partie du fichier que la diffusion joue, et ses fondus. Les fondus sont ceux qui restent dans le fichier."""

	duration: timedelta
	"""La durée jouée."""
	offset: timedelta | None
	"""Où la lecture commence dans le fichier ; None : le fichier est joué en entier."""
	entry_fade: timedelta
	departure: float
	"""Volume au début de la lecture : 0, sauf si le fade-in déborde avant le début du fichier."""
	output_fade: timedelta
	arrival: float
	"""Volume à la fin de la lecture : 0, sauf si le fade-out déborde après la fin du fichier."""

	@property
	def start(self) -> timedelta:
		"""Où la lecture commence dans le fichier."""
		return (self.offset) or (timedelta(0))


def _entry_fade(
	reference: timedelta, fade: timedelta, position: Position, first_peak: timedelta | None, earliest: timedelta
) -> tuple[timedelta, timedelta]:
	"""Où le fade-in commence et finit, en secondes du fichier : placé selon sa position par rapport au point de
	référence, pas avant earliest, puis décalé pour finir avant le premier pic de dynamique
	(https://github.com/dascritch/machincast/issues/823), sans changer sa durée."""
	begins = max(earliest, reference - fade * ADVANCE[position])
	ends = begins + fade
	if (first_peak is None) or (fade <= timedelta(0)):
		return begins, ends
	ends = min(ends, first_peak)
	return ends - fade, ends


def _output_fade(
	reference: timedelta,
	fade: timedelta,
	position: Position,
	duration: timedelta,
	last_peak: timedelta | None,
	latest: timedelta,
) -> tuple[timedelta, timedelta]:
	"""Où le fade-out commence et finit, en secondes du fichier : placé selon sa position par rapport au point de
	référence, pas après latest, puis décalé pour commencer après le dernier pic de dynamique, compté depuis la fin du
	fichier (https://github.com/dascritch/machincast/issues/823), sans changer sa durée."""
	ends = min(latest, reference - fade * ADVANCE[position] + fade)
	begins = ends - fade
	if (last_peak is None) or (fade <= timedelta(0)):
		return begins, ends
	begins = max(begins, duration - last_peak)
	return begins, begins + fade


def put(
	duration: timedelta,
	detected_start: timedelta | None,
	detected_end: timedelta | None,
	*,
	without_silences: bool,
	start_crossfade: timedelta,
	end_crossfade: timedelta,
	entry: Position = DEFAULT_ENTRY,
	output: Position = DEFAULT_OUTPUT,
	first_peak: timedelta | None = None,
	last_peak: timedelta | None = None,
	manual_start: bool = False,
	manual_end: bool = False,
	own_points: tuple[timedelta | None, timedelta | None] = (None, None),
	recede: tuple[bool, bool] = (False, False),
) -> Placement:
	"""La lecture d'un fichier de cette durée, et ses fondus. without_silences : le sonore est joué sans ses silences
	détectés ; un côté sans silence détecté (None) a son silence nul. La fin détectée se compte depuis la fin du
	fichier. first_peak : l'instant du premier pic de dynamique depuis le début du fichier ; last_peak : celui du dernier
	pic, compté depuis la fin. Un fondu ne les recouvre pas : il est décalé, sans changer de durée
	(https://github.com/dascritch/machincast/issues/823). manual_start et manual_end : le silence de ce côté est réglé à
	la main ; la lecture ne s'étend alors pas dans ce silence, et le fondu qui y débordait commence, ou finit, au volume
	qu'il aurait à cet instant ; sinon la lecture s'étend pour jouer le fondu en entier. own_points : les points propres du
	sonore (points) ; un fondu se place alors autour de son point, selon sa position, même sans silence retiré. recede : le
	fade-in, et le fade-out, reculent dans le son (receding) de ce qui les ferait sortir du fichier, ou de la lecture réglée à
	la main."""
	start = (detected_start) or (timedelta(0))
	end = duration - ((detected_end) or (timedelta(0)))
	trimmed = (without_silences) and (end > start)
	chosen_positions = (entry, output)
	if not trimmed:
		start, end, entry, output = timedelta(0), duration, "starts", "ends"
		manual_start = manual_end = False
	entry_point, output_point = own_points
	if entry_point is not None:
		start, entry, manual_start = entry_point, chosen_positions[0], False
	if output_point is not None:
		end, output, manual_end = duration - output_point, chosen_positions[1], False
	# Sans recul, la limite est hors d'atteinte : un fondu ne déborde jamais du fichier de plus que sa durée.
	earliest = {True: start * manual_start, False: -start_crossfade}[recede[0]]
	latest = {True: duration - (duration - end) * manual_end, False: duration + end_crossfade}[recede[1]]
	entry_begins, entry_ends = _entry_fade(start, start_crossfade, entry, first_peak, earliest)
	output_begins, output_ends = _output_fade(end, end_crossfade, output, duration, last_peak, latest)
	playback = max(timedelta(0), entry_begins)
	stop = min(duration, output_ends)
	if manual_start:
		playback = max(playback, start)
	if manual_end:
		stop = min(stop, end)
	offset: timedelta | None = playback
	if (playback == timedelta(0)) and (stop == duration):
		offset = None
	return Placement(
		duration=stop - playback,
		offset=offset,
		entry_fade=max(timedelta(0), entry_ends - playback),
		departure=_share(playback - entry_begins, start_crossfade),
		output_fade=max(timedelta(0), stop - output_begins),
		arrival=_share(output_ends - stop, end_crossfade),
	)


def _share(passes: timedelta, fade: timedelta) -> float:
	"""La part d'un fondu déjà passée hors du fichier, de 0 à 1 : le volume où il en est, à l'entrée comme à la
	sortie, puisque l'un monte et l'autre descend sur la même pente."""
	if fade <= timedelta(0):
		return 0.0
	return min(1.0, max(0.0, passes / fade))


NO_CROSSFADE = timedelta(0)


def crossfade(of_sound: object, rule: object, of_the_bank: object, default: timedelta | None = None) -> timedelta:
	"""Le crossfade retenu, d'un côté : celui que la banque impose ; sinon celui du sonore, s'il est paramétré
	(0 seconde en est un) ; sinon celui que la banque applique à défaut ; sinon celui de la configuration ; sinon
	aucun. Sans banque, la règle est None (https://github.com/dascritch/machincast/issues/145)."""
	bank = NO_CROSSFADE
	if isinstance(of_the_bank, timedelta):
		bank = of_the_bank
	if rule == "forced":
		return bank
	if isinstance(of_sound, timedelta):
		return of_sound
	if rule == "default":
		return bank
	return (default) or (NO_CROSSFADE)


def envelope(
	duration: timedelta | None,
	start_crossfade: timedelta,
	end_crossfade: timedelta,
	departure: float = 0.0,
	arrival: float = 0.0,
) -> list[tuple[timedelta, float]]:
	"""Points du volume au fil du sonore, reliés par des droites : montée, plein volume, extinction. Un fade-in qui a
	commencé avant le fichier part du volume depart ; un fade-out qui finit après lui s'arrête au volume arrivee
	(https://github.com/dascritch/machincast/issues/234)."""
	points: list[tuple[timedelta, float]] = []
	if start_crossfade > timedelta(0):
		points += [(timedelta(0), departure), (start_crossfade, 1.0)]
	else:
		points.append((timedelta(0), 1.0))
	if (duration is not None) and (end_crossfade > timedelta(0)):
		points += [(max(duration - end_crossfade, points[-1][0]), 1.0), (duration, arrival)]
	return points


Volumes = tuple[tuple[timedelta, float], ...]
"""L'enveloppe de volume d'une voie : des instants depuis son début, reliés par des droites."""


def volume_at(points: Volumes, instant: timedelta) -> float:
	"""Le volume de l'enveloppe à cet instant ; avant son premier point, ou après le dernier, le volume de ce point."""
	rank = bisect_right(points, instant, key=lambda point: point[0])
	(start, low), (end, high) = points[max(rank - 1, 0)], points[min(rank, len(points) - 1)]
	if start == end:
		return high
	return low + (high - low) * ((instant - start) / (end - start))


def faded(points: Volumes, instant: timedelta, target: float, duration: timedelta) -> Volumes:
	"""L'enveloppe d'une voie dont le volume va, à partir de cet instant, à target pendant la durée. Ce qui a déjà été joué ne
	change pas."""
	played = tuple(point for point in points if point[0] < instant)
	return (*played, (instant, volume_at(points, instant)), (instant + duration, target))


def overlay(outgoing_end_crossfade: timedelta, incoming_start_crossfade: timedelta) -> bool:
	"""Deux sonores ne se superposent que si chacun a son crossfade, de fin pour l'un, de début pour l'autre."""
	return (outgoing_end_crossfade > timedelta(0)) and (incoming_start_crossfade > timedelta(0))


def sequencing(duration: timedelta, end_crossfade: timedelta, following_start_crossfade: timedelta) -> timedelta:
	"""Après combien de temps le sonore suivant démarre : s'ils se superposent, à la fin moins sa montée, au plus tôt au
	début du fondu de sortie (https://github.com/dascritch/machincast/issues/823)."""
	if overlay(end_crossfade, following_start_crossfade):
		return max(timedelta(0), duration - min(end_crossfade, following_start_crossfade))
	return duration


def entry_fade(previous_end_crossfade: timedelta, start_crossfade: timedelta) -> timedelta:
	"""Durée de la montée du sonore entrant : son crossfade de début s'il se superpose au précédent, sinon rien."""
	if not overlay(previous_end_crossfade, start_crossfade):
		return timedelta(0)
	return start_crossfade

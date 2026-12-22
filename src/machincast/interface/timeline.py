"""Frise de la pré-écoute d'un fichier (https://github.com/dascritch/machincast/issues/224, spec § 8.3).

La frise remplace la barre de position de la pré-écoute d'un fichier. Elle s'étend sur toute la durée du fichier :

- Plan : ce que l'antenne fera du fichier, d'après la base. Ses silences détectés (detected_start, detected_end,
  https://github.com/dascritch/machincast/issues/146), retirés s'il active la détection ; la partie jouée et ses
  fondus, placés autour des silences comme la diffusion les place (machincast.shared.fades.put, selon les positions
  des fondus, https://github.com/dascritch/machincast/issues/234) ; ses crossfades, ceux des préférences pour un
  crossfade non paramétré (machincast.shared.fades.crossfade), et le volume de l'écoute comme à l'antenne, le
  long de l'enveloppe de la diffusion (machincast.shared.fades.envelope). Ouverte depuis une fiche, la pré-écoute
  ne connaît pas la banque par laquelle passera le sonore : ses règles n'y figurent pas ; l'onglet Antenne les connaît.
- FormeDOnde : la forme d'onde, calculée en tâche de fond par un pipeline GStreamer à part (uridecodebin, level,
  fakesink sans synchronisation : aussi vite que le décodage). Le minuteur de la pré-écoute relève son bus : rien ne
  bloque l'interface, et la forme apparaît au fil du décodage. Le fichier n'est que lu.
  Quand un plugin teinte la forme d'onde (machincast.interface.wave_tint, https://github.com/dascritch/machincast/issues/807),
  le pipeline passe aussi par l'élément « spectrum » : le niveau de chaque bande de fréquences qu'il demande, par FFT.
- Frise : le dessin. La forme d'onde, les silences hachurés (hachures pleines s'ils sont retirés à l'antenne, pâles
  s'ils y sont joués), les fondus en rampes, la tête de lecture. Un clic, ou un glissement relâché, demande une position
  (placee) ; au clavier, les flèches déplacent d'une seconde. L'infobulle nomme la zone sous la souris, ou l'instant.
  Des curseurs, « Début » et « Fin » (show_sliders), se glissent à la souris, même sur une frise qui n'est pas
  interactive : la fiche d'un sonore y règle ses silences détectés (https://github.com/dascritch/machincast/issues/330).
  Sur l'onglet Antenne, ils sont seulement montrés : locked les rend insaisissables
  (https://github.com/dascritch/machincast/issues/934).
  Le début ne passe jamais après la fin, ni la fin avant le début (moved_slider).
"""

import collections
import dataclasses
import functools
import logging
import math
import re
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from typing import Any, Literal

import gi

gi.require_version("Gst", "1.0")
import numpy  # noqa: E402
import psycopg  # noqa: E402
from gi.repository import Gst  # noqa: E402
from psycopg.rows import TupleRow  # noqa: E402
from PySide6.QtCore import QEvent, QObject, QPointF, QRectF, Qt, QThreadPool, Signal  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
	QBrush,
	QColor,
	QFont,
	QHelpEvent,
	QImage,
	QKeyEvent,
	QMouseEvent,
	QPainter,
	QPaintEvent,
	QPalette,
	QPen,
	QPolygonF,
)
from PySide6.QtWidgets import QSizePolicy, QToolTip, QWidget  # noqa: E402

from machincast.configuration import Crossfades  # noqa: E402
from machincast.i18n import _, decimal  # noqa: E402
from machincast.interface import cartouche, states, wave_tint  # noqa: E402
from machincast.interface.queries import sounds as queries  # noqa: E402
from machincast.interface.waveform_cache import NO_CACHE, Measures, WaveformCache  # noqa: E402
from machincast.shared.crossfade_peak import gain as applied_gain  # noqa: E402
from machincast.shared.crossfade_peak import limited  # noqa: E402
from machincast.shared.fades import (  # noqa: E402
	DEFAULT_ENTRY,
	DEFAULT_OUTPUT,
	LABELS,
	Placement,
	Position,
	chosen,
	crossfade,
	envelope,
	points,
	put,
)

APPROACH = 5.0
"""Secondes avant le fondu de sortie où « Fin jouée » place la lecture : de quoi entendre l'enchaînement arriver."""
PEAKS = 1500
"""Nombre de mesures de la forme d'onde sur tout le fichier : bien plus que de points sur la largeur de la frise."""
MINIMAL_STEP = 0.01
"""Secondes de la plus courte mesure de la forme d'onde, celle des fichiers courts."""
STEP_WITHOUT_DURATION = 0.05
"""Secondes d'une mesure, quand la durée du fichier n'est pas connue."""
READ_BUDGET = 0.02
"""Secondes que la relève des mesures d'une forme d'onde prend au plus à chaque fois : plus long, l'interface semble figée."""
KEPT_IMAGES = 4
"""Images de formes d'onde finies que les frises se passent : celle du sonore qui passe de « prochain » à « en cours »
sur l'onglet Antenne n'est pas redessinée (https://github.com/dascritch/machincast/issues/957)."""
STRETCHABLE_WIDTH = 10
"""Points d'écart de largeur au plus, entre deux frises, pour qu'une image déjà dessinée soit étirée plutôt que redessinée."""
HEAD_SIZES = {False: (2.0, 5.0), True: (5.0, 8.0)}
"""Épaisseur du trait et demi-largeur du triangle de la tête de lecture, ordinaire ou mise en évidence."""
REFRESH_EVERY = 60.0
"""Secondes de sonore que la forme d'onde mesure entre deux rafraîchissements de la frise pendant son calcul : environ
60 pour un sonore d'une heure (https://github.com/dascritch/machincast/issues/953)."""
SPECTRUM_RATE = 48000
"""Hertz d'échantillonnage où se mesure le spectre : sa moitié, 24 kHz, couvre toutes les bandes demandées."""
SPECTRUM_BANDS = 385
"""Bandes de l'élément « spectrum » : 384 intervalles de 62,5 Hz sur 24 kHz, le premier centré sur le continu."""
SPECTRUM_THRESHOLD = -90
"""Décibels sous lesquels l'élément « spectrum » ne mesure plus rien : une bande vide en donne autant."""
SPECTRUM_MAGNITUDE = re.compile(r"magnitude=\(float\)\{([^}]*)\}")
"""La liste des magnitudes d'un message « spectrum », dans son texte : PyGObject ne sait pas lire un GstValueList."""
HEIGHT = 72
"""Points de la frise en hauteur."""
UNAVAILABLE = _("Waveform unavailable:")
log = logging.getLogger(__name__)
LEGEND_MARGIN = cartouche.MARGIN
"""Points autour du texte de la légende, sur son fond : celui d'un cartouche
(https://github.com/dascritch/machincast/issues/793)."""
COUNTER_RUN = cartouche.COUNTER_RUN
COUNTER_SCALE = cartouche.COUNTER_SCALE
SLIDER_SOCKET_JACK = 6
"""Points de part et d'autre d'un curseur où la souris le prend."""
SLIDER_NAME_GAP = 4
SLIDER_NAME_MARGIN = 3
"""Points entre le nom d'un curseur et son trait, puis entre ce nom et le bord de son fond."""
SLIDER_NAMES = {
	"start": _("Start"),
	"end": _("End"),
	"fade_in": _("Fade-in end"),
	"fade_out": _("Fade-out start"),
}
LEFT_NAMES = ("end", "fade_in")
"""Les curseurs dont le nom se lit à gauche du trait."""
BRACKET_NAMES = ("start", "end")
"""Les bornes de la lecture se dessinent en grands crochets rouges, pour les distinguer des curseurs des fades."""
SLIDER_ROWS = (BRACKET_NAMES, ("fade_in", "fade_out"))
"""Les noms des curseurs sur deux rangs, les bornes au-dessus : au même endroit, comme sans silence détecté, ils ne se
recouvrent pas (https://github.com/dascritch/machincast/issues/978)."""
SLIDER_NAME_BOTTOM = 12
"""Points sous le rang du bas, la place des poignées."""
BRACKET_COLOUR = QColor("#d32f2f")
BRACKET_ARM = 9.0
"""La longueur des branches d'un crochet, en pixels."""
BRACKET_WIDTH = 3.0
Hatching = Literal["full", "pale", "none"]


def seconds(value: float) -> str:
	"""« 0,50 s »."""
	return decimal(f"{value:.2f} s")


def instant(value: float) -> str:
	"""« 0:01,50 », ou « 1:02:03,25 » au-delà d'une heure : au centième de seconde, à la décimale de la langue
	(https://github.com/dascritch/machincast/issues/768)."""
	hundredths = round(max(0.0, value) * 100)
	whole_list, rest = divmod(hundredths, 100)
	hours, whole_list = divmod(whole_list, 3600)
	minutes, units = divmod(whole_list, 60)
	if hours > 0:
		return decimal(f"{hours}:{minutes:02d}:{units:02d}.{rest:02d}")
	return decimal(f"{minutes}:{units:02d}.{rest:02d}")


@dataclass(frozen=True)
class Area:
	"""Une zone de la frise, en secondes du fichier."""

	name: str
	start: float
	end: float
	hatching: Hatching
	tooltip: str


@dataclass(frozen=True)
class Plan:
	"""Ce que l'antenne fera du fichier : ses silences, sa partie jouée, ses crossfades. Durées en secondes."""

	duration: float
	start_silence: float | None = None
	"""Silence détecté au début ; None : aucun de ce côté."""
	end_silence: float | None = None
	"""Silence détecté à la fin, compté depuis la fin du fichier ; None : aucun de ce côté."""
	removed_silences: bool = False
	"""Le sonore active la détection de silence : ses silences ne sont pas joués."""
	start_crossfade: float = 0.0
	end_crossfade: float = 0.0
	start_origin: str | None = None
	"""D'où vient le crossfade de début, quand ce n'est pas du sonore : « défaut », les préférences, ou la banque
	(« imposé par la banque », « de la banque »). None : celui du sonore, ou aucun."""
	end_origin: str | None = None
	audited: bool = True
	"""Un audit complet a mesuré ses silences (audited_at)."""
	entry_position: Position = DEFAULT_ENTRY
	"""Où le fade-in se place par rapport au début détecté, pour un sonore joué sans ses silences
	(https://github.com/dascritch/machincast/issues/234)."""
	output_position: Position = DEFAULT_OUTPUT
	"""Où le fade-out se place par rapport à la fin détectée, de même."""
	first_peak: float | None = None
	"""L'instant du premier pic de dynamique, depuis le début du fichier : le fade-in finit avant lui
	(https://github.com/dascritch/machincast/issues/823)."""
	last_peak: float | None = None
	"""L'instant du dernier pic de dynamique, depuis la fin du fichier : le fade-out commence après lui."""
	manual_start: bool = False
	"""Le silence du début est réglé à la main : la lecture ne s'étend pas dedans."""
	manual_end: bool = False
	"""Le silence de la fin est réglé à la main, de même."""
	entry_point: float | None = None
	"""Le point propre du fade-in, depuis le début du fichier ; None : le début détecté
	(https://github.com/dascritch/machincast/issues/823)."""
	output_point: float | None = None
	"""Le point propre du fade-out, depuis la fin du fichier ; None : la fin détectée."""
	gain: float = 0.0
	"""Le gain appliqué au sonore, en dB, que range le plugin de normalisation du niveau
	(https://github.com/dascritch/machincast/issues/934) ; 0 sans lui."""

	def sliders(self) -> dict[str, float]:
		"""Les curseurs de la frise : le début et la fin joués, où finit le fade-in, où commence le fade-out
		(https://github.com/dascritch/machincast/issues/934)."""
		found = {}
		if self.start_silence is not None:
			found["start"] = self.start_silence
		if self.end_silence is not None:
			found["end"] = self.duration - self.end_silence
		entry, output = self.fades()
		if entry is not None:
			found["fade_in"] = entry[1]
		if output is not None:
			found["fade_out"] = output[0]
		return found

	def placement(self) -> Placement:
		"""La lecture et ses fondus, comme la diffusion les place (machincast.shared.fades.put) : autour des
		silences détectés d'un sonore joué sans eux, selon les positions des fondus
		(https://github.com/dascritch/machincast/issues/234)."""
		return put(
			timedelta(seconds=self.duration),
			_duration(self.start_silence),
			_duration(self.end_silence),
			without_silences=self.removed_silences,
			start_crossfade=timedelta(seconds=self.start_crossfade),
			end_crossfade=timedelta(seconds=self.end_crossfade),
			entry=self.entry_position,
			output=self.output_position,
			first_peak=_duration(self.first_peak),
			last_peak=_duration(self.last_peak),
			manual_start=self.manual_start,
			manual_end=self.manual_end,
			own_points=(_duration(self.entry_point), _duration(self.output_point)),
		)

	def trims(self) -> bool:
		"""Les silences sont retirés à l'antenne : le sonore les active, et ils laissent quelque chose du fichier."""
		start = (self.start_silence) or (0.0)
		end = self.duration - ((self.end_silence) or (0.0))
		return (self.removed_silences) and (end > start)

	def part(self) -> tuple[float, float]:
		"""Début et fin de la partie jouée à l'antenne, en secondes du fichier."""
		placement = self.placement()
		de = placement.start.total_seconds()
		return de, de + placement.duration.total_seconds()

	def _points(self) -> list[tuple[timedelta, float]]:
		placement = self.placement()
		return envelope(
			placement.duration, placement.entry_fade, placement.output_fade, placement.departure, placement.arrival
		)

	def fades(self) -> tuple[tuple[float, float] | None, tuple[float, float] | None]:
		"""Les fondus d'entrée et de sortie, en secondes du fichier, comme l'enveloppe de la diffusion les place, sans
		leur part hors du fichier ; None sans crossfade de ce côté."""
		de, _a = self.part()
		placement = self.placement()
		points = []
		for moment, volume in self._points():
			points.append((de + moment.total_seconds(), volume))
		entry = None
		if placement.entry_fade > timedelta(0):
			entry = (points[0][0], points[1][0])
		output = None
		if placement.output_fade > timedelta(0):
			output = (points[-2][0], points[-1][0])
		return entry, output

	def volumes_to_edges(self) -> tuple[float, float]:
		"""Le volume au début de la lecture, et à sa fin : 0, sauf un fondu qui déborde du fichier."""
		placement = self.placement()
		return placement.departure, placement.arrival

	def areas(self) -> list[Area]:
		"""Les silences et les fondus, dans l'ordre du fichier : silence de début, fondus, silence de fin."""
		hatching: Hatching = "pale"
		sort = _("played on air")
		if self.trims():
			hatching, sort = "full", _("removed on air")
		areas: list[Area] = []
		if (self.start_silence is not None) and (self.start_silence > 0):
			text = _("Start silence: {seconds}, {sort}").format(seconds=seconds(self.start_silence), sort=sort)
			areas.append(Area(_("start silence"), 0.0, self.start_silence, hatching, text))
		entry, output = self.fades()
		if entry is not None:
			text = _(
				"Start crossfade: {seconds}{origin},{position} rising if the previous sound has an end crossfade"
			).format(
				seconds=seconds(self.start_crossfade),
				origin=_origin(self.start_origin),
				position=self._position(self.entry_position, _("at the detected start")),
			)
			areas.append(Area(_("fade in"), entry[0], entry[1], "none", text))
		if output is not None:
			text = _("End crossfade: {seconds}{origin}").format(
				seconds=seconds(self.end_crossfade), origin=_origin(self.end_origin)
			)
			position = self._position(self.output_position, _("at the detected end"))
			if position != "":
				text = f"{text},{position.rstrip(',')}"
			areas.append(Area(_("fade out"), output[0], output[1], "none", text))
		if (self.end_silence is not None) and (self.end_silence > 0):
			text = _("End silence: {seconds}, {sort}").format(seconds=seconds(self.end_silence), sort=sort)
			areas.append(Area(_("end silence"), self.duration - self.end_silence, self.duration, hatching, text))
		return areas

	def _position(self, position: Position, ou: str) -> str:
		"""« se termine au début détecté, » : où le fondu tombe, pour un sonore joué sans ses silences ; rien sinon."""
		if not self.trims():
			return ""
		return f" {LABELS[position]} {ou},"

	def summary(self) -> str:
		"""« Joué à l'antenne : 0:00,50 → 0:01,50 (0:01,00) », et si ses silences n'ont jamais été mesurés, le dire."""
		de, a = self.part()
		text = _("Played on air: {instant} → {instant2} ({instant3})").format(
			instant=instant(de), instant2=instant(a), instant3=instant(a - de)
		)
		if not self.audited:
			text = _("{text} · silences never measured").format(text=text)
		return text

	def start_marker(self) -> float:
		"""Où « Début joué » place la lecture : au début de la partie jouée."""
		return self.part()[0]

	def end_marker(self) -> float:
		"""Où « Fin jouée » place la lecture : APPROCHE secondes avant le fondu de sortie, ou avant la fin de la partie
		jouée sans fondu ; jamais avant son début."""
		de, a = self.part()
		_entry, output = self.fades()
		end = a
		if output is not None:
			end = output[0]
		return max(de, end - APPROACH)

	def volume(self, position: float) -> float:
		"""Le volume de l'écoute comme à l'antenne à cette position du fichier, de 0 à 1 : nul hors de la partie jouée,
		le long de l'enveloppe de la diffusion dedans."""
		de, a = self.part()
		if (position < de) or (position > a):
			return 0.0
		relative = position - de
		points = []
		for moment, point_volume in self._points():
			points.append((moment.total_seconds(), point_volume))
		for (before, since), (after, to) in zip(points, points[1:], strict=False):
			if before <= relative <= after:
				if after == before:
					return to
				return since + (to - since) * (relative - before) / (after - before)
		return points[-1][1]


def _duration(value: float | None) -> timedelta | None:
	if value is None:
		return None
	return timedelta(seconds=value)


def _origin(origin: str | None) -> str:
	if origin is None:
		return ""
	return f" ({origin})"


@dataclass(frozen=True)
class BankRule:
	"""La règle d'un côté des crossfades de la banque qui fournit le sonore (crossfade_rule), et sa durée."""

	rule: str | None = None
	duration: timedelta | None = None


WITHOUT_BANK = BankRule()


def crossfade_origin(of_sound: timedelta | None, bank: BankRule, default: timedelta | None) -> str | None:
	"""D'où vient le crossfade que retient machincast.shared.fades.crossfade, dans le même ordre."""
	if bank.rule == "forced":
		return _("imposed by the bank")
	if of_sound is not None:
		return None
	if bank.rule == "default":
		return _("from the bank")
	if default is not None:
		return _("default")
	return None


def sound_plan(
	duration: timedelta,
	detected_start: timedelta | None,
	detected_end: timedelta | None,
	*,
	detection_silences: bool,
	start_crossfade: timedelta | None,
	end_crossfade: timedelta | None,
	defects: Crossfades,
	audited: bool,
	bank: tuple[BankRule, BankRule] = (WITHOUT_BANK, WITHOUT_BANK),
	properties: tuple[Mapping[str, Any] | None, Mapping[str, Any] | None] = (None, None),
	manual: tuple[bool, bool] = (False, False),
) -> Plan:
	"""Le plan d'un sonore d'après ses colonnes en base. Sans banque, un crossfade non paramétré (None) est celui des
	préférences ; avec, les règles de crossfade de début et de fin de la banque s'appliquent avant, comme à la
	diffusion (https://github.com/dascritch/machincast/issues/230). silence_detection : celle du sonore, ou de sa
	banque. Les fondus se placent selon les positions des préférences
	(https://github.com/dascritch/machincast/issues/234), et ne recouvrent pas les pics de dynamique des propriétés du sonore
	et de sa banque (https://github.com/dascritch/machincast/issues/823) ; manual : le début, et la fin, sont réglés à la main."""

	def optional(value: timedelta | None) -> float | None:
		if value is None:
			return None
		return value.total_seconds()

	start, end = bank
	own = points(properties[0])
	defects = _own_positions(defects, properties[0])
	peaks = limited(
		*properties,
		defects.peak_limit,
		crossfade(start_crossfade, start.rule, start.duration, defects.start),
		crossfade(end_crossfade, end.rule, end.duration, defects.end),
	)
	return Plan(
		duration=duration.total_seconds(),
		start_silence=optional(detected_start),
		end_silence=optional(detected_end),
		removed_silences=detection_silences,
		start_crossfade=peaks.start.total_seconds(),
		end_crossfade=peaks.end.total_seconds(),
		start_origin=crossfade_origin(start_crossfade, start, defects.start),
		end_origin=crossfade_origin(end_crossfade, end, defects.end),
		audited=audited,
		entry_position=defects.entry,
		output_position=defects.output,
		first_peak=optional(peaks.first),
		last_peak=optional(peaks.last),
		manual_start=manual[0],
		manual_end=manual[1],
		entry_point=optional(own[0]),
		output_point=optional(own[1]),
		gain=applied_gain(properties[0] or {}),
	)


def read_plan(
	connection: psycopg.Connection[TupleRow], sound: int, bank: int | None, defects: Crossfades
) -> Plan | None:
	"""Le plan d'un fichier tel que la diffusion le joue, fourni par cette banque ou sans banque (None) : ses silences
	retirés si le sonore ou la banque active la détection, ses crossfades selon les règles de la banque ; None pour un
	stream, un fichier sans durée, ou un sonore qui n'est plus en base (https://github.com/dascritch/machincast/issues/230)."""
	with connection.transaction():
		line = queries.plan_row(connection, bank, sound)
	if line is None:
		return None
	category, duration, start, end, detection, cd, cf, audited, *rules = line
	start_rule, start_bank, end_rule, end_bank, properties, bank_properties, edited = rules
	if (category != "file") or (not isinstance(duration, timedelta)):
		return None
	return sound_plan(
		duration,
		_interval(start),
		_interval(end),
		detection_silences=bool(detection),
		start_crossfade=_interval(cd),
		end_crossfade=_interval(cf),
		defects=defects,
		audited=bool(audited),
		properties=(properties, bank_properties),
		manual=("detected_start" in (edited or []), "detected_end" in (edited or [])),
		bank=(
			BankRule(_text(start_rule), _interval(start_bank)),
			BankRule(_text(end_rule), _interval(end_bank)),
		),
	)


def _own_positions(defects: Crossfades, properties: Mapping[str, Any] | None) -> Crossfades:
	"""Les crossfades des paramètres du service, avec les positions propres du sonore
	(https://github.com/dascritch/machincast/issues/823)."""
	entry, output = chosen(properties, defects.entry, defects.output)
	return dataclasses.replace(defects, entry=entry, output=output)


def _interval(value: object) -> timedelta | None:
	if isinstance(value, timedelta):
		return value
	return None


def _text(value: object) -> str | None:
	if value is None:
		return None
	return str(value)


PEAK_OPACITY, MEAN_OPACITY = 90, 90
"""Opacité, sur 255, des crêtes de la forme d'onde, et du niveau moyen par-dessus : là où ils se superposent, le
niveau moyen est plus foncé."""
DEMONSTRATION_REPORT = 0.6
"""Niveau moyen de la forme d'onde de démonstration, rapporté à sa crête."""


class WaveShape:
	"""La forme d'onde d'un fichier : le niveau crête et le niveau moyen (RMS) de chaque mesure, de 0 à 1, calculés en
	tâche de fond (https://github.com/dascritch/machincast/issues/223) ; et, si un plugin la teinte, le niveau de
	chaque bande de fréquences (https://github.com/dascritch/machincast/issues/807)."""

	def __init__(self, path: Path, duration: float | None, *, cache: WaveformCache = NO_CACHE) -> None:
		Gst.init(None)
		self.path = path
		self.step = STEP_WITHOUT_DURATION
		"""Secondes de chaque mesure."""
		self.cache: WaveformCache = NO_CACHE
		"""Le cache disque des mesures (https://github.com/dascritch/machincast/issues/945), qui ne sert qu'avec une
		durée : sans elle, les 72 000 mesures par heure n'y tiennent pas."""
		self.duration: float | None = None
		"""La durée du fichier, donnée, ou lue dans le fichier quand elle manque
		(https://github.com/dascritch/machincast/issues/951)."""
		self._cache_asked = cache
		self._prerolling = False
		"""La durée se lit dans le fichier, à la fin de son préchargement."""
		if (duration is not None) and (duration > 0):
			self._set_duration(duration)
		self.peaks: list[float] = []
		self.means: list[float] = []
		"""Niveau moyen de chaque mesure, au rang de sa crête."""
		self.tint = wave_tint.asked()
		"""La teinte que donne un plugin, demandée une fois : None sans plugin, la forme d'onde est alors grise."""
		self.tint_bands: tuple[tuple[float, float], ...] = ()
		self.bands: list[tuple[float, ...]] = []
		"""Le niveau de chaque bande de fréquences de la teinte, de 0 vers le haut, de chaque mesure : vide sans teinte."""
		self._ranges: list[list[int]] = []
		"""Les bandes de l'élément « spectrum » de chaque bande de la teinte, d'après leur fréquence centrale."""
		if self.tint is not None:
			self._ranges = _spectrum_ranges(self.tint.bands)
			self.tint_bands = self.tint.bands
		self.started = False
		"""Le calcul est lancé, par start() (https://github.com/dascritch/machincast/issues/943)."""
		self.finished = False
		"""Le calcul est fini : tout le fichier est mesuré, ou une erreur l'a arrêté."""
		self.error: str | None = None
		self._pipeline: Gst.Element | None = None
		self._level: Gst.Element | None = None
		self._spectrum: Gst.Element | None = None
		self._piloted: states.Pilot | None = None
		self.read_budget = READ_BUDGET
		"""Secondes qu'une relève lit au plus, ce qui reste attendant la suivante
		(https://github.com/dascritch/machincast/issues/949)."""
		self._unread = False
		"""Des mesures reprises du cache que la prochaine relève annoncera."""

	def _set_duration(self, duration: float) -> None:
		self.duration = duration
		self.step = max(MINIMAL_STEP, duration / PEAKS)
		self.cache = self._cache_asked

	def start(self) -> None:
		"""Reprend les mesures du cache disque, ou lance le décodage, sans l'attendre."""
		self.started = True
		if not self._restore():
			self._decode()

	def _restore(self) -> bool:
		measures = self.cache.load(self.path, self.step, self.tint_bands)
		if measures is None:
			return False
		self.peaks, self.means, self.bands = measures.peaks, measures.means, measures.bands
		self.finished = True
		self._unread = True
		return True

	def _decode(self) -> None:
		"""Lance le décodage, sans l'attendre."""
		if not self.path.is_file():
			self._fail(_("file not found, {path}").format(path=self.path))
			return
		description = "uridecodebin name=source ! audioconvert ! level name=niveau ! fakesink sync=false"
		if self.tint is not None:
			# Le niveau reste mesuré avant le rééchantillonnage : ses crêtes et sa moyenne sont celles du fichier.
			description = (
				"uridecodebin name=source ! audioconvert ! level name=niveau ! audioresample"
				f" ! audio/x-raw,rate={SPECTRUM_RATE} ! spectrum name=spectre bands={SPECTRUM_BANDS}"
				f" threshold={SPECTRUM_THRESHOLD} ! fakesink sync=false"
			)
		pipeline = Gst.parse_launch(description)
		assert isinstance(pipeline, Gst.Bin)
		source, level = pipeline.get_by_name("source"), pipeline.get_by_name("niveau")
		assert (source is not None) and (level is not None), _("install gstreamer1.0-plugins-base and -good")
		source.set_property("uri", Gst.filename_to_uri(str(self.path)))
		level.set_property("interval", round(self.step * Gst.SECOND))
		level.set_property("post-messages", True)
		self._pipeline, self._level = pipeline, level
		if self.tint is not None:
			spectrum = pipeline.get_by_name("spectre")
			assert spectrum is not None, _("install gstreamer1.0-plugins-good")
			spectrum.set_property("interval", round(self.step * Gst.SECOND))
			spectrum.set_property("post-messages", True)
			self._spectrum = spectrum
		self._piloted = states.Pilot(pipeline)
		if self.duration is not None:
			self._piloted.to(Gst.State.PLAYING)
			return
		# Sans durée, le pas se choisit d'après celle que le fichier donne à son préchargement
		# (https://github.com/dascritch/machincast/issues/951).
		self._prerolling = True
		self._piloted.to(Gst.State.PAUSED)

	def _prerolled(self, pipeline: Gst.Element) -> bool:
		"""Le fichier est préchargé : sa durée fixe le pas des mesures, qui reprennent celles du cache s'il les a ; vrai
		dans ce cas, le calcul est fini."""
		self._prerolling = False
		found, nanoseconds = pipeline.query_duration(Gst.Format.TIME)
		if (found) and (nanoseconds > 0):
			self._set_duration(nanoseconds / Gst.SECOND)
			for element in (self._level, self._spectrum):
				if element is not None:
					element.set_property("interval", round(self.step * Gst.SECOND))
			if self._restore():
				self.halt()
				return True
		assert self._piloted is not None
		self._piloted.to(Gst.State.PLAYING)
		return False

	def read_off(self) -> bool:
		"""Les mesures arrivées depuis la dernière relève ; vrai s'il y en a de nouvelles, ou si le calcul vient de
		finir."""
		pipeline = self._pipeline
		if pipeline is None:
			unread, self._unread = self._unread, False
			return unread
		bus = pipeline.get_bus()
		assert bus is not None
		new_list = False
		deadline = time.perf_counter() + self.read_budget
		# Le décodage poste des mesures aussi vite qu'on les lit : sans budget, la relève ne finirait qu'avec lui.
		while (time.perf_counter() < deadline) and ((message := bus.pop()) is not None):
			if self._ended(message, pipeline):
				return True
			new_list = (self._measured(message)) or (new_list)
		return new_list

	def _ended(self, message: Gst.Message, pipeline: Gst.Element) -> bool:
		"""Le message finit la relève : le préchargement qui reprend le cache, la fin du calcul, ou son erreur."""
		if message.type == Gst.MessageType.ASYNC_DONE:
			return (self._prerolling) and (message.src == pipeline) and (self._prerolled(pipeline))
		if message.type == Gst.MessageType.EOS:
			self.halt()
			self.finished = True
			self.cache.store(self.path, self.step, self.tint_bands, Measures(self.peaks, self.means, self.bands))
			return True
		if message.type == Gst.MessageType.ERROR:
			error, _detail = message.parse_error()
			self._fail(str(error.message))
			return True
		return False

	def _measured(self, message: Gst.Message) -> bool:
		"""Le message est une mesure, de niveau ou de bandes : vrai si elle s'ajoute."""
		if message.type != Gst.MessageType.ELEMENT:
			return False
		if message.src == self._level:
			return self._measure(message.get_structure())
		if message.src == self._spectrum:
			return self._measure_bands(message.get_structure())
		return False

	def halt(self) -> None:
		if self._piloted is not None:
			self._piloted.switch_off()
		self._pipeline, self._piloted, self._level, self._spectrum = None, None, None, None

	def covered(self) -> float:
		"""Secondes du fichier déjà mesurées."""
		return len(self.peaks) * self.step

	def amplitudes(self, de: float, a: float) -> list[float]:
		"""Les mesures entièrement comprises entre ces deux instants."""
		amplitudes = []
		for index, peak in enumerate(self.peaks):
			if (index * self.step >= de) and ((index + 1) * self.step <= a):
				amplitudes.append(peak)
		return amplitudes

	def means_between(self, de: float, a: float) -> list[float]:
		"""Les niveaux moyens des mesures entièrement comprises entre ces deux instants."""
		means_between = []
		for index, mean in enumerate(self.means):
			if (index * self.step >= de) and ((index + 1) * self.step <= a):
				means_between.append(mean)
		return means_between

	def _fail(self, error: str) -> None:
		self.halt()
		self.error = error
		self.finished = True

	def _measure(self, structure: Gst.Structure | None) -> bool:
		if (structure is None) or (structure.get_name() != "level"):
			return False
		peak, mean = structure.get_value("peak"), structure.get_value("rms")
		if (not peak) or (not mean):
			return False
		self.peaks.append(_amplitude(peak))
		self.means.append(min(self.peaks[-1], _amplitude(mean)))
		return True

	def _measure_bands(self, structure: Gst.Structure | None) -> bool:
		"""Le niveau de chaque bande de la teinte : la racine de la puissance des bandes du spectre qui y tombent, sans
		celle du seuil de mesure, qu'une bande vide donne aussi."""
		if (structure is None) or (structure.get_name() != "spectrum"):
			return False
		found = SPECTRUM_MAGNITUDE.search(structure.to_string())
		if found is None:
			return False
		magnitudes = found.group(1).split(",")
		floor = 10 ** (SPECTRUM_THRESHOLD / 10)
		levels = []
		for inside in self._ranges:
			power = 0.0
			for index in inside:
				power += max(0.0, 10 ** (float(magnitudes[index]) / 10) - floor)
			levels.append(math.sqrt(power))
		self.bands.append(tuple(levels))
		return True


def _spectrum_ranges(bands: tuple[tuple[float, float], ...]) -> list[list[int]]:
	"""Les bandes de l'élément « spectrum » qui tombent dans chaque bande de fréquences : celles dont la fréquence
	centrale est de la borne basse comprise à la borne haute exclue."""
	width = SPECTRUM_RATE / 2 / (SPECTRUM_BANDS - 1)
	ranges: list[list[int]] = []
	for low, high in bands:
		inside = []
		for index in range(SPECTRUM_BANDS):
			if low <= index * width < high:
				inside.append(index)
		ranges.append(inside)
	return ranges


def _amplitude(levels: object) -> float:
	"""Le canal le plus fort, de 0 à 1 ; un silence numérique donne -inf, ou un niveau très bas."""
	assert isinstance(levels, (list, tuple))
	value_list = []
	for value in levels:
		value_list.append(float(value))
	decibels = max(value_list)
	if not math.isfinite(decibels):
		return 0.0
	return min(1.0, max(0.0, 10 ** (decibels / 20)))


def demonstration_shape(duration: float, start_silence: float, end_silence: float) -> WaveShape:
	"""Une forme d'onde déjà calculée, sans fichier, pour montrer une frise
	(https://github.com/dascritch/machincast/issues/234) : un son qui respire, silencieux pendant ses silences."""
	shape = WaveShape(Path("demonstration"), duration)
	measures = round(duration / shape.step)
	for index in range(measures):
		instant = index * shape.step
		amplitude = 0.0
		if start_silence <= instant < duration - end_silence:
			amplitude = 0.5 + 0.25 * math.sin(instant * 1.7) + 0.15 * math.sin(instant * 6.3)
		shape.peaks.append(amplitude)
		shape.means.append(amplitude * DEMONSTRATION_REPORT)
	shape.finished = True
	return shape


@dataclass(frozen=True)
class Drawing:
	"""Ce qu'il faut pour dessiner des colonnes de la forme d'onde, copié : un fil de travail la dessine sans toucher à
	la frise ni à la forme d'onde, que l'interface continue de changer (https://github.com/dascritch/machincast/issues/949)."""

	peaks: list[float]
	means: list[float]
	bands: list[tuple[float, ...]]
	tint: wave_tint.WaveTint | None
	step: float
	extent: float
	width: int
	height: int
	ratio: float
	colour: QColor
	first: int
	"""La première colonne à dessiner ; 0 : toute la forme d'onde, d'une taille ou d'une couleur nouvelle."""


@dataclass(frozen=True)
class Drawn:
	"""Les colonnes de first à last, dessinées, dans une image qui ne fait que cette largeur."""

	image: QImage | None
	first: int
	last: int
	failed: bool = False
	"""La teinte du plugin a échoué : rien n'est dessiné, la forme d'onde redevient grise."""


ShapeKey = tuple[Any, ...]
"""Ce dont l'image d'une forme d'onde dépend : (forme d'onde, hauteur, rapport, durée, couleur, teinte), puis la largeur."""
KEPT: collections.OrderedDict[ShapeKey, tuple[int, QImage, int, int]] = collections.OrderedDict()
"""La dernière image finie de chaque forme d'onde (sans sa largeur) : largeur, image, mesures et colonnes."""


def column_spans(count: int, step: float, extent: float, width: int) -> tuple[numpy.ndarray, numpy.ndarray]:
	"""Les colonnes de points, de la première à la dernière exclue, que couvre chacune des count mesures : une mesure
	plus large qu'un point en couvre plusieurs, aucune colonne ne reste vide entre deux mesures."""
	places = numpy.arange(count + 1) * step / extent * width
	left = numpy.minimum(width - 1, places[:-1].astype(int))
	right = numpy.maximum(left + 1, numpy.minimum(width, numpy.ceil(places[1:]))).astype(int)
	return left, right


def covered_columns(count: int, step: float, extent: float, width: int) -> int:
	"""Le nombre de colonnes que couvrent count mesures."""
	return min(width, math.ceil(count * step / extent * width))


def strongest_columns(measures: list[float], spans: tuple[numpy.ndarray, numpy.ndarray], width: int) -> numpy.ndarray:
	"""La plus forte des mesures qui tombent dans chaque colonne de points."""
	left, right = spans
	levels = numpy.array(measures)
	heights = numpy.zeros(width)
	for offset in range(int((right - left).max())):
		covered = (left + offset) < right
		numpy.maximum.at(heights, (left + offset)[covered], levels[covered])
	return heights


def tinted_columns(drawing: Drawing, spans: tuple[numpy.ndarray, numpy.ndarray], last: int) -> list[QColor]:
	"""La couleur de chaque colonne de first à last, que le plugin donne d'après le niveau moyen de chaque bande des
	mesures qui y tombent (https://github.com/dascritch/machincast/issues/807) ; celle du dessin sans plugin pour les
	colonnes sans mesure de bande."""
	assert drawing.tint is not None
	left, right = spans
	levels = numpy.array(drawing.bands)
	sums = numpy.zeros((drawing.width, len(drawing.tint.bands)))
	measured = numpy.zeros(drawing.width)
	for offset in range(int((right - left).max())):
		covered = (left + offset) < right
		numpy.add.at(sums, (left + offset)[covered], levels[covered])
		numpy.add.at(measured, (left + offset)[covered], 1)
	colours: list[QColor] = []
	for column in range(drawing.first, last):
		colour = drawing.colour
		if measured[column] > 0:
			colour = drawing.tint.colour((sums[column] / measured[column]).tolist(), drawing.colour)
		colours.append(colour)
	return colours


def draw_chunk(drawing: Drawing) -> Drawn:
	"""Dessine la forme d'onde de drawing.first à la dernière colonne mesurée, dans une image à elle ; se lance dans un fil
	de travail, sans rien toucher d'autre que drawing (https://github.com/dascritch/machincast/issues/949)."""
	count = len(drawing.peaks)
	width, step, extent = drawing.width, drawing.step, drawing.extent
	spans = column_spans(count, step, extent, width)
	last = covered_columns(count, step, extent, width)
	tints: list[QColor] = []
	if (drawing.tint is not None) and (drawing.bands):
		# Les bandes de la teinte arrivent à part des crêtes : ce qui n'est pas encore teinté se dessine au prochain.
		last = min(last, covered_columns(len(drawing.bands), step, extent, width))
		try:
			tints = tinted_columns(drawing, column_spans(len(drawing.bands), step, extent, width), last)
		except Exception:
			log.exception(_("the tint of the waveform failed: the waveform is drawn in grey"))
			return Drawn(None, drawing.first, last, failed=True)
	if last <= drawing.first:
		return Drawn(None, drawing.first, last)
	pixels = QImage(
		round((last - drawing.first) * drawing.ratio),
		round(drawing.height * drawing.ratio),
		QImage.Format.Format_ARGB32_Premultiplied,
	)
	pixels.setDevicePixelRatio(drawing.ratio)
	pixels.fill(Qt.GlobalColor.transparent)
	heights = (strongest_columns(drawing.peaks, spans, width), strongest_columns(drawing.means, spans, width))
	with QPainter(pixels) as painter:
		painter.setRenderHint(QPainter.RenderHint.Antialiasing)
		painter.translate(-drawing.first, 0)
		draw_shape(painter, drawing, last, heights, tints)
	return Drawn(pixels, drawing.first, last)


def draw_shape(
	painter: QPainter, drawing: Drawing, last: int, heights: tuple[numpy.ndarray, numpy.ndarray], tints: list[QColor]
) -> None:
	"""Les crêtes, pâles, puis par-dessus le niveau moyen, plus foncé
	(https://github.com/dascritch/machincast/issues/223), des colonnes de first à last ; chaque colonne de la
	couleur d'un plugin, aux mêmes opacités, s'il teinte la forme d'onde
	(https://github.com/dascritch/machincast/issues/807)."""
	first = drawing.first
	middle = drawing.height / 2
	half = middle - 2
	painter.setPen(Qt.PenStyle.NoPen)
	for column, opacity in zip(heights, (PEAK_OPACITY, MEAN_OPACITY), strict=True):
		if tints:
			for x in range(first, last):
				tint = QColor(tints[x - first])
				tint.setAlpha(opacity)
				painter.fillRect(QRectF(x, middle - column[x] * half, 1, 2 * column[x] * half), tint)
		else:
			# Une colonne de plus à gauche : le tracé arrive au morceau déjà dessiné, sans trou.
			start = max(0, first - 1)
			top = [QPointF(x + 0.5, middle - column[x] * half) for x in range(start, last)]
			bottom = [QPointF(x + 0.5, middle + column[x] * half) for x in range(start, last)]
			tint = QColor(drawing.colour)
			tint.setAlpha(opacity)
			painter.setBrush(tint)
			painter.drawPolygon(QPolygonF(top + bottom[::-1]))


def draw_in_background(renderer: "Renderer", key: ShapeKey, measured: int, drawing: Drawing) -> None:
	"""Le travail du fil : dessine, puis rend le résultat à l'interface."""
	drawn = draw_chunk(drawing)
	try:
		renderer.drawn.emit(key, measured, drawn)
	except RuntimeError:
		# La frise a été détruite pendant le dessin : personne n'attend plus ce résultat.
		log.debug("the timeline was closed during its drawing")


class Renderer(QObject):
	"""Ce que le fil de travail signale à la frise (https://github.com/dascritch/machincast/issues/949)."""

	drawn = Signal(object, int, object)


class Timeline(QWidget):
	"""La frise d'un fichier : forme d'onde, silences, fondus et tête de lecture."""

	placed = Signal(float)
	"""Une position demandée, en secondes du fichier."""
	double_clicked = Signal()
	"""Un double-clic sur une frise qui n'est pas interactive : sur l'onglet Antenne, il demande la pré-écoute du sonore
	suivant (https://github.com/dascritch/machincast/issues/223) ; un simple clic ne l'ouvre plus
	(https://github.com/dascritch/machincast/issues/732)."""
	moved_slider = Signal(str, float)
	shape_drawn = Signal()
	"""Un morceau de la forme d'onde vient d'être dessiné, et montré."""
	"""Un curseur glissé, « debut » ou « fin », et sa position en secondes du fichier, bornée par l'autre curseur."""

	def __init__(self, parent: QWidget | None = None, *, interactive: bool = True, locked: bool = False) -> None:
		"""interactive : un clic, un glissement ou les flèches demandent une position ; sur l'onglet Antenne, la frise
		ne fait que se regarder (https://github.com/dascritch/machincast/issues/230). locked : les curseurs montrés ne se
		prennent pas (https://github.com/dascritch/machincast/issues/934)."""
		super().__init__(parent)
		self.interactive = interactive
		self.locked = locked
		self.plan: Plan | None = None
		self.duration: float | None = None
		self.shape: WaveShape | None = None
		self._shape_cache: tuple[ShapeKey, QImage] | None = None
		"""La forme d'onde déjà dessinée, avec ce dont elle dépend (https://github.com/dascritch/machincast/issues/943) :
		une autre taille ou couleur la fait redessiner, et l'ancienne image reste montrée jusque-là."""
		self._shape_drawn = (0, 0)
		"""Les mesures et les colonnes déjà dessinées dans cette image."""
		self._drawing = False
		"""Un fil de travail dessine la forme d'onde : l'interface n'attend jamais son dessin
		(https://github.com/dascritch/machincast/issues/949)."""
		self._renderer = Renderer(self)
		self._renderer.drawn.connect(self._take)
		self.head_emphasis = False
		"""La tête de lecture est mise en évidence, plus épaisse : celle du sonore entrant d'un crossfade, que le fondu ne
		laisse lire que quelques secondes, tout près du début (https://github.com/dascritch/machincast/issues/955)."""
		self.head: float | None = None
		"""La tête de lecture, en secondes du fichier ; None : pas de lecture."""
		self.legend = ""
		"""Un texte écrit au milieu de la frise, sur un fond qui le garde lisible : le temps qui reste au sonore en
		cours, sur l'onglet Antenne (https://github.com/dascritch/machincast/issues/230) ; vide : aucun."""
		self._slides = False
		self.sliders: dict[str, float] = {}
		"""Les curseurs montrés, « debut » et « fin », en secondes du fichier."""
		self._taken_slider: str | None = None
		self.setMinimumHeight(HEIGHT)
		self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
		self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
		self.setAccessibleName(_("File timeline"))
		if interactive:
			self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
			self.setAccessibleName(_("Position in the file"))
		self.setAttribute(Qt.WidgetAttribute.WA_Hover)
		# La souris change d'allure au-dessus d'un curseur, même sans bouton enfoncé.
		self.setMouseTracking(True)

	def display(self, plan: Plan | None, duration: float | None) -> None:
		"""Le plan du fichier, et sa durée ; sans plan, la frise ne montre que la forme d'onde et la tête."""
		self.plan = plan
		self.duration = duration
		if plan is not None:
			self.duration = plan.duration
		self.head = None
		description = ""
		if plan is not None:
			description = plan.summary()
		self.setAccessibleDescription(description)
		self.update()

	def show_shape(self, shape: WaveShape | None) -> None:
		self.shape = shape
		self.update()

	def emphasize_head(self, *, emphasis: bool) -> None:
		if emphasis != self.head_emphasis:
			self.head_emphasis = emphasis
			self.update()

	def put_head(self, position: float | None) -> None:
		"""La tête de lecture suit la lecture, sauf pendant un glissement : elle suit alors la souris."""
		if self._slides:
			return
		if position != self.head:
			self.head = position
			self.update()

	def show_sliders(self, sliders: dict[str, float]) -> None:
		"""Les curseurs à montrer, et leur position ; aucun : la frise n'en a pas. Un curseur pris par la souris garde
		la sienne."""
		taken = self._taken_slider
		if (taken is not None) and (taken not in sliders):
			self._taken_slider = None
		else:
			if taken is not None:
				sliders = {**sliders, taken: self.sliders.get(taken, sliders[taken])}
		if sliders != self.sliders:
			self.sliders = dict(sliders)
			self.update()

	def slider_in(self, x: float) -> str | None:
		"""Le curseur sous ce point, à SLIDER_SOCKET_JACK près ; le plus proche, si plusieurs y sont, et à distance égale
		celui d'un fade plutôt que la borne de la lecture, moins destructif
		(https://github.com/dascritch/machincast/issues/937) ; aucun sur une frise locked, dont les curseurs ne se
		prennent pas (https://github.com/dascritch/machincast/issues/934)."""
		if self.locked:
			return None
		near_list = []
		for name, position in self.sliders.items():
			if abs(self.seconds_to_x(position) - x) <= SLIDER_SOCKET_JACK:
				near_list.append((abs(self.seconds_to_x(position) - x), name in BRACKET_NAMES, name))
		if near_list == []:
			return None
		return min(near_list)[2]

	def bound(self, name: str, position: float) -> float:
		"""La position d'un curseur dans le fichier, le début jamais après la fin, ni la fin avant le début."""
		bottom, top = 0.0, self.extent()
		if name == "start":
			top = min(top, self.sliders.get("end", top))
		if name == "end":
			bottom = max(bottom, self.sliders.get("start", bottom))
		return max(bottom, min(top, position))

	def show_legend(self, text: str) -> None:
		if text != self.legend:
			self.legend = text
			self.update()

	def legend_runs(self) -> list[tuple[str, QFont]]:
		"""Les morceaux de la légende, chacun avec sa police : ses chiffres dans celle des décomptes, « reste 1:23 »
		(https://github.com/dascritch/machincast/issues/732), le reste dans celle de la frise : un cartouche
		(machincast.interface.cartouche, https://github.com/dascritch/machincast/issues/793)."""
		return cartouche.runs(self.legend, self.font())

	def legend_size(self) -> tuple[float, float]:
		"""La largeur et la hauteur de la légende, ses morceaux mis bout à bout."""
		return cartouche.text_size(self.legend, self.font())

	def legend_background(self) -> QRectF | None:
		"""Le fond de la légende, centré sur la frise : le texte, avec une marge ; None sans légende."""
		return cartouche.background(self.legend, self.font(), QRectF(self.rect()))

	def remark(self) -> str:
		"""Ce que la frise dit en clair : « Forme d'onde indisponible : … », ou rien."""
		if (self.shape is not None) and (self.shape.error is not None):
			return f"{UNAVAILABLE} {self.shape.error}"
		return ""

	def extent(self) -> float:
		"""Les secondes que couvre la largeur de la frise : la durée du fichier, sinon ce que la forme en a mesuré."""
		if (self.duration is not None) and (self.duration > 0):
			return self.duration
		if self.shape is not None:
			# La durée lue dans le fichier (https://github.com/dascritch/machincast/issues/951), sinon ce qui est mesuré.
			return max(self.shape.covered(), (self.shape.duration) or (0.0), STEP_WITHOUT_DURATION)
		return 1.0

	def x_to_seconds(self, x: float) -> float:
		width = max(1, self.width())
		return max(0.0, min(1.0, x / width)) * self.extent()

	def seconds_to_x(self, value: float) -> float:
		return value / self.extent() * self.width()

	def tooltip_to(self, x: float) -> str:
		"""La zone sous ce point, la plus précise d'abord, ou l'instant du fichier."""
		position = self.x_to_seconds(x)
		if self.plan is not None:
			for area in self.plan.areas():
				if area.start <= position <= area.end:
					return area.tooltip
		return instant(position)

	# ─── Événements ────────────────────────────────────────

	def event(self, radio_event: QEvent) -> bool:
		if radio_event.type() == QEvent.Type.ToolTip:
			assert isinstance(radio_event, QHelpEvent)
			QToolTip.showText(radio_event.globalPos(), self.tooltip_to(radio_event.pos().x()), self)
			return True
		return super().event(radio_event)

	def mousePressEvent(self, event: QMouseEvent) -> None:
		"""Un clic gauche prend un curseur de la frise, ou place la tête de lecture ; hors d'une frise interactive, rien :
		ses curseurs, qu'elle montre seulement, ne se prennent pas (https://github.com/dascritch/machincast/issues/934)."""
		if event.button() == Qt.MouseButton.LeftButton:
			self._taken_slider = self.slider_in(event.position().x())
			if self._taken_slider is not None:
				self._slide_slider(event.position().x())
				return
		if not self.interactive:
			super().mousePressEvent(event)
			return
		if event.button() != Qt.MouseButton.LeftButton:
			super().mousePressEvent(event)
			return
		self._slides = True
		self._follow(event.position().x())

	def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
		"""Hors d'une frise interactive, un double-clic gauche émet double_clicked."""
		if (not self.interactive) and (event.button() == Qt.MouseButton.LeftButton):
			self.double_clicked.emit()
			return
		super().mouseDoubleClickEvent(event)

	def mouseMoveEvent(self, event: QMouseEvent) -> None:
		if self._taken_slider is not None:
			self._slide_slider(event.position().x())
			return
		if self.slider_in(event.position().x()) is not None:
			self.setCursor(Qt.CursorShape.SizeHorCursor)
		else:
			self.unsetCursor()
		if not self.interactive:
			super().mouseMoveEvent(event)
			return
		if self._slides:
			self._follow(event.position().x())

	def mouseReleaseEvent(self, event: QMouseEvent) -> None:
		if (self._taken_slider is not None) and (event.button() == Qt.MouseButton.LeftButton):
			self._slide_slider(event.position().x())
			self._taken_slider = None
			return
		if not self.interactive:
			super().mouseReleaseEvent(event)
			return
		if (event.button() != Qt.MouseButton.LeftButton) or (not self._slides):
			super().mouseReleaseEvent(event)
			return
		self._follow(event.position().x())
		self._slides = False
		assert self.head is not None
		self.placed.emit(self.head)

	def keyPressEvent(self, event: QKeyEvent) -> None:
		if not self.interactive:
			super().keyPressEvent(event)
			return
		step = {Qt.Key.Key_Right: 1.0, Qt.Key.Key_Left: -1.0}.get(Qt.Key(event.key()))
		if step is None:
			super().keyPressEvent(event)
			return
		position = max(0.0, min(self.extent(), ((self.head) or (0.0)) + step))
		self.head = position
		self.update()
		self.placed.emit(position)

	def _slide_slider(self, x: float) -> None:
		name = self._taken_slider
		assert name is not None
		position = self.bound(name, self.x_to_seconds(x))
		if position != self.sliders.get(name):
			self.sliders[name] = position
			self.update()
			self.moved_slider.emit(name, position)

	def _follow(self, x: float) -> None:
		self.head = self.x_to_seconds(x)
		self.update()

	# ─── Dessin ────────────────────────────────────────────

	def paintEvent(self, _event: QPaintEvent) -> None:
		"""Dessine la forme d'onde, les zones, les fondus, les curseurs et la tête de lecture."""
		with QPainter(self) as painter:
			painter.setRenderHint(QPainter.RenderHint.Antialiasing)
			palette = self.palette()
			# Jamais grisée : à l'arrêt, la frise reste lisible, et se lit comme pendant la lecture.
			group = QPalette.ColorGroup.Normal
			frame = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
			painter.fillRect(frame, palette.color(group, QPalette.ColorRole.Base))
			shape = self._shape_image(palette.color(group, QPalette.ColorRole.Text))
			if shape is not None:
				painter.drawImage(0, 0, shape)
			if self.plan is not None:
				self._draw_areas(painter, palette.color(group, QPalette.ColorRole.Text))
				self._draw_fades(painter, palette.color(group, QPalette.ColorRole.Highlight))
			self._draw_head(painter, palette.color(group, QPalette.ColorRole.Highlight))
			self._draw_sliders(painter, palette.color(group, QPalette.ColorRole.Link))
			remark = self.remark()
			background = self.legend_background()
			if remark != "":
				# Sous la légende, s'il y en a une : la remarque prend le bas de la frise.
				place = QRectF(frame)
				if background is not None:
					place.setTop(background.bottom())
				painter.setPen(palette.color(group, QPalette.ColorRole.Text))
				painter.drawText(place, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, remark)
			if background is not None:
				cartouche.paint(painter, self.legend, self.font(), QRectF(self.rect()), palette)
			painter.setPen(QPen(palette.color(group, QPalette.ColorRole.Mid), 1))
			painter.setBrush(Qt.BrushStyle.NoBrush)
			painter.drawRect(frame)

	def columns(self) -> list[float]:
		"""L'amplitude crête de chaque colonne de points : la plus forte des mesures qui y tombent."""
		if self.shape is None:
			return []
		return self._strongest(self.shape.peaks)

	def medium_columns(self) -> list[float]:
		"""Le niveau moyen de chaque colonne de points : le plus fort des mesures qui y tombent, sous la crête."""
		if self.shape is None:
			return []
		return self._strongest(self.shape.means)

	def _strongest(self, measures: list[float]) -> list[float]:
		if (self.shape is None) or (not measures):
			return []
		width, step = max(1, self.width()), self.shape.step
		spans = column_spans(len(measures), step, self.extent(), width)
		last = covered_columns(len(measures), step, self.extent(), width)
		columns: list[float] = strongest_columns(measures, spans, width)[:last].tolist()
		return columns

	def is_drawing(self) -> bool:
		"""La forme d'onde n'est pas à jour : un fil la dessine, ou des mesures attendent de l'être."""
		return (self._drawing) or (self._due())

	def _due(self) -> bool:
		"""Des mesures attendent d'être dessinées : les premières, celles d'une minute de sonore depuis le dernier
		dessin, ou les dernières, à la fin du calcul (https://github.com/dascritch/machincast/issues/953)."""
		shape = self.shape
		if shape is None:
			return False
		measured, drawn = len(shape.peaks), self._shape_drawn[0]
		if measured == drawn:
			return False
		if (shape.finished) or (drawn == 0):
			return True
		return (measured - drawn) * shape.step >= REFRESH_EVERY

	def _shape_image(self, colour: QColor) -> QImage | None:
		"""La forme d'onde déjà dessinée, que chaque peinture ne fait que recopier
		(https://github.com/dascritch/machincast/issues/943), ou rien tant que la première n'est pas dessinée. Une
		autre taille ou couleur la fait redessiner tout entière, une mesure de plus seulement le morceau de colonnes
		qu'elle touche, un déplacement de la tête de lecture rien : le dessin se fait dans un fil de travail, et
		l'image d'avant reste montrée jusqu'à son arrivée (https://github.com/dascritch/machincast/issues/949)."""
		tint = getattr(self.shape, "tint", None)
		key = ((self.shape, self.height(), self.devicePixelRatioF(), self.extent(), colour.rgba(), tint), self.width())
		if (self.shape is None) or (not self.shape.peaks):
			self._shape_cache = None
			self._shape_drawn = (0, 0)
			return None
		current = (self._shape_cache is not None) and (self._shape_cache[0] == key)
		if not current:
			self._shape_drawn = (0, 0)
			self._take_kept(key)
		self._ask_drawing(key, colour)
		if self._shape_cache is None:
			return None
		return self._shape_cache[1]

	def _take_kept(self, key: ShapeKey) -> None:
		"""L'image finie, que l'autre frise a déjà dessinée à cette hauteur, couleur et durée, est reprise, étirée à
		la largeur de la frise si elle diffère de quelques points, comme entre les deux frises d'une fenêtre de largeur
		impaire (https://github.com/dascritch/machincast/issues/957)."""
		kept = KEPT.get(key[0])
		if (kept is None) or (abs(kept[0] - key[1]) > STRETCHABLE_WIDTH):
			return
		KEPT.move_to_end(key[0])
		image = kept[1].scaled(
			self.size() * self.devicePixelRatioF(),
			Qt.AspectRatioMode.IgnoreAspectRatio,
			Qt.TransformationMode.SmoothTransformation,
		)
		image.setDevicePixelRatio(self.devicePixelRatioF())
		self._shape_cache = (key, image)
		self._shape_drawn = (kept[2], kept[3])

	def _ask_drawing(self, key: ShapeKey, colour: QColor) -> None:
		"""Lance le dessin de ce qui manque, si aucun n'est en cours : les mesures arrivées entre-temps attendent
		la fin du dessin, et se dessinent toutes ensemble."""
		shape = self.shape
		if (shape is None) or (self._drawing) or (not self._due()):
			return
		measured = len(shape.peaks)
		# La dernière colonne dessinée n'était peut-être pas finie : le morceau reprend à elle.
		first = max(0, self._shape_drawn[1] - 1)
		drawing = Drawing(
			peaks=shape.peaks[:measured],
			means=shape.means[:measured],
			bands=shape.bands[:measured],
			tint=shape.tint,
			step=shape.step,
			extent=self.extent(),
			width=max(1, self.width()),
			height=max(1, self.height()),
			ratio=self.devicePixelRatioF(),
			colour=QColor(colour),
			first=first,
		)
		self._drawing = True
		QThreadPool.globalInstance().start(
			functools.partial(draw_in_background, self._renderer, key, measured, drawing)
		)

	def _take(self, key: ShapeKey, measured: int, drawn: Drawn) -> None:
		"""Le dessin du fil de travail arrive : il remplace l'image, ou s'y ajoute, puis la frise se repeint."""
		self._drawing = False
		if drawn.failed:
			if self.shape is not None:
				self.shape.tint = None
			self._shape_cache = None
		else:
			self._place(key, measured, drawn)
		self.update()
		self.shape_drawn.emit()

	def _place(self, key: ShapeKey, measured: int, drawn: Drawn) -> None:
		if (drawn.first == 0) or (self._shape_cache is None):
			image = QImage(self.size() * self.devicePixelRatioF(), QImage.Format.Format_ARGB32_Premultiplied)
			image.setDevicePixelRatio(self.devicePixelRatioF())
			image.fill(Qt.GlobalColor.transparent)
			self._shape_cache = (key, image)
		if drawn.image is not None:
			with QPainter(self._shape_cache[1]) as painter:
				painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
				painter.drawImage(QPointF(drawn.first, 0), drawn.image)
		self._shape_drawn = (measured, drawn.last)
		shape = key[0][0]
		if (shape.finished) and (measured == len(shape.peaks)):
			KEPT[key[0]] = (key[1], self._shape_cache[1], measured, drawn.last)
			while len(KEPT) > KEPT_IMAGES:
				KEPT.popitem(last=False)

	def _draw_areas(self, painter: QPainter, colour: QColor) -> None:
		"""Les silences : hachures pleines et voile s'ils sont retirés à l'antenne, hachures pâles sans voile s'ils y
		sont joués. La différence tient au motif, pas qu'à la couleur."""
		assert self.plan is not None

		def draw_area(area: Area) -> None:
			if area.hatching == "none":
				return
			rectangle = QRectF(
				self.seconds_to_x(area.start), 0, self.seconds_to_x(area.end - area.start), self.height()
			)
			line = QColor(colour)
			pattern = Qt.BrushStyle.BDiagPattern
			if area.hatching == "full":
				veil = QColor(colour)
				veil.setAlpha(45)
				painter.fillRect(rectangle, veil)
				line.setAlpha(190)
			else:
				pattern = Qt.BrushStyle.FDiagPattern
				line.setAlpha(70)
			painter.fillRect(rectangle, QBrush(line, pattern))

		for area in self.plan.areas():
			draw_area(area)

	def _draw_fades(self, painter: QPainter, colour: QColor) -> None:
		"""Les fondus : une rampe, et le volume retiré au-dessus d'elle, voilé."""
		assert self.plan is not None
		entry, output = self.plan.fades()
		departure, arrival = self.plan.volumes_to_edges()
		top, bottom = 1.0, self.height() - 1.0
		# Un fondu qui déborde du fichier part, ou s'arrête, au volume qu'il a au bord du fichier.
		entry_bottom = bottom - departure * (bottom - top)
		output_bottom = bottom - arrival * (bottom - top)
		veil = QColor(colour)
		veil.setAlpha(50)

		def draw_fade(fade: tuple[float, float] | None, *, rise: bool) -> None:
			if fade is None:
				return
			left, right = self.seconds_to_x(fade[0]), self.seconds_to_x(fade[1])
			origin, end = QPointF(left, entry_bottom), QPointF(right, top)
			corner = QPointF(left, top)
			if not rise:
				origin, end = QPointF(left, top), QPointF(right, output_bottom)
				corner = QPointF(right, top)
			painter.setPen(Qt.PenStyle.NoPen)
			painter.setBrush(veil)
			painter.drawPolygon(QPolygonF([origin, end, corner]))
			painter.setPen(QPen(colour, 2))
			painter.drawLine(origin, end)

		for fade, rise in ((entry, True), (output, False)):
			draw_fade(fade, rise=rise)

	def _draw_sliders(self, painter: QPainter, colour: QColor) -> None:
		"""Chaque curseur : un trait pointillé et une poignée en bas ; puis leurs noms, par-dessus tous les traits."""
		for name, position in self.sliders.items():
			x = self.seconds_to_x(position)
			bottom = float(self.height())
			if name in BRACKET_NAMES:
				self._draw_bracket(painter, x, left=name in LEFT_NAMES)
			else:
				painter.setPen(QPen(colour, 2, Qt.PenStyle.DashLine))
				painter.drawLine(QPointF(x, 0), QPointF(x, bottom))
				painter.setPen(Qt.PenStyle.NoPen)
				painter.setBrush(colour)
				painter.drawRect(QRectF(x - SLIDER_SOCKET_JACK / 2, bottom - 10, SLIDER_SOCKET_JACK, 10))
		for name, place in self.slider_names().items():
			tint = colour
			if name in BRACKET_NAMES:
				tint = BRACKET_COLOUR
			self._draw_name(painter, SLIDER_NAMES[name], place, tint)

	def slider_names(self) -> dict[str, QRectF]:
		"""La place du nom de chaque curseur : à côté de son trait, vers l'intérieur de la partie jouée, sans sortir de
		la frise, ni recouvrir l'autre nom de son rang."""
		metrics = self.fontMetrics()
		height = float(metrics.height())
		lowest = self.height() - SLIDER_NAME_BOTTOM - height
		places: dict[str, QRectF] = {}
		for row, names in enumerate(reversed(SLIDER_ROWS)):
			taken = 1.0
			for name in [name for name in names if name in self.sliders]:
				width = metrics.horizontalAdvance(SLIDER_NAMES[name]) + 2.0 * SLIDER_NAME_MARGIN
				x = self.seconds_to_x(self.sliders[name])
				left = x + SLIDER_NAME_GAP
				if name in LEFT_NAMES:
					left = x - SLIDER_NAME_GAP - width
				left = max(taken, min(left, self.width() - 1 - width))
				places[name] = QRectF(left, lowest - row * (height + 1), width, height)
				taken = left + width + 1
		return places

	def _draw_name(self, painter: QPainter, text: str, place: QRectF, tint: QColor) -> None:
		"""Un nom sur son fond presque opaque, celui des cartouches, bordé de la couleur de son trait : il se lit sur la
		forme d'onde, en thème clair comme sombre (https://github.com/dascritch/machincast/issues/978)."""
		palette = self.palette()
		background = palette.color(QPalette.ColorGroup.Normal, QPalette.ColorRole.Base)
		background.setAlpha(cartouche.VEIL)
		painter.setPen(QPen(tint, 1))
		painter.setBrush(background)
		painter.drawRoundedRect(place, 2, 2)
		painter.setPen(palette.color(QPalette.ColorGroup.Normal, QPalette.ColorRole.Text))
		painter.drawText(place, Qt.AlignmentFlag.AlignCenter, text)

	def _draw_bracket(self, painter: QPainter, x: float, *, left: bool) -> None:
		"""Une borne de la lecture : un grand crochet rouge, « ] » pour la fin et « [ » pour le début, dont les
		branches se tournent vers la partie jouée."""
		height = float(self.height())
		inward = BRACKET_ARM
		if left:
			inward = -BRACKET_ARM
		painter.setPen(QPen(BRACKET_COLOUR, BRACKET_WIDTH, Qt.PenStyle.SolidLine, Qt.PenCapStyle.FlatCap))
		painter.setBrush(Qt.BrushStyle.NoBrush)
		painter.drawPolyline(
			QPolygonF([QPointF(x + inward, 1), QPointF(x, 1), QPointF(x, height - 1), QPointF(x + inward, height - 1)])
		)

	def _draw_head(self, painter: QPainter, colour: QColor) -> None:
		if self.head is None:
			return
		thickness, half = HEAD_SIZES[self.head_emphasis]
		# Dans le cadre : à 0 seconde, la tête n'était pas recouverte par lui (https://github.com/dascritch/machincast/issues/955).
		margin = thickness / 2 + 1
		x = min(max(self.seconds_to_x(self.head), margin), self.width() - margin)
		painter.setPen(QPen(colour, thickness))
		painter.drawLine(QPointF(x, 0), QPointF(x, self.height()))
		painter.setPen(Qt.PenStyle.NoPen)
		painter.setBrush(colour)
		painter.drawPolygon(QPolygonF([QPointF(x - half, 0), QPointF(x + half, 0), QPointF(x, half + 1)]))

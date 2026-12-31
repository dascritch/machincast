"""Le tableau « Paramètres fins de lecture » de la fenêtre de pré-écoute (https://github.com/dascritch/machincast/issues/823).

Il règle, pour le fade-in (colonne « Début ») et le fade-out (colonne « Fin ») d'un sonore : sa lecture (début et fin
détectés, ceux de l'indexeur sauf s'ils sont saisis à la main), son fade (coché : crossfade non nul) avec son auto (coché :
le crossfade n'est pas réglé à la main, et le point, la position et la durée sont grisés), son point (autour duquel il se place, depuis le début du fichier pour le fade-in,
depuis sa fin pour le fade-out), sa position par rapport à ce point et sa durée. Les valeurs sont celles de la fiche du
sonore, sans nouvelle colonne : les crossfades et les silences sont des colonnes, et les points et positions des
propriétés (machincast.shared.fades). La frise suit chaque changement, avant tout enregistrement ; « Revenir aux
précédents réglages » relit la base.
"""

import logging
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QDoubleSpinBox,
	QGridLayout,
	QHBoxLayout,
	QLabel,
	QPushButton,
	QSlider,
	QToolButton,
	QVBoxLayout,
	QWidget,
)

from machincast.configuration import Crossfades
from machincast.i18n import _, decimal
from machincast.interface import display, preferences
from machincast.interface.card import rank_of
from machincast.interface.fine_settings_repository import FineSettingsRepository, StoredSettings
from machincast.interface.timeline import Plan, sound_plan
from machincast.plugins.repository import Unreachable
from machincast.shared.fades import (
	ENTRY_KEY,
	LABELS,
	OUTPUT_KEY,
	POINT_ENTRY_KEY,
	POINT_OUTPUT_KEY,
	POSITIONS,
	Position,
	fade_point,
)

log = logging.getLogger(__name__)

PILL = "background: palette(highlight); color: palette(highlighted-text); border-radius: 9px; padding: 2px 12px;"
"""La pastille « Un instant, recalculs en cours » : sur le fond de sélection, aux coins arrondis."""
TENTHS = 10
"""Le curseur de durée va de dixième en dixième de seconde."""
POSITION_CHOICES: tuple[tuple[Position | None, str], ...] = (
	(None, _("According to the global settings")),
	*((position, LABELS[position]) for position in POSITIONS),
)
"""Les positions que le tableau propose, la première étant de suivre les paramètres du service."""
SIDE_TEXTS = {
	True: (POINT_ENTRY_KEY, ENTRY_KEY, _("from "), _("Fade in")),
	False: (POINT_OUTPUT_KEY, OUTPUT_KEY, _("to -"), _("Fade out")),
}
"""Par côté (True : le début), les clés du point et de la position de ses propriétés, le préfixe du point et le nom du fade."""
ARROWS = {True: Qt.ArrowType.DownArrow, False: Qt.ArrowType.RightArrow}
EDGES = {"start": (0, 1.0), "end": (1, -1.0)}
"""Le début et la fin joués : le côté de leur silence, et le sens dont il se compte (depuis le début, ou depuis la fin)."""
ROWS = (_("Playback"), _("Fade"), _("Fade point"), _("Fade position"), _("Fade durations"))
"""Ce que règle chaque commande d'un côté (Side.parts), dans leur ordre."""
COLUMNS = ("detected_start", "detected_end", "crossfade_start", "crossfade_end", "silence_detection")
"""Ce que le tableau règle dans les colonnes du sonore."""


@dataclass(frozen=True)
class Chosen:
	"""Ce que le tableau règle."""

	detected_start: timedelta | None
	detected_end: timedelta | None
	"""None : sans silence."""
	crossfade_start: timedelta | None
	crossfade_end: timedelta | None
	"""None : non réglé à la main."""
	points: Mapping[str, object]
	"""Les points et les positions propres des fondus ; une valeur None retire la clé."""
	silence_detection: bool
	"""Le sonore se joue sans ses silences détectés."""


def _silence(seconds: float) -> timedelta | None:
	"""Un silence nul est une absence de silence, dans le tableau comme en base."""
	if seconds <= 0:
		return None
	return timedelta(seconds=seconds)


def as_stored(stored: StoredSettings) -> Chosen:
	"""Les réglages de la base, tels que le tableau les montre avant qu'on n'y touche."""
	return Chosen(
		_silence(_seconds(stored.detected_start)),
		_silence(_seconds(stored.detected_end)),
		stored.crossfade_start,
		stored.crossfade_end,
		{},
		stored.silence_detection,
	)


def _seconds(value: timedelta | None) -> float:
	return ((value) or (timedelta(0))).total_seconds()


def chosen_plan(stored: StoredSettings, chosen: Chosen, defects: Crossfades) -> Plan:
	"""Le plan que ces réglages donnent au fichier. Ses silences sont manuels s'ils ont été saisis, ou s'ils changent."""
	return sound_plan(
		stored.duration,
		chosen.detected_start,
		chosen.detected_end,
		detection_silences=(chosen.silence_detection) or (stored.banked),
		start_crossfade=chosen.crossfade_start,
		end_crossfade=chosen.crossfade_end,
		defects=defects,
		audited=stored.audited,
		properties=({**stored.properties, **chosen.points}, None),
		manual=(
			("detected_start" in stored.edited_fields)
			or (_seconds(chosen.detected_start) != _seconds(stored.detected_start)),
			("detected_end" in stored.edited_fields)
			or (_seconds(chosen.detected_end) != _seconds(stored.detected_end)),
		),
	)


def save_differences(repository: FineSettingsRepository, sound: int, stored: StoredSettings, chosen: Chosen) -> bool:
	"""Écrit les réglages changés, sans rien écrire s'il n'y en a pas (faux) : les colonnes modifiées s'ajoutent aux champs
	que l'indexeur ne change plus ; les points et les positions sont des propriétés du sonore."""
	known = as_stored(stored)
	columns = {name: getattr(chosen, name) for name in COLUMNS if getattr(chosen, name) != getattr(known, name)}
	points = {key: value for key, value in chosen.points.items() if stored.properties.get(key) != value}
	changed = bool((columns) or (points))
	if changed:
		repository.save(sound, columns, points)
	return changed


def _line(controls: Sequence[QWidget]) -> QHBoxLayout:
	line = QHBoxLayout()
	for control in controls:
		line.addWidget(control)
	return line


class Exact:
	"""La valeur d'une commande qui l'arrondit : exacte, tant que ce qu'elle montre n'a pas changé. Un réglage auquel on ne
	touche pas garde ainsi les bornes que l'indexeur a mesurées (https://github.com/dascritch/machincast/issues/1283)."""

	def __init__(self, shown: Callable[[], float], show: Callable[[float], None]) -> None:
		self._shown, self._show = shown, show
		self._exact = 0.0
		self._read: float | None = None
		"""Ce que la commande montre de la valeur exacte ; None pendant qu'elle la reçoit, et le signale."""

	def put(self, seconds: float) -> None:
		self._exact, self._read = seconds, None
		self._show(seconds)
		self._read = self._shown()

	def value(self) -> float:
		if self._read in (None, self._shown()):
			return self._exact
		return self._shown()


class Side:
	"""Les commandes d'un côté, début (fade-in) ou fin (fade-out), et les clés de ses propriétés."""

	def __init__(self, *, entry: bool, decimals: int = 1) -> None:
		"""decimals : la précision de la lecture et du point, en décimales de seconde ; les flèches des commandes vont dix fois
		plus vite."""
		self.entry = entry
		self.point_key, self.position_key, prefix, name = SIDE_TEXTS[entry]
		self.automatic = 0.0
		"""Le point sans réglage propre : le silence de ce côté."""
		self.anchored = False
		"""Le point est propre au sonore, même égal à ce silence."""
		self.silence = QDoubleSpinBox()
		self.fade = QCheckBox(name)
		self.auto = QCheckBox(_("Auto"))
		self.point = QDoubleSpinBox()
		self.position = QComboBox()
		self.duration = QSlider(Qt.Orientation.Horizontal)
		self.shown = QLabel()
		for box in (self.silence, self.point):
			box.setLocale(display.NUMBERS)
			box.setDecimals(decimals)
			box.setSingleStep(10 ** (1 - decimals))
			box.setRange(0.0, 36000.0)
			box.setSuffix(_(" s"))
			box.setPrefix(prefix)
		for option, text in POSITION_CHOICES:
			self.position.addItem(text, option)
		self.exact_silence = Exact(self.silence.value, self.silence.setValue)
		self.exact_point = Exact(self.point.value, self.point.setValue)
		self.exact_duration = Exact(lambda: self.duration.value() / TENTHS, self._put_duration)
		self.duration.valueChanged.connect(self._show_duration)
		# Un clic, jamais l'affichage de ce que la base règle (https://github.com/dascritch/machincast/issues/1222).
		self.fade.clicked.connect(lambda: self.auto.setChecked(False))

	def parts(self) -> tuple[QHBoxLayout, ...]:
		"""Les commandes à montrer, une ligne pour chaque nom de ROWS."""
		rows = ((self.silence,), (self.fade, self.auto), (self.point,), (self.position,), (self.duration, self.shown))
		return tuple(_line(controls) for controls in rows)

	def follow(self, act: Callable[[], None]) -> None:
		"""Appelle act à chaque changement d'une commande."""
		for signal in (
			self.fade.toggled,
			self.auto.toggled,
			self.silence.valueChanged,
			self.point.valueChanged,
			self.position.currentIndexChanged,
			self.duration.valueChanged,
		):
			signal.connect(act)

	def fill(self, silence: timedelta | None, properties: Mapping[str, Any], fade: float, *, auto: bool) -> None:
		"""Les commandes montrent ces réglages d'un sonore ; fade : le crossfade retenu, en secondes."""
		self.automatic = _seconds(silence)
		self.exact_silence.put(self.automatic)
		self.anchored = self.point_key in properties
		self.exact_point.put(float(properties.get(self.point_key, self.automatic)))
		self.position.setCurrentIndex(rank_of(POSITION_CHOICES, properties.get(self.position_key)))
		self.show_fade(fade, auto=auto)

	def attach(self) -> None:
		"""Le fondu se place par rapport à la lecture, sans point propre."""
		self.automatic, self.anchored = self.exact_silence.value(), False
		self.exact_point.put(self.automatic)

	def put_slider(self, name: str, position: float, duration: float, defects: Crossfades) -> None:
		"""Un curseur glissé sur la frise d'un fichier de cette durée : le début joué se compte depuis le début du fichier,
		la fin jouée depuis sa fin ; le fade-in finit, le fade-out commence, à cette position, selon la position du fade."""
		if name in EDGES:
			index, sign = EDGES[name]
			self.silence.setValue(max(0.0, (duration * index) + (sign * position)))
			return
		where = (self.position.currentData()) or ({True: defects.entry, False: defects.output}[self.entry])
		if self.point.isEnabled():
			self.point.setValue(fade_point(position, self.seconds(), where, entry=self.entry, duration=duration))

	def _show_duration(self, value: int) -> None:
		self.shown.setText(_("{seconds} s").format(seconds=decimal(f"{value / TENTHS:.1f}")))

	def _put_duration(self, seconds: float) -> None:
		"""Le curseur va jusqu'au maximum des paramètres du service, comme dans la fiche du sonore, et s'allonge pour un
		fondu enregistré plus long (https://github.com/dascritch/machincast/issues/1019)."""
		tenths = round(seconds * TENTHS)
		longest = round(preferences.crossfades().maximum.total_seconds() * TENTHS)
		self.duration.setMaximum(max(longest, tenths))
		self.duration.setValue(tenths)

	def show_fade(self, seconds: float, *, auto: bool) -> None:
		"""Le fade retenu, et s'il l'est sans être réglé à la main."""
		self.fade.setChecked(seconds > 0)
		self.auto.setChecked(auto)
		self.exact_duration.put(seconds)

	def seconds(self) -> float:
		"""La durée du fade, réglée par le curseur."""
		return self.exact_duration.value()

	def controls(self) -> list[QWidget]:
		"""Ce que le fade décoché désactive, et le fade auto coché aussi, hors la case auto elle-même."""
		return [self.point, self.position, self.duration]

	def enable(self) -> None:
		"""Grise ce que le fade décoché désactive, et la case auto avec lui ; le fade auto coché grise les cellules dessous."""
		on = self.fade.isChecked()
		self.auto.setEnabled(on)
		for control in self.controls():
			control.setEnabled((on) and (not self.auto.isChecked()))

	def own(self) -> dict[str, object]:
		"""Les propriétés propres de ce côté, son point et sa position ; une valeur None retire la clé."""
		point: float | None = self.exact_point.value()
		if (point == self.automatic) and (not self.anchored):
			point = None
		return {self.point_key: point, self.position_key: self.position.currentData()}

	def played(self) -> timedelta | None:
		"""Le silence de ce côté, hors de la partie jouée ; None sans silence."""
		return _silence(self.exact_silence.value())

	def crossfade(self) -> timedelta | None:
		"""Le crossfade de ce côté : non réglé (None) en auto, même quand celui retenu est nul
		(https://github.com/dascritch/machincast/issues/1222) ; nul si le fade est décoché ; sinon celui du curseur."""
		if self.auto.isChecked():
			return None
		if not self.fade.isChecked():
			return timedelta(0)
		return timedelta(seconds=self.seconds())


class FineSettings(QWidget):
	"""Le tableau déplié ou replié d'un sonore, et ses deux boutons."""

	changed = Signal(object)
	"""Le plan que ces réglages donnent au fichier, même pas encore enregistrés."""
	saved = Signal(int)
	"""Le tableau vient d'écrire des réglages dans la base, pour ce sonore : sa fiche, si elle est ouverte, est périmée."""
	requested_check = Signal(int)
	"""La lecture revient aux valeurs de l'indexeur : la vérification complète du sonore doit les relire."""
	locked = Signal(bool)
	"""Une ré-analyse du sonore commence, ou finit : ses réglages de lecture et les curseurs de la frise se verrouillent
	(https://github.com/dascritch/machincast/issues/939)."""

	def __init__(self, repository: FineSettingsRepository, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.repository = repository
		self.sound: int | None = None
		self._stored: StoredSettings | None = None
		self._baseline: StoredSettings | None = None
		self._defects = Crossfades()
		self._filling = False
		self.sides = (Side(entry=True), Side(entry=False))
		self.header = QToolButton()
		self.header.setText(_("Fine playback settings"))
		self.header.setCheckable(True)
		self.header.setArrowType(Qt.ArrowType.RightArrow)
		self.header.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
		self.header.toggled.connect(self._unfold)
		self.silences = QCheckBox(_("Play without the detected silences"))
		self.silences.toggled.connect(self._refresh)
		self.silences.hide()
		self._waiting: set[int] = set()
		"""Le sonore dont l'audit complet est en cours."""
		self.pill = QLabel(_("One moment, recalculations in progress"))
		self.pill.setStyleSheet(PILL)
		self.pill.setAlignment(Qt.AlignmentFlag.AlignCenter)
		self.pill.hide()
		self.table = QWidget()
		self.buttons = QWidget()
		self.automatics: dict[int, QPushButton] = {}
		self._lay_out()
		self.table.hide()
		self.buttons.hide()
		for side in self.sides:
			side.follow(self._refresh)
		self.setEnabled(False)

	# ─── Montage ───────────────────────────────────────────

	def _lay_out(self) -> None:
		grid = QGridLayout(self.table)
		for column, text in enumerate((_("Start"), _("End"), _("Auto check")), start=1):
			grid.addWidget(QLabel(text), 0, column)
		start, end = self.sides
		for row, parts in enumerate(zip(ROWS, start.parts(), end.parts(), strict=True), start=1):
			grid.addWidget(QLabel(parts[0]), row, 0)
			grid.addLayout(parts[1], row, 1)
			grid.addLayout(parts[2], row, 2)
		for row, text, action in (
			(1, _("Auto values"), self._auto_playback),
			(3, _("Auto values"), self._auto_points),
			(4, _("Default values"), self._default_positions),
			(5, _("Default values"), self._default_durations),
		):
			button = QPushButton(text)
			button.clicked.connect(action)
			grid.addWidget(button, row, 3)
			self.automatics[row] = button
		self.revert = QPushButton(_("Back to previous settings"))
		self.revert.clicked.connect(self._revert)
		buttons = QHBoxLayout(self.buttons)
		buttons.addStretch(1)
		buttons.addWidget(self.revert)
		arrangement = QVBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.pill, 0, Qt.AlignmentFlag.AlignHCenter)
		arrangement.addWidget(self.silences)
		arrangement.addWidget(self.table)
		arrangement.addWidget(self.buttons)

	def _unfold(self, unfolded: bool) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		self.header.setArrowType(ARROWS[unfolded])
		self.silences.setVisible(unfolded)
		self.table.setVisible(unfolded)
		self.buttons.setVisible(unfolded)

	# ─── Lecture de la base ────────────────────────────────

	def load(self, sound: int | None, defects: Crossfades) -> None:
		"""Les réglages de ce sonore, après avoir enregistré ceux du précédent ; sans sonore, ou pour autre chose qu'un
		fichier, le tableau est grisé."""
		self.save_changes()
		self.sound = sound
		self._defects = defects
		self._stored = self._fetch()
		self._baseline = self._stored
		self.setEnabled(self._stored is not None)
		self.header.setEnabled(self._stored is not None)
		self._show_row()

	def _revert(self) -> None:
		"""Les réglages que le sonore avait à l'ouverture de la pré-écoute : enregistrés quand la souris quitte le tableau."""
		if self._baseline is not None:
			self._fill(self._baseline)
			self._refresh()

	def _fetch(self) -> StoredSettings | None:
		"""Les réglages du sonore ; None sans sonore, pour autre chose qu'un fichier de durée connue, ou sans la base."""
		if self.sound is None:
			return None
		try:
			return self.repository.stored(self.sound)
		except Unreachable as error:
			log.error(_("unreadable plan of sound {sound}: {error}").format(sound=self.sound, error=error))
			return None

	def _fill(self, stored: StoredSettings) -> None:
		"""Les commandes montrent ce que la base règle ; un crossfade non réglé montre celui que la lecture retient."""
		self._filling = True
		self.silences.setChecked(stored.silence_detection)
		plan = self._plan(stored, as_stored(stored))
		start, end = self.sides
		start.fill(stored.detected_start, stored.properties, plan.start_crossfade, auto=stored.crossfade_start is None)
		end.fill(stored.detected_end, stored.properties, plan.end_crossfade, auto=stored.crossfade_end is None)
		self._filling = False

	def _plan(self, stored: StoredSettings, chosen: Chosen) -> Plan:
		return chosen_plan(stored, chosen, self._defects)

	def settings(self) -> Chosen:
		start, end = self.sides
		points = {**start.own(), **end.own()}
		silences = self.silences.isChecked()
		return Chosen(start.played(), end.played(), start.crossfade(), end.crossfade(), points, silences)

	def _refresh(self) -> None:
		"""Grise ce que le fade décoché désactive, puis envoie le plan que donnent les réglages."""
		if (self._filling) or (self._stored is None):
			return
		for side in self.sides:
			side.enable()
		self.changed.emit(self._plan(self._stored, self.settings()))

	# ─── Les curseurs de la frise ──────────────────────────

	def put_slider(self, name: str, position: float) -> None:
		"""Un curseur glissé sur la frise règle son côté."""
		if self._stored is not None:
			side = self.sides[int(name in ("end", "fade_out"))]
			side.put_slider(name, position, self._stored.duration.total_seconds(), self._defects)

	# ─── Les boutons ───────────────────────────────────────

	def _auto_playback(self) -> None:
		"""La lecture revient aux silences que l'indexeur mesure : les valeurs saisies sont oubliées, et la vérification
		complète les relit."""
		if self.sound is None:
			return
		self.repository.measure_silences_again(self.sound)
		self._waiting.add(self.sound)
		self._show_lock()
		self.requested_check.emit(self.sound)

	def finish_audit(self, sound: int) -> None:
		"""L'audit complet de ce sonore est fini : le tableau relit la base, où seules ont changé les valeurs de la ligne
		Lecture, et se déverrouille (https://github.com/dascritch/machincast/issues/939)."""
		if sound not in self._waiting:
			return
		self._waiting.discard(sound)
		self._stored = self._fetch()
		self._show_row()

	def _show_row(self) -> None:
		"""Les commandes montrent la ligne du sonore, la frise suit, et le verrou de son audit se met à jour."""
		if self._stored is not None:
			self._fill(self._stored)
			self._refresh()
		self._show_lock()

	def _show_lock(self) -> None:
		"""Grise les réglages de lecture et montre la pastille tant que l'audit du sonore montré est en cours."""
		waiting = self.sound in self._waiting
		self.table.setEnabled(not waiting)
		self.buttons.setEnabled(not waiting)
		self.silences.setEnabled(not waiting)
		self.pill.setVisible(waiting)
		self.locked.emit(waiting)

	def _auto_points(self) -> None:
		for side in self.sides:
			side.attach()

	def _default_positions(self) -> None:
		for side in self.sides:
			side.position.setCurrentIndex(0)

	def _default_durations(self) -> None:
		"""Les crossfades ne sont plus réglés à la main : le tableau montre ceux que la lecture retient alors."""
		if self._stored is None:
			return
		plan = self._plan(self._stored, replace(self.settings(), crossfade_start=None, crossfade_end=None))
		for side, fade in zip(self.sides, (plan.start_crossfade, plan.end_crossfade), strict=True):
			side.show_fade(fade, auto=True)

	def leaveEvent(self, event: QEvent) -> None:
		"""La souris quitte le tableau : les réglages changés sont enregistrés."""
		self.save_changes()
		super().leaveEvent(event)

	def save_changes(self) -> None:
		"""Écrit les réglages changés, s'il y en a."""
		if (self.sound is None) or (self._stored is None):
			return
		if save_differences(self.repository, self.sound, self._stored, self.settings()):
			self.saved.emit(self.sound)
			self._stored = self._fetch()

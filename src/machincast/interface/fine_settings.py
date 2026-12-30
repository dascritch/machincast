"""Le tableau « Paramètres fins de lecture » de la fenêtre de pré-écoute (https://github.com/dascritch/machincast/issues/823).

Il règle, pour le fade-in (colonne « Début ») et le fade-out (colonne « Fin ») d'un sonore : sa lecture (début et fin
détectés, ceux de l'indexeur sauf s'ils sont saisis à la main), son fade (coché : crossfade non nul) avec son auto (coché :
le crossfade n'est pas réglé à la main, et le point, la position et la durée sont grisés), son point (autour duquel il se place, depuis le début du fichier pour le fade-in,
depuis sa fin pour le fade-out), sa position par rapport à ce point et sa durée. Les valeurs sont celles de la fiche du
sonore, sans nouvelle colonne : les crossfades et les silences sont des colonnes, et les points et positions des
propriétés (machincast.shared.fades). La frise suit chaque changement, avant tout enregistrement ; « Revenir aux
précédents réglages » relit la base.
"""

from datetime import timedelta
from typing import Any

import psycopg
from psycopg.rows import TupleRow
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
from machincast.i18n import _
from machincast.interface.card import rank_of
from machincast.interface.queries import sounds as queries
from machincast.interface.timeline import Plan, sound_plan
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

PILL = "background: palette(highlight); color: palette(highlighted-text); border-radius: 9px; padding: 2px 12px;"
"""La pastille « Un instant, recalculs en cours » : sur le fond de sélection, aux coins arrondis."""
TENTHS = 10
"""Le curseur de durée va de dixième en dixième de seconde."""
LONGEST_FADE = 10
"""La plus longue durée de fade que propose le curseur, en secondes : aucun fade n'est plus long en radio."""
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
Row = tuple[Any, ...]
"""La ligne de plan d'un sonore (machincast.interface.queries.plan_row)."""


def _seconds(value: object) -> float:
	"""Les secondes d'une durée, au dixième : la précision des cellules du tableau, qui n'a pas à changer ce qu'il ne
	touche pas."""
	if isinstance(value, timedelta):
		return round(value.total_seconds(), 1)
	return 0.0


def _silence(seconds: float) -> timedelta | None:
	"""Un silence nul est une absence de silence, dans le tableau comme en base
	(https://github.com/dascritch/machincast/issues/1222)."""
	if seconds <= 0:
		return None
	return timedelta(seconds=seconds)


def _same(first: object, second: object) -> bool:
	"""Deux durées égales au dixième, une durée nulle différant d'une durée non réglée (None)."""
	return ((first is None) == (second is None)) and (_seconds(first) == _seconds(second))


class Side:
	"""Les commandes d'un côté, début (fade-in) ou fin (fade-out), et les clés de ses propriétés."""

	def __init__(self, *, entry: bool) -> None:
		self.entry = entry
		self.point_key, self.position_key, prefix, name = SIDE_TEXTS[entry]
		self.automatic = 0.0
		"""Le point sans réglage propre : le silence détecté de ce côté."""
		self.silence = QDoubleSpinBox()
		self.fade = QCheckBox(name)
		self.auto = QCheckBox(_("Auto"))
		self.point = QDoubleSpinBox()
		self.position = QComboBox()
		self.duration = QSlider(Qt.Orientation.Horizontal)
		self.shown = QLabel()
		for box in (self.silence, self.point):
			box.setDecimals(1)
			box.setRange(0.0, 36000.0)
			box.setSuffix(_(" s"))
			box.setPrefix(prefix)
		self.duration.setRange(0, LONGEST_FADE * TENTHS)
		for option, text in POSITION_CHOICES:
			self.position.addItem(text, option)
		self.duration.valueChanged.connect(self._show_duration)
		# Un clic, jamais l'affichage de ce que la base règle (https://github.com/dascritch/machincast/issues/1222).
		self.fade.clicked.connect(lambda: self.auto.setChecked(False))

	def _show_duration(self, value: int) -> None:
		self.shown.setText(_("{seconds} s").format(seconds=f"{value / TENTHS:.1f}"))

	def put_duration(self, seconds: float) -> None:
		self.duration.setValue(round(seconds * TENTHS))

	def show_fade(self, seconds: float, *, auto: bool) -> None:
		"""Le fade retenu, et s'il l'est sans être réglé à la main."""
		self.fade.setChecked(seconds > 0)
		self.auto.setChecked(auto)
		self.put_duration(seconds)

	def seconds(self) -> float:
		"""La durée du fade, réglée par le curseur."""
		return self.duration.value() / TENTHS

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
		point = None
		if self.point.value() != self.automatic:
			point = self.point.value()
		return {self.point_key: point, self.position_key: self.position.currentData()}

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

	def __init__(self, connection: psycopg.Connection[TupleRow], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.connection = connection
		self.sound: int | None = None
		self._row: Row | None = None
		self._baseline: Row | None = None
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
		self._banked = False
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
			self._follow(side)
		self.setEnabled(False)

	# ─── Montage ───────────────────────────────────────────

	def _lay_out(self) -> None:
		grid = QGridLayout(self.table)
		for column, text in enumerate((_("Start"), _("End"), _("Auto check")), start=1):
			grid.addWidget(QLabel(text), 0, column)
		names = (_("Playback"), _("Fade"), _("Fade point"), _("Fade position"), _("Fade durations"))
		for row, text in enumerate(names, start=1):
			grid.addWidget(QLabel(text), row, 0)
		for column, side in enumerate(self.sides, start=1):
			durations = QHBoxLayout()
			durations.addWidget(side.duration, 1)
			durations.addWidget(side.shown)
			grid.addWidget(side.silence, 1, column)
			fade = QHBoxLayout()
			fade.addWidget(side.fade)
			fade.addWidget(side.auto)
			grid.addLayout(fade, 2, column)
			grid.addWidget(side.point, 3, column)
			grid.addWidget(side.position, 4, column)
			grid.addLayout(durations, 5, column)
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

	def _follow(self, side: Side) -> None:
		"""Un changement de commande met à jour ce qui est grisé, puis la frise."""
		side.fade.toggled.connect(self._refresh)
		side.auto.toggled.connect(self._refresh)
		for box in (side.silence, side.point):
			box.valueChanged.connect(self._refresh)
		side.position.currentIndexChanged.connect(self._refresh)
		side.duration.valueChanged.connect(self._refresh)

	# ─── Lecture de la base ────────────────────────────────

	def load(self, sound: int | None, defects: Crossfades) -> None:
		"""Les réglages de ce sonore, après avoir enregistré ceux du précédent ; sans sonore, ou pour autre chose qu'un
		fichier, le tableau est grisé."""
		self.save_changes()
		self.sound = sound
		self._defects = defects
		self._row = self._fetch()
		self._baseline = self._row
		self.setEnabled(self._row is not None)
		self.header.setEnabled(self._row is not None)
		self._show_row()

	def _revert(self) -> None:
		"""Les réglages que le sonore avait à l'ouverture de la pré-écoute : enregistrés quand la souris quitte le tableau."""
		if self._baseline is not None:
			self._fill(self._baseline)
			self._refresh()

	def _fetch(self) -> Row | None:
		"""La ligne de plan du sonore ; None sans sonore, ou pour autre chose qu'un fichier de durée connue."""
		if self.sound is None:
			return None
		with self.connection.transaction():
			row = queries.plan_row(self.connection, None, self.sound)
			self._banked = queries.banks_detect_silences(self.connection, self.sound)
		if (row is None) or (row[0] != "file") or (not isinstance(row[1], timedelta)):
			return None
		return tuple(row)

	def _fill(self, row: Row) -> None:
		"""Les commandes montrent ce que la base règle ; un crossfade non réglé montre celui que la lecture retient."""
		_kind, _duration, start, end, detection, cd, cf, _audited, *rules = row
		properties = rules[4] or {}
		self._filling = True
		self.silences.setChecked(bool(detection))
		plan = self._plan(row)
		for side, silence, own, fade in (
			(self.sides[0], start, cd, plan.start_crossfade),
			(self.sides[1], end, cf, plan.end_crossfade),
		):
			side.automatic = _seconds(silence)
			side.silence.setValue(_seconds(silence))
			side.point.setValue(float(properties.get(side.point_key, side.automatic)))
			side.position.setCurrentIndex(rank_of(POSITION_CHOICES, properties.get(side.position_key)))
			side.show_fade(fade, auto=own is None)
		self._filling = False

	def _plan(self, row: Row, settings: Row | None = None) -> Plan:
		"""Le plan du fichier : celui de la base, ou avec les réglages du tableau."""
		_kind, duration, start, end, _detection, cd, cf, audited, *rules = row
		properties = dict(rules[4] or {})
		manual = self._manual(row, settings)
		if settings is not None:
			start, end, cd, cf, own = settings
			properties.update(own)
		return sound_plan(
			duration,
			start,
			end,
			detection_silences=self.silences.isChecked() or self._banked,
			start_crossfade=cd,
			end_crossfade=cf,
			defects=self._defects,
			audited=bool(audited),
			properties=(properties, None),
			manual=manual,
		)

	@staticmethod
	def _manual(row: Row, settings: Row | None) -> tuple[bool, bool]:
		"""Les silences réglés à la main : saisis avant, ou changés dans le tableau."""
		edited = row[-1] or []
		start, end = (settings or row[2:4])[:2]
		return (
			("detected_start" in edited) or (_seconds(start) != _seconds(row[2])),
			("detected_end" in edited) or (_seconds(end) != _seconds(row[3])),
		)

	def settings(self) -> Row:
		"""Ce que le tableau règle : silences (None sans silence), crossfades (None : non réglé à la main) et propriétés
		propres."""
		start, end = self.sides
		silences = [_silence(side.silence.value()) for side in self.sides]
		return (silences[0], silences[1], start.crossfade(), end.crossfade(), {**start.own(), **end.own()})

	def _refresh(self) -> None:
		"""Grise ce que le fade décoché désactive, puis envoie le plan que donnent les réglages."""
		if (self._filling) or (self._row is None):
			return
		for side in self.sides:
			side.enable()
		self.changed.emit(self._plan(self._row, self.settings()))

	# ─── Les curseurs de la frise ──────────────────────────

	def put_slider(self, name: str, position: float) -> None:
		"""Un curseur glissé sur la frise règle son côté : le début joué depuis le début du fichier, la fin jouée depuis sa
		fin ; le fade-in finit, le fade-out commence, à cette position du fichier, selon la position du fade."""
		if self._row is None:
			return
		if name in EDGES:
			index, sign = EDGES[name]
			silence = (self._row[1].total_seconds() * index) + (sign * position)
			self.sides[index].silence.setValue(max(0.0, silence))
			return
		index = int(name == "fade_out")
		side = self.sides[index]
		wanted = (self._defects.entry, self._defects.output)[index]
		if not side.point.isEnabled():
			return
		where = side.position.currentData() or wanted
		duration = self._row[1].total_seconds()
		side.point.setValue(fade_point(position, side.seconds(), where, entry=side.entry, duration=duration))

	# ─── Les boutons ───────────────────────────────────────

	def _auto_playback(self) -> None:
		"""La lecture revient aux silences que l'indexeur mesure : les valeurs saisies sont oubliées, et la vérification
		complète les relit."""
		if self.sound is None:
			return
		with self.connection.transaction():
			queries.forget_edited(self.connection, self.sound, ["detected_start", "detected_end"])
		self._waiting.add(self.sound)
		self._show_lock()
		self.requested_check.emit(self.sound)

	def finish_audit(self, sound: int) -> None:
		"""L'audit complet de ce sonore est fini : le tableau relit la base, où seules ont changé les valeurs de la ligne
		Lecture, et se déverrouille (https://github.com/dascritch/machincast/issues/939)."""
		if sound not in self._waiting:
			return
		self._waiting.discard(sound)
		self._row = self._fetch()
		self._show_row()

	def _show_row(self) -> None:
		"""Les commandes montrent la ligne du sonore, la frise suit, et le verrou de son audit se met à jour."""
		if self._row is not None:
			self._fill(self._row)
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
			side.point.setValue(side.automatic)

	def _default_positions(self) -> None:
		for side in self.sides:
			side.position.setCurrentIndex(0)

	def _default_durations(self) -> None:
		"""Les crossfades ne sont plus réglés à la main : le tableau montre ceux que la lecture retient alors."""
		if self._row is None:
			return
		start, end, _cd, _cf, own = self.settings()
		plan = self._plan(self._row, (start, end, None, None, own))
		for side, fade in zip(self.sides, (plan.start_crossfade, plan.end_crossfade), strict=True):
			side.show_fade(fade, auto=True)

	def leaveEvent(self, event: QEvent) -> None:
		"""La souris quitte le tableau : les réglages changés sont enregistrés."""
		self.save_changes()
		super().leaveEvent(event)

	def save_changes(self) -> None:
		"""Écrit les réglages changés, sans rien écrire s'il n'y en a pas : les colonnes modifiées s'ajoutent aux champs
		que l'indexeur ne change plus ; les points et les positions sont des propriétés du sonore."""
		if (self.sound is None) or (self._row is None):
			return
		changed = self._changed(self._row)
		stored = self._row[12] or {}
		own = {key: value for key, value in self.settings()[4].items() if stored.get(key) != value}
		if not (changed or own):
			return
		with self.connection.transaction():
			edited = queries.edited_fields(self.connection, self.sound) or []
			kept = list(dict.fromkeys([*edited, *(field for field in changed if field != "silence_detection")]))
			queries.update_fields(self.connection, self.sound, list(changed), list(changed.values()), {}, kept)
			queries.write_properties(self.connection, self.sound, own)
		self.saved.emit(self.sound)
		self._row = self._fetch()

	def _changed(self, row: Row) -> dict[str, object]:
		"""Les colonnes que le tableau a changées, avec leur valeur."""
		start, end, cd, cf, _own = self.settings()
		wanted = {"detected_start": start, "detected_end": end, "crossfade_start": cd, "crossfade_end": cf}
		silences = [_silence(_seconds(silence)) for silence in row[2:4]]
		known = dict(zip(wanted, (*silences, row[5], row[6]), strict=True))
		changes = {field: value for field, value in wanted.items() if not _same(value, known[field])}
		if self.silences.isChecked() != bool(row[4]):
			changes["silence_detection"] = self.silences.isChecked()
		return changes

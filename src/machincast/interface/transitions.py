"""L'onglet « Enchaînements » : voir et entendre comment un sonore en suit un autre à l'antenne
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Deux pistes (Track), le sonore sortant au-dessus de l'entrant, sur le même temps. Chacune a son sonore, un son de référence
avant qu'il soit choisi, et les réglages à essayer. La place des deux sonores ne se règle pas : elle vient de leurs fondus, par les
règles de Machin player (machincast.interface.transition_rules).

L'écoute se fait sur la sortie de pré-écoute, et arrête la fenêtre de pré-écoute. Les extraits se décodent hors du fil de
l'interface. Leur mélange, calculé à l'écoute, se joue depuis la mémoire : aucun son n'est écrit sur le disque.
"""

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from functools import partial
from typing import Any

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
	QHBoxLayout,
	QLabel,
	QPushButton,
	QSizePolicy,
	QSpinBox,
	QToolButton,
	QVBoxLayout,
	QWidget,
)

from machincast.configuration import Audio
from machincast.i18n import _
from machincast.interface import display, icons, preferences, scrolling
from machincast.interface.device_choice import DeviceChoice
from machincast.interface.fine_settings_repository import Edge
from machincast.interface.preview import READING, play_icon, stop_icon
from machincast.interface.preview_player import Player, Source
from machincast.interface.timeline import Plan, seconds
from machincast.interface.transition_cues import Cue
from machincast.interface.transition_fields import INSIDE, Fields
from machincast.interface.transition_lane import Lane, Level, View, global_levels
from machincast.interface.transition_mixer import Mixer, Side, ending, starting
from machincast.interface.transition_pieces import Piece, Tone, TransitionPorts, read_piece, tone_piece
from machincast.interface.transition_rules import EMPTY, NO_MIX, RATE, Excerpt, Transition, Voice, mixed, transition
from machincast.interface.wave_port import DecodingFailure
from machincast.plugins.repository import Unreachable
from machincast.shared.result import Err, Ok

TITLE = _("Transitions")
LOW, HIGH = Tone(400), Tone(1000)
"""Les sons de référence qui s'enchaînent à l'ouverture, avant qu'un sonore soit choisi."""
AROUND = (2, 5)
"""Les secondes à écouter avant l'enchaînement, et après, au moins et au plus."""
AROUND_AT_FIRST = 3
MARGIN = 5.0
"""Secondes décodées de part et d'autre de ce que montre une piste : un petit changement de réglage n'attend pas."""
SETTINGS_WIDTH = 320
"""Points du choix des réglages, au plus : un long nom de banque s'y abrège."""
HEADINGS = (_("Outgoing sound"), _("Incoming sound"))
SEPARATE = _("The two sounds do not overlap, they are played end to end, at full volume: {reasons}.")
OUTGOING_UNHEARD = {
	(False, False): _("the outgoing sound has no end crossfade"),
	(True, False): _("the end crossfade of the outgoing sound falls after the end of its playback"),
}
INCOMING_UNHEARD = {
	(False, False): _("the incoming sound has no start crossfade"),
	(True, False): _("the start crossfade of the incoming sound falls before the start of its playback"),
}
"""Pourquoi un fondu ne s'entend pas, selon qu'il est réglé, et qu'il s'entend : placé après la fin détectée, ou avant le
début détecté, il n'a rien où s'entendre sans silence de ce côté."""
REMEDIES: dict[Edge, tuple[tuple[dict[str, Any], str], ...]] = {
	"start": (
		(
			{"entry_position": INSIDE["start"]},
			_(
				"The fade-in of the incoming sound has only {heard} to play in: its position “starts”, or the fades moved "
				"back, would give it {possible}."
			),
		),
		(
			{"first_peak": None},
			_(
				"A peak above the peak limit reduces the fade-in of the incoming sound to {heard}, instead of {possible}."
			),
		),
	),
	"end": (
		(
			{"output_position": INSIDE["end"]},
			_(
				"The fade-out of the outgoing sound has only {heard} to play in: its position “ends”, or the fades moved "
				"back, would give it {possible}."
			),
		),
		(
			{"last_peak": None},
			_(
				"A peak above the peak limit reduces the fade-out of the outgoing sound to {heard}, instead of {possible}."
			),
		),
	),
}
"""Ce qui rallongerait un fondu raccourci, faute de silence où se jouer ou à cause d'un pic, et ce que l'onglet en dit."""
FADES = {"start": "fade_in", "end": "fade_out"}
"""Le curseur du fondu d'une piste, selon le côté qui s'enchaîne."""
NOWHERE = (0.0, -1.0)
"""La partie décodée d'un sonore dont rien n'est encore demandé."""


def summary(played: Transition, outgoing: Plan, incoming: Plan) -> str:
	"""La durée de la superposition, ou pourquoi les deux sonores se jouent bout à bout."""
	if played.overlaps:
		return _("The two sounds overlap for {seconds}.").format(seconds=seconds(played.outgoing.end))
	reasons = (
		OUTGOING_UNHEARD.get((outgoing.end_crossfade > 0, bool(outgoing.placement().output_fade))),
		INCOMING_UNHEARD.get((incoming.start_crossfade > 0, bool(incoming.placement().entry_fade))),
	)
	return SEPARATE.format(reasons=_(" and ").join(filter(None, reasons)))


def heard(plan: Plan, edge: Edge) -> float:
	"""Les secondes que dure à l'antenne le fondu de ce côté."""
	placement = plan.placement()
	return {"start": placement.entry_fade, "end": placement.output_fade}[edge].total_seconds()


def shortened(plan: Plan, edge: Edge) -> str:
	"""Pourquoi l'antenne raccourcit ce fondu, s'il l'est."""
	lasts = heard(plan, edge)
	for changes, text in REMEDIES[edge]:
		possible = heard(replace(plan, **changes), edge)
		if possible > lasts:
			return text.format(heard=seconds(lasts), possible=seconds(possible))
	return ""


class Track(QWidget):
	"""Une piste : sa frise, et ses commandes, que montre le bloc de son sonore (transition_mixer.Side)."""

	changed = Signal()
	"""Un autre sonore, ou d'autres réglages."""
	saving = Signal(int)
	"""Ses réglages sont à enregistrer là où le sont ceux de ce rang (Piece.settings)."""
	opened_card = Signal(int)
	"""La fiche de ce sonore est demandée."""

	def __init__(self, heading: str, piece: Piece, parent: QWidget, *, entry: bool) -> None:
		super().__init__(parent)
		self.name = QLabel(self)
		self.name.setWordWrap(True)
		# Un long titre passe à la ligne, sans élargir son bloc.
		policy = self.name.sizePolicy()
		policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
		self.name.setSizePolicy(policy)
		self.card = QToolButton(self)
		self.card.setObjectName("card")
		self.card.setIcon(icons.icon("sound"))
		self.card.setText(_("Card…"))
		self.card.setToolTip(_("Open the card of the sound"))
		self.card.clicked.connect(lambda: self.opened_card.emit(self.piece.source))
		self.choose = QPushButton(_("Choose a sound…"), self)
		self.choose.setObjectName("choose")
		self.settings = DeviceChoice(self)
		self.settings.setObjectName("settings")
		self.settings.setMaximumWidth(SETTINGS_WIDTH)
		self.settings.setToolTip(
			_("The fades to try: those the sound has on its own, through one of its banks, or by default")
		)
		self.settings.currentIndexChanged.connect(self._settle)
		self.fields = Fields(self, entry=entry)
		self.fields.edited.connect(self._edit)
		self.fields.revert.clicked.connect(self._settle)
		self.fields.menu.triggered.connect(lambda action: self.saving.emit(action.data()))
		self.lane = Lane(self, entry=entry)
		# Pendant le glissement, la piste garde son cadre : le suivre déplacerait le temps sous la souris.
		self.lane.dropped_slider.connect(self.fields.slide)
		self.lane.dropped_slider.connect(self.changed)
		self.lane.setAccessibleName(heading)
		arrangement = QVBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addWidget(self.lane)
		self.take(piece)

	def take(self, piece: Piece, setting: int = 0) -> None:
		"""Ce sonore, à la place du précédent, avec ces réglages."""
		self.piece = piece
		self.excerpt = EMPTY
		self.error = ""
		"""Pourquoi il ne se décode pas."""
		self._part = NOWHERE
		"""La partie du fichier qui se décode, ou qui l'est."""
		self._decoded: Future[Excerpt] = Future()
		self.name.setText(piece.title)
		self.card.setEnabled(not isinstance(piece.source, Tone))
		self.settings.blockSignals(True)
		self.settings.clear()
		self.fields.menu.clear()
		for rank, choice in enumerate(piece.settings):
			self.settings.addItem(choice.name)
			action = self.fields.menu.addAction(choice.saving)
			action.setData(rank)
		self.settings.setCurrentIndex(min(setting, len(piece.settings) - 1))
		self.settings.blockSignals(False)
		self._settle()

	def _settle(self) -> None:
		"""Prend les réglages choisis, tels qu'enregistrés."""
		setting = self.piece.settings[self.settings.currentIndex()]
		self.plan = setting.plan
		self.fields.fill(self.piece.stored, self.plan, setting.target)
		self.lane.locked = not self.fields.own
		self._change()

	def _edit(self) -> None:
		"""Essaie les réglages que montrent les commandes."""
		self.plan = self.fields.plan(preferences.crossfades())
		self._change()

	def _change(self) -> None:
		self.fields.revert.setEnabled(self.fields.changed())
		self.changed.emit()

	def show_part(self, voice: Voice, begin: float, end: float, *, fading: bool, decoder: ThreadPoolExecutor) -> None:
		"""Cadre la piste entre ces deux instants de l'enchaînement, et la fait décoder s'il le faut. Le crochet est là où la
		lecture se coupe. fading : les fondus s'appliquent ; sans superposition, l'antenne n'en joue aucun, et la piste n'en
		montre pas."""
		plan, edge, origin = self.plan, self.fields.edge, voice.origin
		bounds, fades = {"start": origin + voice.start, "end": origin + voice.end}, plan.sliders()
		view = View(origin + begin, origin + end, (bounds["start"], bounds["end"]))
		start_crossfade, end_crossfade = plan.start_crossfade * fading, plan.end_crossfade * fading
		self.lane.display(replace(plan, start_crossfade=start_crossfade, end_crossfade=end_crossfade), plan.duration)
		self.lane.show_sliders({edge: bounds[edge]} | {name: fades[name] for name in {FADES[edge]} & fades.keys()})
		self.lane.frame(view)
		start, end = max(0.0, view.start), max(0.0, min(plan.duration, view.end))
		if not (self._part[0] <= start <= end <= self._part[1]):
			self._part = (max(0.0, start - MARGIN), min(plan.duration, end + MARGIN))
			self._decoded = decoder.submit(self.piece.decode, self._part[0], self._part[1] - self._part[0])
			self.excerpt = EMPTY
		self.lane.show_excerpt(self.excerpt)

	def follow(self) -> None:
		"""Prend l'extrait dès qu'il est décodé, une seule fois."""
		if not self._decoded.done():
			return
		decoded, self._decoded = self._decoded, Future()
		try:
			self.excerpt = decoded.result()
		except DecodingFailure as error:
			self.error = _("{title}: {error}").format(title=self.piece.title, error=error)
		self.lane.show_excerpt(self.excerpt)


class TransitionScreen(QWidget):
	listening = Signal()
	"""L'écoute commence : la fenêtre de pré-écoute s'arrête."""
	opened_card = Signal(int)
	"""La fiche de ce sonore est demandée."""

	def __init__(self, ports: TransitionPorts, audio: Audio, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.ports = ports
		self.player = Player(audio.output, audio.preview, port=ports.playback)
		self._since = 0.0
		"""L'instant de l'enchaînement où l'écoute a commencé."""
		self.decoder = ThreadPoolExecutor(max_workers=1, thread_name_prefix="transition")
		self.refusal = ""
		"""Pourquoi le dernier sonore choisi n'a pas été pris."""
		defects = preferences.crossfades()
		self.outgoing = Track(HEADINGS[0], tone_piece(LOW, defects), self, entry=False)
		self.incoming = Track(HEADINGS[1], tone_piece(HIGH, defects), self, entry=True)
		self.ending = self._block(HEADINGS[0], self.outgoing)
		self.starting = self._block(HEADINGS[1], self.incoming)
		self.mixer = Mixer(self)
		self.mix = NO_MIX
		"""Le son de la dernière écoute."""
		self.before, self.after = self._around(), self._around()
		self._lay_out()
		self._prepare()
		for track in (self.outgoing, self.incoming):
			track.changed.connect(self._prepare)
			track.choose.clicked.connect(partial(self._choose, track))
			track.saving.connect(partial(self._save, track))
			track.opened_card.connect(self.opened_card)
		# Le recul est commun à tous les sonores : essayé d'un côté, il vaut de l'autre.
		first, second = self.outgoing.fields.recede, self.incoming.fields.recede
		first.currentIndexChanged.connect(second.setCurrentIndex)
		second.currentIndexChanged.connect(first.setCurrentIndex)
		# Les noms que l'aide contextuelle de l'onglet cherche.
		self.outgoing.lane.setObjectName("outgoing")
		self.incoming.lane.setObjectName("incoming")
		self.outgoing.fields.side.duration.setObjectName("fields")
		self.outgoing.fields.save.setObjectName("save")
		self.outgoing.fields.revert.setObjectName("revert")
		self.outgoing.lane.placed.connect(lambda position: self.play(position - self.played.outgoing.origin))
		self.incoming.lane.placed.connect(lambda position: self.play(position - self.played.incoming.origin))
		self._reading = QTimer(self)
		self._reading.setInterval(READING)
		self._reading.timeout.connect(self._follow)
		self._reading.start()

	def _block(self, heading: str, track: Track) -> Side:
		return Side(heading, (track.name, track.card), (track.choose, track.settings), track.fields, self)

	def change_audio(self, audio: Audio) -> None:
		"""Les réglages du service ont changé : la sortie de pré-écoute, et les fondus par défaut."""
		self.halt()
		self.player = Player(audio.output, audio.preview, port=self.ports.playback)
		self.refresh()

	def _around(self) -> QSpinBox:
		"""Combien de secondes écouter d'un côté de l'enchaînement."""
		box = QSpinBox(self)
		box.setRange(*AROUND)
		box.setValue(AROUND_AT_FIRST)
		box.setSuffix(_(" s"))
		box.valueChanged.connect(lambda _value: self._prepare())
		return box

	def _lay_out(self) -> None:
		self.swap = QPushButton(_("Swap the two sounds"), self)
		self.swap.clicked.connect(self._swap)
		self.listen = QPushButton(play_icon(), _("Listen to the transition"), self)
		self.listen.clicked.connect(lambda: self.play(self._begin()))
		self.stop = QPushButton(stop_icon(), _("Stop listening"), self)
		self.stop.clicked.connect(self.halt)
		self.message = QLabel(self)
		self.message.setWordWrap(True)
		# De quoi dire qu'un fondu est raccourci sans déplacer la commande qui le règle.
		self.message.setMinimumHeight(2 * self.message.fontMetrics().lineSpacing())
		self.message.setAlignment(Qt.AlignmentFlag.AlignTop)
		commands = QHBoxLayout()
		commands.addWidget(self.listen)
		commands.addWidget(self.stop)
		commands.addWidget(QLabel(_("from"), self))
		commands.addWidget(self.before)
		commands.addWidget(QLabel(_("before to"), self))
		commands.addWidget(self.after)
		commands.addWidget(QLabel(_("after"), self))
		commands.addStretch(1)
		commands.addWidget(self.swap)
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.outgoing)
		arrangement.addWidget(self.incoming)
		arrangement.addWidget(self.message)
		arrangement.addLayout(commands)
		desk = QHBoxLayout()
		desk.addWidget(self.ending, 1)
		desk.addWidget(self.mixer)
		desk.addWidget(self.starting, 1)
		arrangement.addLayout(desk)
		arrangement.addStretch(1)
		scrolling.Scrolling(self)
		scrolling.prepare(self)

	def _begin(self) -> float:
		"""L'instant où commence ce qui se montre et s'écoute."""
		return self.played.begins - self.before.value()

	def _prepare(self) -> None:
		"""Place les deux sonores selon leurs réglages ; l'écoute en cours ne les suivrait pas, elle s'arrête."""
		first, second = self.outgoing.plan, self.incoming.plan
		self.played = transition(first.placement(), second.placement(), (first.gain, second.gain))
		begin, end = self._begin(), self.played.ends + self.after.value()
		overlaps = self.played.overlaps
		self.outgoing.lane.show_levels(self._levels(self.outgoing))
		self.incoming.lane.show_levels(self._levels(self.incoming))
		self.outgoing.show_part(self.played.outgoing, begin, end, fading=overlaps, decoder=self.decoder)
		self.incoming.show_part(self.played.incoming, begin, end, fading=overlaps, decoder=self.decoder)
		self.halt()

	def _levels(self, track: Track) -> tuple[Level, ...]:
		"""Les seuils des paramètres du service, montrés avec les réglages par défaut seulement."""
		if not track.fields.by_default:
			return ()
		peak_limit = preferences.crossfades().peak_limit
		return global_levels(self.ports.silence_threshold(), peak_limit, track.piece.stored.properties)

	def _show(self) -> None:
		"""Montre où en sont les décodages et l'écoute, et la tête de lecture, commune aux deux pistes."""
		ready = EMPTY not in (self.outgoing.excerpt, self.incoming.excerpt)
		display.set_preview(
			self.listen, active=ready, tooltip=_("Listen to the transition on the pre-listen output, never on air")
		)
		self.listen.setHidden(self.player.active())
		self.stop.setVisible(self.player.active())
		first, second = self.outgoing.plan, self.incoming.plan
		said = [
			summary(self.played, first, second),
			shortened(first, "end"),
			shortened(second, "start"),
			self.refusal,
		]
		if self.player.error is not None:
			said.append(_("Playback impossible: {error}").format(error=self.player.error))
		self.message.setText("\n".join(filter(None, (*said, self.outgoing.error, self.incoming.error))))
		self._show_head()

	def _show_head(self) -> None:
		"""La tête de lecture, commune aux deux pistes, et la mixette à cet instant. Sans écoute, il n'y a pas de tête, et la
		mixette montre le début de l'enchaînement."""
		instant, mix = self._begin(), NO_MIX
		heads: tuple[float | None, float | None] = (None, None)
		position = self.player.position()
		if position is not None:
			instant, mix = self._since + position, self.mix
			heads = (self.played.outgoing.origin + instant, self.played.incoming.origin + instant)
		self.outgoing.lane.put_head(heads[0])
		self.incoming.lane.put_head(heads[1])
		self.mixer.show_mix(self.played.faders(instant), mix.readings(instant - self._begin()))
		self.outgoing.lane.show_legend(ending(self.played.outgoing.end - instant))
		self.incoming.lane.show_legend(starting(instant))

	def put(self, outgoing: Cue, incoming: Cue) -> None:
		"""Deux sonores de l'antenne, chacun avec les réglages de ce qui le fait jouer
		(https://github.com/dascritch/machincast/issues/1288)."""
		self._take(self.outgoing, outgoing.sound, bank=outgoing.bank)
		refused = self.refusal
		self._take(self.incoming, incoming.sound, bank=incoming.bank)
		self.refusal = (self.refusal) or (refused)
		self._show()

	def _choose(self, track: Track) -> None:
		"""Le sonore choisi dans la liste des sonores."""
		for chosen in self.ports.choose(self, "sound", "", one=True):
			self._take(track, chosen)

	def _take(self, track: Track, source: int | Tone, setting: int = 0, *, bank: int | None = None) -> None:
		"""Le met sur la piste, avec les réglages de ce rang, ou de cette banque ; dit pourquoi si c'est impossible, le
		précédent restant."""
		match read_piece(self.ports, source, preferences.crossfades()):
			case Ok(value=piece):
				self.refusal = ""
				track.take(piece, max(setting, piece.rank(bank)))
			case Err(error=refusal):
				self.refusal = refusal
		self._show()

	def _swap(self) -> None:
		first = (self.outgoing.piece, self.outgoing.settings.currentIndex())
		second = (self.incoming.piece, self.incoming.settings.currentIndex())
		self.outgoing.take(*second)
		self.incoming.take(*first)

	def refresh(self) -> None:
		"""Relit en base les sonores choisis : leur fiche, une banque ou les réglages par défaut ont pu changer. L'écoute en
		cours continue, et la relecture attend la suivante ; un sonore dont un réglage est changé le garde."""
		if self.player.active():
			return
		for track in (self.outgoing, self.incoming):
			if not track.fields.changed():
				self._take(track, track.piece.source, track.settings.currentIndex())

	def _save(self, track: Track, rank: int) -> None:
		"""Enregistre les réglages d'une piste, puis montre ce que l'antenne en fera, pour les deux : l'autre sonore peut
		suivre la même banque, ou les mêmes réglages par défaut."""
		try:
			if track.piece.settings[rank].target.save(self.ports.saving, track.fields):
				self._take(track, track.piece.source, rank)
				self.refresh()
		except (Unreachable, OSError) as error:
			self.refusal = _("Settings not saved: {error}").format(error=error)
			self._show()

	# ─── Écoute ────────────────────────────────────────────

	def play(self, instant: float) -> None:
		"""Joue l'enchaînement, à partir de cet instant. Une écoute en cours est remplacée."""
		if not self.listen.isEnabled():
			return
		self.listening.emit()
		around = (self.before.value(), self.after.value())
		self.mix = mixed(self.played, *around, self.outgoing.excerpt, self.incoming.excerpt)
		sound = self.mix.total
		skipped = min(len(sound), max(0, round((instant - self._begin()) * RATE)))
		self._since = self._begin() + skipped / RATE
		titles = f"{self.outgoing.piece.title} → {self.incoming.piece.title}"
		self.player.load(Source(TITLE, titles, True, None, sound=sound[skipped:]))
		self.player.read()
		self._show()

	def halt(self) -> None:
		"""Arrête l'écoute, et oublie pourquoi la précédente a échoué."""
		self.player.load(None)
		self._show()

	def _follow(self) -> None:
		"""Relève les décodages et la lecture en cours."""
		self.outgoing.follow()
		self.incoming.follow()
		self.player.read_off()
		self._show()

	def shut_down(self) -> None:
		"""L'onglet se ferme : plus de lecture, ni de décodage."""
		self._reading.stop()
		self.halt()
		self.decoder.shutdown(wait=False, cancel_futures=True)

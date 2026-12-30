"""L'onglet « Enchaînements » : voir et entendre comment un sonore en suit un autre à l'antenne
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Deux pistes (Track), le sonore sortant au-dessus de l'entrant, sur le même temps. Chacune choisit son sonore, ou un son de
référence, et les réglages à essayer. La place des deux sonores ne se règle pas : elle vient de leurs fondus, par les
règles de Machin player (machincast.interface.transition_rules).

L'écoute se fait sur la sortie de pré-écoute, et arrête la fenêtre de pré-écoute. Les extraits se décodent hors du fil de
l'interface. Leur mélange, calculé à l'écoute, se joue depuis la mémoire : aucun son n'est écrit sur le disque.
"""

from concurrent.futures import Future, ThreadPoolExecutor
from functools import partial

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QSpinBox, QVBoxLayout, QWidget

from machincast.configuration import Audio
from machincast.i18n import _
from machincast.interface import display, preferences, scrolling
from machincast.interface.playback_port import Destination, End, Playback, PlaybackFailure
from machincast.interface.preview import READING, play_icon, stop_icon
from machincast.interface.timeline import Plan, seconds
from machincast.interface.transition_lane import Lane, View
from machincast.interface.transition_pieces import Piece, Tone, TransitionPorts, read_piece, tone_piece
from machincast.interface.transition_rules import RATE, Excerpt, Sound, Transition, mixed, transition
from machincast.interface.wave_port import DecodingFailure
from machincast.shared.result import Err, Ok
from machincast.unavailable import Unavailable

TITLE = _("Transitions")
TONES = {400: _("400 Hz"), 1000: _("1 kHz")}
"""Les sons de référence proposés ; à l'ouverture, le premier sort et le second entre."""
AROUND = (2, 5)
"""Les secondes à écouter avant l'enchaînement, et après, au moins et au plus."""
AROUND_AT_FIRST = 3
MARGIN = 5.0
"""Secondes décodées de part et d'autre de ce que montre une piste : un petit changement de réglage n'attend pas."""
HEADINGS = (_("Outgoing sound"), _("Incoming sound"))
SEPARATE = _("The two sounds do not overlap, they are played end to end, at full volume: {reasons}.")
WITHOUT_FADE = (_("the outgoing sound has no end crossfade"), _("the incoming sound has no start crossfade"))
FADE_OUTSIDE = (
	_("the end crossfade of the outgoing sound falls after the end of its file"),
	_("the start crossfade of the incoming sound falls before the start of its file"),
)
"""Un fondu placé après la fin détectée, ou avant le début détecté, n'a rien où s'entendre sans silence de ce côté."""


def without_overlap(outgoing: Plan, incoming: Plan) -> str:
	"""Pourquoi les deux sonores se jouent bout à bout."""
	reasons = []
	set_ones = (outgoing.end_crossfade, incoming.start_crossfade)
	heard = (outgoing.placement().output_fade, incoming.placement().entry_fade)
	for index, fade in enumerate(heard):
		if not fade:
			reasons.append({True: FADE_OUTSIDE, False: WITHOUT_FADE}[set_ones[index] > 0][index])
	return SEPARATE.format(reasons=_(" and ").join(reasons))


class Track(QWidget):
	"""Une piste : ses commandes, et sa frise."""

	changed = Signal()
	"""Un autre sonore, ou d'autres réglages."""
	asked = Signal(object)
	"""Un son de référence (Tone) est demandé."""

	def __init__(self, heading: str, piece: Piece, parent: QWidget) -> None:
		super().__init__(parent)
		self.piece = piece
		self.excerpt: Excerpt | None = None
		self.error = ""
		self._decoding: tuple[float, Future[Sound]] | None = None
		"""Le début de l'extrait qui se décode."""
		self.name = QLabel(self)
		self.choose = QPushButton(_("Choose a sound…"), self)
		self.choose.setObjectName("choose")
		self.settings = QComboBox(self)
		self.settings.setObjectName("settings")
		self.settings.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
		self.settings.setToolTip(
			_("The fades to try: those the sound has on its own, through one of its banks, or by default")
		)
		self.settings.currentIndexChanged.connect(self.changed)
		self.lane = Lane(self)
		self.lane.setAccessibleName(heading)
		self.commands = QHBoxLayout()
		self.commands.addWidget(QLabel(f"<b>{heading}</b>", self))
		self.commands.addWidget(self.name, 1)
		self.commands.addWidget(self.choose)
		self.tones = [self._tone(Tone(frequency), text) for frequency, text in TONES.items()]
		for button in self.tones:
			self.commands.addWidget(button)
		self.commands.addWidget(self.settings)
		arrangement = QVBoxLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		arrangement.addLayout(self.commands)
		arrangement.addWidget(self.lane)
		self.take(piece)

	def _tone(self, tone: Tone, text: str) -> QPushButton:
		button = QPushButton(text, self)
		button.setObjectName("tone")
		button.setToolTip(_("A reference tone, instead of a sound"))
		button.clicked.connect(lambda: self.asked.emit(tone))
		return button

	def take(self, piece: Piece, setting: int = 0, excerpt: Excerpt | None = None) -> None:
		"""Ce sonore, à la place du précédent, avec ces réglages ; le même, relu, garde son extrait."""
		if (excerpt is None) and (piece.source == self.piece.source):
			excerpt = self.excerpt
		self.piece, self.excerpt, self.error, self._decoding = piece, excerpt, "", None
		self.name.setText(piece.title)
		self.settings.blockSignals(True)
		self.settings.clear()
		self.settings.addItems([choice.name for choice in piece.settings])
		self.settings.setCurrentIndex(min(setting, len(piece.settings) - 1))
		self.settings.blockSignals(False)
		self.changed.emit()

	def plan(self) -> Plan:
		return self.piece.settings[self.settings.currentIndex()].plan

	def show_part(self, view: View, *, fading: bool, decoder: ThreadPoolExecutor) -> None:
		"""Cadre la piste sur cette partie du fichier, et la fait décoder s'il le faut."""
		plan = self.plan()
		self.lane.display(plan, plan.duration)
		self.lane.show_sliders(plan.sliders())
		self.lane.frame(view, fading=fading)
		if not self._has(view):
			start = max(0.0, view.start - MARGIN)
			end = max(start, min(plan.duration, view.end + MARGIN))
			self.excerpt = None
			self._decoding = (start, decoder.submit(self.piece.decode, start, end - start))
		self.lane.show_excerpt(self.excerpt)

	def _has(self, view: View) -> bool:
		excerpt, duration = self.excerpt, self.plan().duration
		return (excerpt is not None) and (excerpt.covers(max(0.0, view.start), min(duration, view.end)))

	def follow(self) -> bool:
		"""Prend l'extrait dès qu'il est décodé ; vrai s'il vient d'arriver, ou d'échouer."""
		if (self._decoding is None) or (not self._decoding[1].done()):
			return False
		(start, decoded), self._decoding = self._decoding, None
		try:
			self.excerpt = Excerpt(decoded.result(), start)
		except DecodingFailure as error:
			self.error = _("{title}: {error}").format(title=self.piece.title, error=error)
		self.lane.show_excerpt(self.excerpt)
		return True


class TransitionScreen(QWidget):
	listening = Signal()
	"""L'écoute commence : la fenêtre de pré-écoute s'arrête."""

	def __init__(self, ports: TransitionPorts, audio: Audio, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.ports = ports
		self.audio = audio
		self.playback: Playback | None = None
		"""L'écoute en cours."""
		self._since = 0.0
		"""L'instant de l'enchaînement où elle a commencé."""
		self.decoder = ThreadPoolExecutor(max_workers=1, thread_name_prefix="transition")
		self.refusal = ""
		"""Pourquoi le dernier sonore choisi n'a pas été pris, ou pourquoi l'écoute a échoué."""
		defects = preferences.crossfades()
		self.outgoing, self.incoming = (
			Track(heading, tone_piece(Tone(frequency), defects), self)
			for heading, frequency in zip(HEADINGS, TONES, strict=True)
		)
		self.before, self.after = self._around(), self._around()
		self.played = self._transition()
		self._lay_out()
		for track in (self.outgoing, self.incoming):
			track.changed.connect(self._prepare)
			track.choose.clicked.connect(partial(self._choose, track))
			track.asked.connect(partial(self._take, track))
		# Les noms que l'aide contextuelle de l'onglet cherche.
		self.outgoing.lane.setObjectName("outgoing")
		self.incoming.lane.setObjectName("incoming")
		self.outgoing.lane.placed.connect(lambda position: self.play(position - self.played.outgoing.origin))
		self.incoming.lane.placed.connect(lambda position: self.play(position - self.played.incoming.origin))
		self._reading = QTimer(self)
		self._reading.setInterval(READING)
		self._reading.timeout.connect(self._follow)
		self._reading.start()
		self._prepare()

	def change_audio(self, audio: Audio) -> None:
		"""Les réglages du service ont changé : la sortie de pré-écoute, et les fondus par défaut."""
		self.halt()
		self.audio = audio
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
		self.listen.clicked.connect(lambda: self.play())
		self.stop = QPushButton(stop_icon(), _("Stop listening"), self)
		self.stop.clicked.connect(self.halt)
		self.message = QLabel(self)
		self.message.setWordWrap(True)
		commands = QHBoxLayout()
		for item in (self.listen, self.stop, QLabel(_("from"), self), self.before, QLabel(_("before to"), self)):
			commands.addWidget(item)
		for item in (self.after, QLabel(_("after"), self)):
			commands.addWidget(item)
		commands.addStretch(1)
		commands.addWidget(self.swap)
		arrangement = QVBoxLayout(self)
		for part in (self.outgoing, self.incoming, self.message):
			arrangement.addWidget(part)
		arrangement.addLayout(commands)
		arrangement.addStretch(1)
		scrolling.Scrolling(self)
		scrolling.prepare(self)

	def _transition(self) -> Transition:
		first, second = self.outgoing.plan(), self.incoming.plan()
		return transition(first.placement(), second.placement(), (first.gain, second.gain))

	def _begin(self) -> float:
		"""L'instant où commence ce qui se montre et s'écoute."""
		return self.played.begins - self.before.value()

	def _prepare(self) -> None:
		"""Place les deux sonores selon leurs réglages ; l'écoute en cours ne les suivrait pas, elle s'arrête."""
		self.halt()
		self.played = self._transition()
		begin, end = self._begin(), self.played.ends + self.after.value()
		for track, voice in ((self.outgoing, self.played.outgoing), (self.incoming, self.played.incoming)):
			view = View(voice.origin + begin, voice.origin + end)
			track.show_part(view, fading=self.played.overlaps, decoder=self.decoder)
		self._show_state()

	def _show_state(self) -> None:
		ready = (self.outgoing.excerpt is not None) and (self.incoming.excerpt is not None)
		display.set_preview(
			self.listen, active=ready, tooltip=_("Listen to the transition on the pre-listen output, never on air")
		)
		self.listen.setVisible(self.playback is None)
		self.stop.setVisible(self.playback is not None)
		text = without_overlap(self.outgoing.plan(), self.incoming.plan())
		if self.played.overlaps:
			text = _("The two sounds overlap for {seconds}.").format(seconds=seconds(self.played.outgoing.end))
		errors = [self.refusal, self.outgoing.error, self.incoming.error]
		self.message.setText("\n".join([text, *(error for error in errors if error != "")]))

	def _choose(self, track: Track) -> None:
		"""Le sonore choisi dans la liste des sonores."""
		chosen = self.ports.choose(self, "sound", "", one=True)
		if chosen != []:
			self._take(track, chosen[0])

	def _take(self, track: Track, source: int | Tone, setting: int = 0) -> None:
		"""Le met sur la piste ; dit pourquoi si c'est impossible, le précédent restant."""
		match read_piece(self.ports, source, preferences.crossfades()):
			case Ok(value=piece):
				self.refusal = ""
				track.take(piece, setting)
			case Err(error=refusal):
				self.refusal = refusal
				self._show_state()

	def _swap(self) -> None:
		first, second = [
			(track.piece, track.settings.currentIndex(), track.excerpt) for track in (self.outgoing, self.incoming)
		]
		self.outgoing.take(*second)
		self.incoming.take(*first)

	def refresh(self) -> None:
		"""Relit en base les sonores choisis : leur fiche, une banque ou les réglages par défaut ont pu changer. L'écoute en
		cours continue, et la relecture attend la suivante."""
		if self.playback is not None:
			return
		for track in (self.outgoing, self.incoming):
			self._take(track, track.piece.source, track.settings.currentIndex())

	# ─── Écoute ────────────────────────────────────────────

	def play(self, instant: float | None = None) -> None:
		"""Joue l'enchaînement, de cet instant, ou du début de ce qui se montre. Une écoute en cours est remplacée."""
		self.halt()
		outgoing, incoming = self.outgoing.excerpt, self.incoming.excerpt
		if (outgoing is None) or (incoming is None) or (display.disabled_preview()):
			return
		self.listening.emit()
		self.refusal = ""
		sound = mixed(self.played, self.before.value(), self.after.value(), outgoing, incoming)
		self._since, skipped = self._begin(), 0
		if instant is not None:
			skipped = min(len(sound), max(0, round((instant - self._since) * RATE)))
			self._since += skipped / RATE
		try:
			self.playback = self.ports.playback.sound(
				sound[skipped:], Destination(self.audio.output, self.audio.preview)
			)
			self.playback.play()
		except Unavailable as error:
			self._fail(error)
		self._show_state()

	def _fail(self, error: Exception) -> None:
		self.halt()
		self.refusal = _("Playback impossible: {error}").format(error=error)
		self._show_state()

	def halt(self) -> None:
		if self.playback is not None:
			self.playback.close()
			self.playback = None
			self._show_head()
			self._show_state()

	def _follow(self) -> None:
		"""Relève les décodages et la lecture en cours."""
		if any([self.outgoing.follow(), self.incoming.follow()]):
			self._show_state()
		if self.playback is None:
			return
		self._show_head()
		try:
			while (news := self.playback.read()) is not None:
				if isinstance(news, End):
					self.halt()
					return
		except PlaybackFailure as error:
			self._fail(error)

	def _show_head(self) -> None:
		"""La tête de lecture, commune aux deux pistes ; aucune sans écoute."""
		position = None
		if self.playback is not None:
			position = self.playback.position()
		for track, voice in ((self.outgoing, self.played.outgoing), (self.incoming, self.played.incoming)):
			head = None
			if position is not None:
				head = voice.origin + self._since + position
			track.lane.put_head(head)

	def shut_down(self) -> None:
		"""L'onglet se ferme : plus de lecture, ni de décodage."""
		self._reading.stop()
		self.halt()
		self.decoder.shutdown(wait=False, cancel_futures=True)

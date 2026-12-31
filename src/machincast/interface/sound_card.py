"""Fiche d'un sonore (https://github.com/dascritch/machincast/issues/28, spec § 8.3).

La fiche s'ouvre dans un onglet de la fenêtre (machincast.interface.window), depuis la liste des sonores, ou vide
pour un nouveau stream (https://github.com/dascritch/machincast/issues/30), qui entre en base à l'état actif ; un
fichier s'ajoute depuis la liste (machincast.interface.adding). Enregistrement, annulation et fermeture :
machincast.interface.card.

- Champs : artiste, titre, les métadonnées musicales que tient l'indexeur (année, album, artiste de l'album, genre,
  compositeur, label, piste), crossfades, maximum de lectures, masquage, période de diffusion, état, et pour un fichier
  la détection de silence, avec le début et la fin détectés (https://github.com/dascritch/machincast/issues/146). Les
  autres clés des métadonnées musicales sont montrées, jamais modifiées. L'emplacement et la durée ne se modifient pas.
- Seuls les champs modifiés depuis la lecture de la fiche sont écrits : ce que l'indexation ou la diffusion change
  entre-temps est gardé. Chacun est ajouté à edited_fields, sauf l'état, que l'indexeur peut encore changer
  (fichier défectueux, puis de nouveau sain) : l'indexeur ne modifie plus un champ édité.
- État : l'interface pose « actif » ou « désactivé », et « programmé » au lieu d'« actif » quand la date de début est
  ultérieure (https://github.com/dascritch/machincast/issues/962) ; un sonore expiré, erroné ou supprimé peut redevenir
  actif. Un sonore en aperçu attend sa première indexation.
- Stream : adresse directe ou feed, événement de secours parmi les événements de priorité secours, et test du
  flux à la demande (machincast.interface.stream_trial), sur l'adresse saisie, même pas encore enregistrée.
- Derniers passages : les 50 derniers, du plus récent au plus ancien, avec les alertes et incidents du log pendant
  chaque passage.
- Début et fin (https://github.com/dascritch/machincast/issues/330) : les silences détectés se nomment « Début
  détecté » et « Fin détectée » tant qu'ils sont ceux de l'indexeur, « Début » et « Fin » dès qu'ils sont saisis à la
  main, dans la fiche ou avant (edited_fields). Cochés, ils ont chacun un curseur sur la frise, qui se glisse à la
  souris et règle sa case. Le début ne passe jamais après la fin : chaque case est bornée par l'autre, comme chaque
  curseur, et l'enregistrement refuse des silences qui ne laissent pas de son.
- Relations (https://github.com/dascritch/machincast/issues/125) : les séquences, banques et événements qui citent le
  sonore dans leur liste ; un double-clic ouvre leur fiche. Le clic droit sur une relation propose de l'en retirer
  (https://github.com/dascritch/machincast/issues/331) : la relation disparaît de la fiche, modifiée, et
  « Enregistrer » retire le sonore de la liste de la séquence, de la banque ou de l'événement, toutes ses places
  comprises ; « Annuler » la rétablit. Une banque dont un répertoire contient le fichier prévient d'abord que la
  prochaine indexation l'y remettra, comme sa fiche. Le fichier n'est jamais touché.
- Fichier : type lu par l'indexeur (https://github.com/dascritch/machincast/issues/121), encodage moyen (taille sur
  durée, pochette et tags compris), taille, dates de création et de modification lues sur le fichier, qui n'est que lu,
  et date de sa dernière vérification complète par l'indexeur. Le bouton du dossier ouvre le dossier du fichier dans
  le navigateur de fichiers du poste.
- Encarts (https://github.com/dascritch/machincast/issues/190) : « Métadonnées », « Diffusion », « Enchainement »,
  « Relations » et « Fichier » sont repliés à l'ouverture de la fiche, et se déplient d'un clic sur leur titre
  (machincast.interface.expandable). Ils sont sur deux colonnes : à gauche, ce qu'est le sonore ; à droite, comment il
  passe à l'antenne. « Derniers passages », dessous, sur toute la largeur, est déplié, et se replie
  (https://github.com/dascritch/machincast/issues/728).
- « Vérification complète », pour un fichier enregistré, demande l'audit complet de ce seul sonore
  (requested_check) ; le bouton attend sa fin (wait_check), puis une question propose de
  rafraîchir la fiche (finished_check).
- Analyse complète proposée (https://github.com/dascritch/machincast/issues/388) : sous les champs, un fichier jamais
  vérifié en entier propose « Vérification complète » ; des valeurs que l'indexeur remplit (AUTOMATIC), saisies à la
  main, proposent « Revenir aux valeurs du fichier… », qui, confirmé, les retire de edited_fields et relance la
  vérification complète, forcée même sur un fichier déjà audité. Pendant la vérification, ces valeurs le disent par
  leur infobulle, et la dernière vérification complète est « en cours… ».
"""

import subprocess
from collections.abc import Mapping
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from PySide6.QtCore import QDateTime, Qt, QTimer, Signal
from PySide6.QtGui import QIntValidator, QStandardItemModel
from PySide6.QtWidgets import (
	QBoxLayout,
	QCheckBox,
	QDateTimeEdit,
	QDoubleSpinBox,
	QLabel,
	QLineEdit,
	QMenu,
	QTableWidgetItem,
	QVBoxLayout,
	QWidget,
)

from machincast import blank_cards
from machincast.clock import Clock
from machincast.conformation import conform
from machincast.i18n import _, logged, ngettext, pgettext
from machincast.interface import (
	dialogs,
	display,
	expandable,
	icons,
	preferences,
	public_title,
	scrolling,
	transition_cues,
)
from machincast.interface.bank_card import removal_warning
from machincast.interface.card import Card, Refusal, rank_of
from machincast.interface.columns import Columns
from machincast.interface.dialogs import Removal
from machincast.interface.insertions_repository import Named
from machincast.interface.intents import REMOVE, label
from machincast.interface.lists import DEFECTIVE, STATES, TYPES
from machincast.interface.slider import DurationSlider
from machincast.interface.sound_card_ports import SoundCardPorts
from machincast.interface.sound_uses_repository import Relation, SoundPlay
from machincast.interface.sounds_repository import EditedSound, FeedChoice, StoredSound
from machincast.interface.stream_trial import StreamTrial, trial_result
from machincast.interface.timeline import Timeline, WaveShape, sound_plan
from machincast.interface.ui.sound_card import Ui_SoundCard
from machincast.shared.crossfade_peak import LIMIT_KEY
from machincast.shared.fades import (
	ENTRY_KEY,
	OUTPUT_KEY,
	POINT_ENTRY_KEY,
	POINT_OUTPUT_KEY,
	POSITIONS,
	Position,
	fade_point,
)
from machincast.shared.fades import LABELS as POSITION_LABELS

METADATA: tuple[tuple[str, str], ...] = (
	("year", _("year")),
	("album", "album"),
	("album_artist", _("album artist")),
	("genre", "genre"),
	("composer", "compositeur"),
	("label", "label"),
	("track", "piste"),
)
"""Clés de music_metadata tenues par l'indexeur (machincast.indexer.tags.KEYS), et leur nom à l'écran."""
INTEGERS = frozenset({"year", "track"})
"""Clés dont la valeur est un nombre entier."""


def _metadata_labels() -> dict[str, str]:
	"""Le nom à l'écran de chaque champ de music_metadata."""
	labels = {}
	for key, name in METADATA:
		labels[f"music_metadata.{key}"] = name
	return labels


POSITION_CHOICES: tuple[tuple[str | None, str], ...] = (
	(None, _("According to the global settings")),
	*((position, POSITION_LABELS[position]) for position in POSITIONS),
)
"""Les positions que la fiche propose pour un fondu, la première étant de suivre les paramètres du service
(https://github.com/dascritch/machincast/issues/823)."""
LABELS: dict[str, str] = {
	"artist": "artiste",
	"title": "titre",
	**_metadata_labels(),
	"crossfade_start": _("start crossfade"),
	"crossfade_end": _("end crossfade"),
	"max_plays": _("maximum of plays"),
	"hide_metadata": _("artist and title"),
	"broadcast_start": _("broadcast start"),
	"broadcast_end": _("broadcast end"),
	"stream_url": _("direct address"),
	"feed_id": "feed",
	"fallback_event_id": _("fallback event"),
	"silence_detection": _("silence detection"),
	"detected_start": _("detected start"),
	"detected_end": _("detected end"),
	"duration": _("duration"),
}
"""Nom à l'écran d'un champ de edited_fields."""
STATE_CHOICE: dict[str, tuple[str, ...]] = {
	"preview": ("preview",),
	"scheduled": ("scheduled", "active", "disabled"),
	"active": ("active", "disabled"),
	"disabled": ("disabled", "active"),
	"expired": ("expired", "active", "disabled"),
	"corrupt": ("corrupt", "disabled"),
	"unsupported": ("unsupported", "disabled"),
	"missing": ("missing", "disabled"),
}
"""L'état du sonore, puis ceux que l'interface peut poser. Le choix de « actif » donne « programmé » à un sonore dont
la date de début est ultérieure (https://github.com/dascritch/machincast/issues/962). Un sonore défectueux ne se remet
pas à « actif » (https://github.com/dascritch/machincast/issues/1018)."""
SET_ASIDE = _("The indexer set this sound aside: only a successful “Full check” of its file enables it.")
HIDINGS: tuple[tuple[bool | None, str], ...] = (
	(None, _("According to the configuration")),
	(True, _("Hidden")),
	(False, _("Shown")),
)
"""Valeurs de sounds.hide_metadata, dans l'ordre du choix de la fiche."""


def new_stream() -> StoredSound:
	"""Ce que montre la fiche d'un nouveau stream : actif, sans adresse, avec les crossfades des fiches vierges
	(https://github.com/dascritch/machincast/issues/667)."""
	blank = preferences.blank_cards()
	return StoredSound(
		"stream",
		crossfade_start=blank_cards.crossfade(blank.sound_start_crossfade),
		crossfade_end=blank_cards.crossfade(blank.sound_end_crossfade),
		silence_detection=blank.sound_silence_detection,
	)


RELATION = Qt.ItemDataRole.UserRole
SILENCE_MAXIMAL = 86400.0
"""Secondes d'un silence détecté au plus, sans durée connue : celles du champ de la fiche."""
FADE_POINTS = ("fade_in", "fade_out")
"""Les curseurs de la frise qui règlent le point propre d'un fondu (https://github.com/dascritch/machincast/issues/937)."""
MARKERS = {
	"detected_start": (_("Detected start"), _("Start")),
	"detected_end": (_("Detected end"), _("End")),
}
"""Le nom de chaque silence détecté : mesuré par l'indexeur, ou saisi à la main
(https://github.com/dascritch/machincast/issues/330)."""
ITEMS = {"sequence": _("the sequence"), "bank": _("the bank"), "event": _("the event")}
"""La table de la liste de chaque genre de relation, et sa colonne qui désigne l'élément."""
"""Rôle qui porte, sur la cellule du nom d'une relation, son genre et son identifiant."""
PLAYS = 50
"""Nombre de derniers passages montrés."""
URL = Qt.ItemDataRole.UserRole + 1
"""Rôle qui porte l'adresse d'un feed, dans son choix."""


EXPANDED_PANELS = "fiche-sonore/encarts-deplies"
"""Dans les réglages des vues du compte (machincast.interface.columns) : les encarts dépliés des fiches de sonore."""
COLLAPSED_PANELS = "fiche-sonore/encarts-replies"
"""De même, celui des derniers passages, déplié par défaut, quand on l'a replié."""
SHAPE_READING = 100
"""Millisecondes entre deux relèves de la forme d'onde en cours de calcul."""
TIMELINE_TITLE = _(
	"The file as the on-air output will play it, according to the settings of the form, even not yet saved"
)

STAT_DELAY = 5
"""Secondes laissées à stat pour lire la date de création d'un fichier, sur un partage réseau par exemple."""


AUTOMATIC = ("artist", "title", "duration", "detected_start", "detected_end")
"""Les champs de edited_fields que l'indexeur remplit, avec les clés des métadonnées musicales
(« music_metadata.<clé> ») : ceux auxquels « Revenir aux valeurs du fichier… » rend la main
(https://github.com/dascritch/machincast/issues/388)."""
NEVER_AUDITED = _("Never fully checked: its silences are not measured. “Full check” does it now.")
ENTERED_BY_HAND = _("Entered by hand: {list}. “Back to the file values…” gives them back to the analysis of the file.")
BACK_TO_FILE = _("Back to the file values")
BACK_TO_FILE_QUESTION = _(
	"These values, entered by hand, will be replaced by what the full check finds in the file: {list}."
)
MODIFIED_CARD = _("Save or cancel the changes of the card first.")
CHECK_RUNNING = _("Full check running: this value will be updated.")


def automatic(field: str) -> bool:
	"""Un champ de edited_fields que l'indexeur remplit."""
	return (field in AUTOMATIC) or (field.startswith("music_metadata."))


PREVIEW = _("Listen to the sound on the pre-listen output, never on air")
"""L'infobulle de « Pré-écoute… », celle de fiche_sonore.ui."""


class SoundCard(Card):
	# « Pré-écoute… » émet requested_preview, de la Fiche (https://github.com/dascritch/machincast/issues/116).
	requested_check = Signal(int, bool)
	"""« Vérification complète » : le sonore dont faire l'audit complet
	(https://github.com/dascritch/machincast/issues/190), et s'il est forcé, même sur un fichier déjà audité :
	après « Revenir aux valeurs du fichier… » (https://github.com/dascritch/machincast/issues/388)."""
	requested_transition = Signal(object, object)
	"""« ⌤ crossfade » : le sortant et l'entrant (transition_cues.Cue) à essayer dans l'onglet Enchaînements, ici le même
	sonore (https://github.com/dascritch/machincast/issues/1304)."""
	category = "sound"
	CLOSES_AFTER_SAVE = True

	def __init__(
		self,
		ports: SoundCardPorts,
		identifier: int | None,
		clock: Clock,
		parent: QWidget | None = None,
		*,
		offered: frozenset[str] = frozenset(),
	) -> None:
		super().__init__(ports.card, identifier, clock, parent)
		self.sounds = ports.sounds
		self.uses = ports.uses
		self.states = ports.states
		self.ui = Ui_SoundCard()
		self.ui.setupUi(self)
		public_title.conceal(offered, self.ui.broadcast_form, self.ui.hiding)
		self.plug(self.ui.save, self.ui.cancel, self.ui.delete, self.ui.message)
		scrolling.separate(self.ui.columns)
		name_dict = {}
		for key, _name in METADATA:
			name_dict[key] = getattr(self.ui, key)
		self.metadata: dict[str, QLineEdit] = name_dict
		for key in INTEGERS:
			self.metadata[key].setValidator(QIntValidator(0, 9999, self))
		# Le pas et la durée maximale des préférences (https://github.com/dascritch/machincast/issues/145), sur un
		# curseur (https://github.com/dascritch/machincast/issues/223).
		for crossfade in (self.ui.start_crossfade, self.ui.end_crossfade):
			crossfade.set_according_to_preferences()
		# La frise, sur toute la largeur de la fiche (https://github.com/dascritch/machincast/issues/223).
		self.timeline = Timeline(self.ui.timeline_place, interactive=False)
		self.timeline.moved_slider.connect(self._put_marker)
		self._edited_fields: list[str] = []
		"""Les champs saisis à la main avant l'ouverture de la fiche, dans l'ordre de la base."""
		timeline_layout = QVBoxLayout(self.ui.timeline_place)
		timeline_layout.setContentsMargins(0, 0, 0, 0)
		timeline_layout.addWidget(self.timeline)
		self.shape: WaveShape | None = None
		self._audited = False
		self._shape_reading = QTimer(self)
		self._shape_reading.setInterval(SHAPE_READING)
		self._shape_reading.timeout.connect(self._read_off_shape)
		for _value, text in HIDINGS:
			self.ui.hiding.addItem(text)
		self.wave_port = ports.audio.waves
		self.trial = StreamTrial(self, stream_port=ports.audio.streams)
		self.ui.preview.setIcon(icons.icon("preview"))
		self.ui.preview.clicked.connect(self._preview)
		self.ui.crossfade.setText(transition_cues.TRY)
		self.ui.crossfade.setVisible("crossfades" in offered)
		self.ui.crossfade.clicked.connect(lambda: self.requested_transition.emit(self._cue(), self._cue()))
		self.ui.check.clicked.connect(self._check)
		self.ui.back_to_file.clicked.connect(self._back_to_file)
		self._back_to_file_tooltip = self.ui.back_to_file.toolTip()
		self._checks_at = ""
		"""La dernière vérification complète montrée, le temps d'une vérification."""
		self._tooltips: dict[QWidget, str] = {}
		"""Les infobulles des valeurs que remplit la vérification complète, le temps qu'elle tourne."""
		self._file = False
		"""Le sonore lu est un fichier : seul un fichier se vérifie."""
		self._in_check = False
		# Les banques qui jouent le sonore sans ses silences (https://github.com/dascritch/machincast/issues/672).
		self.applied_silences = QLabel(self.ui.silence_group)
		self.applied_silences.setObjectName("applied_silences")
		self.applied_silences.setWordWrap(True)
		self.applied_silences.hide()
		self.ui.silence_form.addRow(self.applied_silences)
		# Les encarts dépliés sont retenus pour le compte (https://github.com/dascritch/machincast/issues/223).
		for group in (
			self.ui.metadata_group,
			self.ui.broadcast_group,
			self.ui.silence_group,
			self.ui.relation_group,
			self.ui.file_group,
		):
			expandable.make_expandable(group, EXPANDED_PANELS)
		expandable.make_expandable(self.ui.play_group, COLLAPSED_PANELS, expanded=True)
		self.trial.finished.connect(self._finished_trial)
		self._name = ""
		self._banked = False
		"""Une banque qui contient le sonore le joue sans ses silences : la frise le suit, comme la diffusion et la
		pré-écoute (https://github.com/dascritch/machincast/issues/937)."""
		self._properties: dict[str, Any] = {}
		"""Les propriétés du sonore telles que la base les a : sa mesure, le gain que range le plugin de normalisation et
		ses réglages propres, que le plan de la frise prend comme la diffusion (https://github.com/dascritch/machincast/issues/937)."""
		"""La mesure de l'audit du sonore (https://github.com/dascritch/machincast/issues/823), pour sa frise."""
		self._initial_list: dict[str, object] = {}
		"""Champs tels que la fiche les a montrés à la lecture : seuls ceux qui en diffèrent sont écrits."""
		for field in (self.ui.artist, self.ui.title, self.ui.url_stream, *self.metadata.values()):
			field.textChanged.connect(self._modify)
		for choice in (self.ui.state, self.ui.hiding, self.ui.feed, self.ui.fallback):
			choice.currentIndexChanged.connect(self._modify)
		self.ui.playback_max.valueChanged.connect(self._modify)
		controls: tuple[tuple[QCheckBox, Any], ...] = (
			(self.ui.has_start_crossfade, self.ui.start_crossfade),
			(self.ui.has_end_crossfade, self.ui.end_crossfade),
			(self.ui.has_fade_in_point, self.ui.fade_in_point),
			(self.ui.has_fade_out_point, self.ui.fade_out_point),
		)
		for box, slider in controls:
			slider.setLocale(display.NUMBERS)
			slider.valueChanged.connect(self._modify)
			slider.valueChanged.connect(self._refresh_timeline)
			box.toggled.connect(slider.setEnabled)
			box.toggled.connect(self._modify)
			box.toggled.connect(self._refresh_timeline)
		for selector in (self.ui.fade_in_position, self.ui.fade_out_position):
			for option, text in POSITION_CHOICES:
				selector.addItem(text, option)
			selector.currentIndexChanged.connect(self._modify)
			selector.currentIndexChanged.connect(self._refresh_timeline)
		self.ui.peak_limit.setLocale(display.NUMBERS)
		self.ui.has_peak_limit.toggled.connect(self.ui.peak_limit.setEnabled)
		self.ui.has_peak_limit.toggled.connect(self._modify)
		self.ui.has_peak_limit.toggled.connect(self._refresh_timeline)
		self.ui.peak_limit.valueChanged.connect(self._refresh_timeline)
		self.ui.peak_limit.valueChanged.connect(self._modify)
		# Détection de silence (https://github.com/dascritch/machincast/issues/146) : un silence décoché n'est pas
		# détecté.
		self.ui.detection_silences.toggled.connect(self._modify)
		self.ui.detection_silences.toggled.connect(self._refresh_timeline)
		for box, count in (
			(self.ui.has_detected_start, self.ui.detected_start),
			(self.ui.has_detected_end, self.ui.detected_end),
		):
			count.setLocale(display.NUMBERS)
			count.valueChanged.connect(self._modify)
			count.valueChanged.connect(self._bound_silences)
			count.valueChanged.connect(self._refresh_timeline)
			box.toggled.connect(count.setEnabled)
			box.toggled.connect(self._modify)
			box.toggled.connect(self._bound_silences)
			box.toggled.connect(self._refresh_timeline)
		self._duration: timedelta | None = None
		"""Durée du fichier en base, que les silences détectés ne peuvent pas couvrir à eux deux."""
		for box, date in ((self.ui.has_start, self.ui.broadcast_start), (self.ui.has_end, self.ui.broadcast_end)):
			box.toggled.connect(date.setEnabled)
			box.toggled.connect(self._modify)
			date.dateTimeChanged.connect(self._modify)
		self.ui.by_address.toggled.connect(self._mode_stream)
		self.ui.by_address.toggled.connect(self._modify)
		self.ui.test.clicked.connect(self._test)
		self.ui.open_folder.clicked.connect(lambda: dialogs.open_folder(Path(self.ui.location.text()).parent))
		self.ui.relations.itemActivated.connect(self._open_relation)
		self.relation_columns = Columns(self.ui.relations, "fiche-sonore-relations")
		self.relation_columns.line_menu = lambda position: self.relation_menu(self.ui.relations.rowAt(position.y()))
		self._removed_list: list[tuple[str, int]] = []
		"""Les relations retirées dans la fiche, que « Enregistrer » retire en base : genre et identifiant."""
		self.play_columns = Columns(self.ui.plays, "fiche-sonore-passages")
		self.load()

	def _scroll(self) -> QBoxLayout:
		"""Seuls ses encarts défilent, sous sa frise, qui reste en place. Leurs deux colonnes ont chacune la moitié de la
		largeur, ou celle que demandent leurs champs ; dans une fenêtre trop étroite, elles passent l'une sous l'autre. La
		place libre va aux derniers passages, ou, repliés, reste sous eux (body_layout)."""
		self.scrolling = scrolling.Scrolling(self.ui.body)
		arrangement = self.ui.arrangement
		arrangement.insertLayout(arrangement.count() - 1, self.section_area)
		return arrangement

	def title(self) -> str:
		if self.identifier is None:
			return _("New stream")
		return _("Sound: {name}").format(name=self._name)

	def _settings(self) -> dict[str, object]:
		"""Le seuil de crête propre et les positions propres des fondus, tels que la fiche les montre, même pas encore
		enregistrés (https://github.com/dascritch/machincast/issues/823) ; None : sans réglage propre."""
		limit = None
		if self.ui.has_peak_limit.isChecked():
			limit = round(self.ui.peak_limit.value(), 1)
		entry, output = self._chosen_positions()
		return {LIMIT_KEY: limit, ENTRY_KEY: entry, OUTPUT_KEY: output, **self._chosen_points()}

	def _entered(self, field: str) -> bool:
		"""Le silence détecté de ce côté est saisi à la main : dans la fiche, ou avant."""
		box, value = {
			"detected_start": (self.ui.has_detected_start, self.ui.detected_start),
			"detected_end": (self.ui.has_detected_end, self.ui.detected_end),
		}[field]
		initial_list = getattr(self, "_initial_list", {})
		return (field in self._edited_fields) or (
			(field in initial_list) and (_crossfade(box, value) != initial_list[field])
		)

	def _refresh_timeline(self) -> None:
		"""Le plan du fichier selon les champs de la fiche, même pas encore enregistrés : crossfades, silences détectés
		et leur retrait, avec les crossfades par défaut et les positions des fondus des préférences."""
		duration = self._duration
		if (not self._file) or (duration is None):
			self.timeline.display(None, None)
			return
		ui = self.ui
		plan = sound_plan(
			duration,
			_crossfade(ui.has_detected_start, ui.detected_start),
			_crossfade(ui.has_detected_end, ui.detected_end),
			detection_silences=(ui.detection_silences.isChecked()) or (self._banked),
			start_crossfade=_crossfade(ui.has_start_crossfade, ui.start_crossfade),
			end_crossfade=_crossfade(ui.has_end_crossfade, ui.end_crossfade),
			defects=preferences.crossfades(),
			audited=self._audited,
			properties=({**self._properties, **self._settings()}, None),
			manual=(self._entered("detected_start"), self._entered("detected_end")),
		)
		self.timeline.display(plan, duration.total_seconds())
		self.ui.timeline_place.setToolTip(f"{plan.summary()}\n{TIMELINE_TITLE}")
		self.timeline.show_sliders(plan.sliders())
		self._give_name_markers()

	def _put_marker(self, name: str, position: float) -> None:
		"""Un curseur glissé sur la frise règle sa case : le début depuis le début du fichier, la fin depuis sa fin."""
		if self._duration is None:
			return
		if name in FADE_POINTS:
			self._put_fade_point(name, position, self._duration.total_seconds())
			return
		if name == "start":
			self.ui.detected_start.setValue(position)
			return
		self.ui.detected_end.setValue(self._duration.total_seconds() - position)

	def _put_fade_point(self, name: str, position: float, duration: float) -> None:
		"""Un curseur de fade glissé règle le point propre de son fondu : la fin du fade-in, le début du fade-out, à cette
		position du fichier, selon la position du fondu (https://github.com/dascritch/machincast/issues/937)."""
		plan = self.timeline.plan
		assert plan is not None
		box, field = getattr(self.ui, f"has_{name}_point"), getattr(self.ui, f"{name}_point")
		seconds, where = {
			"fade_in": (plan.start_crossfade, plan.entry_position),
			"fade_out": (plan.end_crossfade, plan.output_position),
		}[name]
		field.setValue(fade_point(position, seconds, where, entry=name == "fade_in", duration=duration))
		box.setChecked(True)

	def _bound_silences(self) -> None:
		"""Le début ne passe pas après la fin : chaque silence coché laisse au plus à l'autre le reste du fichier."""
		ui = self.ui
		if self._duration is None:
			return
		duration = self._duration.total_seconds()
		for box, count, other_box, other in (
			(ui.has_detected_start, ui.detected_start, ui.has_detected_end, ui.detected_end),
			(ui.has_detected_end, ui.detected_end, ui.has_detected_start, ui.detected_start),
		):
			rest = duration
			if other_box.isChecked():
				rest = max(0.0, duration - other.value())
			if box.isChecked():
				count.setMaximum(rest)

	def _give_name_markers(self) -> None:
		"""« Début détecté » et « Fin détectée » tant qu'ils sont ceux de l'indexeur ; « Début » et « Fin », saisis à
		la main : dans la fiche, ou avant."""
		for field, box in (("detected_start", self.ui.has_detected_start), ("detected_end", self.ui.has_detected_end)):
			detected, manual = MARKERS[field]
			shown = detected
			if self._entered(field):
				shown = manual
			box.setText(shown)

	def _show_shape(self, path: Path | None) -> None:
		"""La forme d'onde du fichier, calculée en tâche de fond, une fois par fichier."""
		if (self.shape is not None) and (path is not None) and (self.shape.path == path):
			return
		self._halt_shape()
		if path is not None:
			duration = None
			if self._duration is not None:
				duration = self._duration.total_seconds()
			self.shape = WaveShape(path, duration, cache=preferences.waveform_cache())
			self.shape.start(self.wave_port)
			self._shape_reading.start()
		self.timeline.show_shape(self.shape)

	def _read_off_shape(self) -> None:
		shape = self.shape
		if shape is None:
			self._shape_reading.stop()
			return
		if shape.read_off():
			self.timeline.update()
		if shape.finished:
			self._shape_reading.stop()

	def _halt_shape(self) -> None:
		self._shape_reading.stop()
		if self.shape is not None:
			self.shape.halt()
		self.shape = None

	def shut_down(self) -> None:
		self.trial.halt()

	def _preview(self) -> None:
		if (self.identifier is not None) and (not display.disabled_preview()):
			self.requested_preview.emit(self.identifier)

	def follow_preview(self) -> None:
		"""« Pré-écoute… » sert à un sonore en base, sauf sur l'entrée « Sortie factice » de la pré-écoute
		(https://github.com/dascritch/machincast/issues/339)."""
		display.set_preview(self.ui.preview, active=self.identifier is not None, tooltip=PREVIEW)

	def _cue(self) -> transition_cues.Cue:
		"""Le sonore tel que la base le garde, avec ses propres réglages."""
		refusal = (transition_cues.STREAM * (not self._file)) or (MODIFIED_CARD * self.modified)
		return transition_cues.Cue((self.identifier) or (0), None, refusal)

	def _check(self) -> None:
		if self.identifier is not None:
			# Un sonore défectueux est relu même inchangé : l'indexeur a pu l'écarter à tort, et lui seul le rend jouable
			# (https://github.com/dascritch/machincast/issues/1018).
			self.requested_check.emit(self.identifier, self._initial_list["state"] in DEFECTIVE)

	def _automatic_edited(self) -> list[str]:
		"""Les champs que l'indexeur remplit, saisis à la main, dans l'ordre de la base."""
		return [field for field in self._edited_fields if automatic(field)]

	def _back_to_file(self) -> None:
		"""Après confirmation, les valeurs du fichier saisies à la main reviennent à l'indexeur, et la vérification
		complète, forcée, les relit (https://github.com/dascritch/machincast/issues/388)."""
		identifier = self.identifier
		fields = self._automatic_edited()
		if (identifier is None) or (fields == []):
			return
		if not dialogs.confirm_action(self, BACK_TO_FILE, BACK_TO_FILE_QUESTION.format(list=_labels(fields))):
			return
		self.sounds.forget_edited(identifier, fields)
		self._show_edited([field for field in self._edited_fields if field not in fields])
		self.requested_check.emit(identifier, True)

	def wait_check(self) -> None:
		"""La vérification complète est lancée : le bouton attend sa fin, et les valeurs qu'elle remplira le disent
		(https://github.com/dascritch/machincast/issues/388)."""
		self._in_check = True
		self.ui.check.setText(_("Checking…"))
		self.message.setText(_("Full check running…"))
		ui = self.ui
		self._tooltips = {}
		for field in (ui.artist, ui.title, ui.duration, ui.detected_start, ui.detected_end):
			self._tooltips[field] = field.toolTip()
			field.setToolTip(CHECK_RUNNING)
		self._checks_at = ui.checks_at.text()
		ui.checks_at.setText(_("in progress…"))
		self._refresh_check()

	def finished_check(self, text: str) -> None:
		"""La vérification complète est finie : une question propose de rafraîchir la fiche, qui montre alors ce que
		l'indexeur a écrit."""
		self._in_check = False
		self.ui.check.setText(_("Full check"))
		for field, tooltip in self._tooltips.items():
			field.setToolTip(tooltip)
		self._tooltips = {}
		self.ui.checks_at.setText(self._checks_at)
		self._refresh_check()
		self.message.clear()
		if dialogs.offer_refresh(self, text):
			self.refresh()

	def _refresh_check(self) -> None:
		"""Un fichier enregistré se vérifie, une seule fois à la fois ; un stream ne se vérifie pas. Sous les champs, ce
		que la fiche propose : la vérification complète d'un fichier jamais vérifié en entier, le retour aux valeurs
		du fichier saisies à la main, seulement sur une fiche sans modification
		(https://github.com/dascritch/machincast/issues/388)."""
		ui = self.ui
		transition_cues.offer(ui.crossfade, self._cue(), self._cue())
		checkable = (self.identifier is not None) and (self._file)
		ui.check.setEnabled((checkable) and (not self._in_check))
		edited = []
		if checkable:
			edited = self._automatic_edited()
		sentences = []
		if (checkable) and (not self._in_check) and (not self._audited):
			sentences.append(NEVER_AUDITED)
		if (not self._in_check) and (edited != []):
			sentences.append(ENTERED_BY_HAND.format(list=_labels(edited)))
		ui.analysis_offer.setText(" ".join(sentences))
		ui.analysis_offer.setVisible(sentences != [])
		ui.back_to_file.setVisible(edited != [])
		ui.back_to_file.setEnabled((not self._in_check) and (not self.modified))
		tooltip = self._back_to_file_tooltip
		if self.modified:
			tooltip = MODIFIED_CARD
		ui.back_to_file.setToolTip(tooltip)

	def _mark(self, *, modified: bool) -> None:
		"""Une fiche modifiée ne revient pas aux valeurs du fichier avant d'être enregistrée ou annulée."""
		super()._mark(modified=modified)
		if hasattr(self, "_back_to_file_tooltip"):
			self._refresh_check()

	def _read(self) -> None:
		"""Lit le sonore en base ; un nouveau stream est actif, sans adresse ni réglage."""
		# Un nouveau stream n'est pas encore en base : rien à pré-écouter avant son enregistrement.
		self.follow_preview()
		sound = new_stream()
		plays: list[SoundPlay] = []
		relations: list[Relation] = []
		with self.ports.card.together():
			if self.identifier is not None:
				found = self.sounds.sound(self.identifier)
				assert found is not None, f"sonore {self.identifier} absent"
				sound = found
				plays = self.uses.plays(self.identifier, PLAYS)
				relations = self.uses.relations(self.identifier)
			feeds = self.sounds.feeds()
			fallbacks = self.sounds.fallbacks()
		self._properties = dict(sound.properties)
		self._show(sound, feeds, fallbacks)
		self._show_plays(plays)
		self._show_peak_limit(sound.properties.get(LIMIT_KEY))
		self._show_positions((sound.properties.get(ENTRY_KEY), sound.properties.get(OUTPUT_KEY)))
		self._show_points(sound.properties)
		self._removed_list = []
		self._show_relations(relations)

	def _show_peak_limit(self, limit: float | None) -> None:
		"""Le seuil de crête propre du sonore (https://github.com/dascritch/machincast/issues/823) ; décoché sans seuil."""
		self.ui.has_peak_limit.setChecked(limit is not None)
		if limit is not None:
			self.ui.peak_limit.setValue(limit)

	def _show_positions(self, positions: tuple[str | None, str | None]) -> None:
		"""Les positions propres du sonore (https://github.com/dascritch/machincast/issues/823) ; une valeur inconnue
		suit les paramètres du service."""
		for selector, position in ((self.ui.fade_in_position, positions[0]), (self.ui.fade_out_position, positions[1])):
			rank = 0
			if position in POSITIONS:
				rank = rank_of(POSITION_CHOICES, position)
			selector.setCurrentIndex(rank)

	def _show_points(self, properties: Mapping[str, Any]) -> None:
		"""Les points propres des fondus (https://github.com/dascritch/machincast/issues/937) ; décoché sans point."""
		for key, name in ((POINT_ENTRY_KEY, "fade_in"), (POINT_OUTPUT_KEY, "fade_out")):
			getattr(self.ui, f"has_{name}_point").setChecked(key in properties)
			getattr(self.ui, f"{name}_point").setValue(float(properties.get(key, 0.0)))

	def _chosen_points(self) -> dict[str, float | None]:
		"""Les points propres des fondus, tels que la fiche les montre ; None : le silence détecté."""
		chosen: dict[str, float | None] = {}
		for key, name in ((POINT_ENTRY_KEY, "fade_in"), (POINT_OUTPUT_KEY, "fade_out")):
			chosen[key] = None
			if getattr(self.ui, f"has_{name}_point").isChecked():
				chosen[key] = round(getattr(self.ui, f"{name}_point").value(), 1)
		return chosen

	def _chosen_positions(self) -> tuple[Position | None, Position | None]:
		return self.ui.fade_in_position.currentData(), self.ui.fade_out_position.currentData()

	def _show(self, sound: StoredSound, feeds: list[FeedChoice], fallbacks: list[Named]) -> None:
		ui = self.ui
		self._audited = sound.audited
		self._file = sound.type == "file"
		self._duration = sound.duration
		self._name = (sound.title) or (Path((sound.location) or ("")).name)
		duration_text = ""
		if not self._file:
			self._name = (sound.title) or (sound.stream_url) or (sound.feed_url) or ("")
			duration_text = display.duration(None)
		if sound.duration is not None:
			duration_text = display.duration(sound.duration)
		ui.sound_type.setText(TYPES.get(sound.type, sound.type))
		ui.location.setText((sound.location) or (""))
		ui.sound_form.setRowVisible(ui.location_caption, self._file)
		ui.file_group.setVisible(self._file)
		if sound.location is not None:
			self._show_file(Path(sound.location), sound)
		self._refresh_check()
		ui.stream_group.setVisible(not self._file)
		# Un stream n'a pas de silences détectés : seul un fichier est audité.
		ui.silence_group.setVisible(self._file)
		self._show_silences(sound)
		ui.duration.setText(duration_text)
		self._show_state(sound.state)
		ui.artist.setText((sound.artist) or (""))
		ui.title.setText((sound.title) or (""))
		self._show_metadata(sound.music_metadata)
		self._show_crossfades(sound)
		ui.playback_max.setValue((sound.max_plays) or (0))
		ui.hiding.setCurrentIndex(rank_of(HIDINGS, sound.hide_metadata))
		self._show_date(ui.has_start, ui.broadcast_start, sound.broadcast_start)
		self._show_date(ui.has_end, ui.broadcast_end, sound.broadcast_end)
		self._show_feed(feeds, sound)
		self._show_fallback(fallbacks, sound.fallback_event_id)
		self._show_edited(sound.edited_fields)
		ui.timeline_place.setVisible(self._file)
		file = None
		if sound.location is not None:
			file = Path(sound.location)
		self._show_shape(file)
		self._bound_silences()
		self._refresh_timeline()
		self._initial_list = self._inputs()
		self._give_name_markers()

	def _show_silences(self, sound: StoredSound) -> None:
		self.ui.detection_silences.setChecked(sound.silence_detection)
		for box, count, silence in (
			(self.ui.has_detected_start, self.ui.detected_start, sound.detected_start),
			(self.ui.has_detected_end, self.ui.detected_end, sound.detected_end),
		):
			# Le maximum de la fiche précédente ne borne pas les silences de celle-ci : _borner_les_silences le règle.
			count.setMaximum(SILENCE_MAXIMAL)
			count.setValue(_seconds(silence))
			box.setChecked(silence is not None)

	def _show_state(self, state: str) -> None:
		# Tous les états, dans leur ordre ; ceux que l'interface ne pose pas sont grisés
		# (https://github.com/dascritch/machincast/issues/223).
		self.ui.state.clear()
		possible = STATE_CHOICE[state]
		model = self.ui.state.model()
		assert isinstance(model, QStandardItemModel)
		for code, state_name in STATES.items():
			self.ui.state.addItem(state_name, code)
			if code not in possible:
				item = model.item(self.ui.state.count() - 1)
				item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
		self.ui.state.setCurrentIndex(self.ui.state.findData(state))
		self.ui.state.setEnabled(len(possible) > 1)
		tooltip = ""
		if state in DEFECTIVE:
			tooltip = SET_ASIDE
		self.ui.state.setToolTip(tooltip)
		self.ui.state.setItemData(self.ui.state.findData("active"), tooltip, Qt.ItemDataRole.ToolTipRole)

	def _show_metadata(self, metadata: Mapping[str, Any]) -> None:
		musical_list = dict(metadata)
		for key, field in self.metadata.items():
			field.setText(str(musical_list.pop(key, "")))
		others = [_("{key}: {value}").format(key=key, value=value) for key, value in sorted(musical_list.items())]
		self.ui.other_metadata.setText(", ".join(others))

	def _show_crossfades(self, sound: StoredSound) -> None:
		# Un crossfade non paramétré (NULL) est décoché ; 0 seconde en est un (https://github.com/dascritch/machincast/issues/145).
		for box, slider, crossfade in (
			(self.ui.has_start_crossfade, self.ui.start_crossfade, sound.crossfade_start),
			(self.ui.has_end_crossfade, self.ui.end_crossfade, sound.crossfade_end),
		):
			slider.display(_seconds(crossfade))
			box.setChecked(crossfade is not None)

	def _show_feed(self, feeds: list[FeedChoice], sound: StoredSound) -> None:
		self.ui.feed.clear()
		for feed in feeds:
			self.ui.feed.addItem(feed.name, feed.identifier)
			self.ui.feed.setItemData(self.ui.feed.count() - 1, feed.url, URL)
		self.ui.by_feed.setEnabled(feeds != [])
		self.ui.feed.setCurrentIndex(self.ui.feed.findData(sound.feed_id))
		self.ui.url_stream.setText((sound.stream_url) or (""))
		self.ui.by_feed.setChecked(sound.feed_id is not None)
		self.ui.by_address.setChecked(sound.feed_id is None)
		self._mode_stream()

	def _show_fallback(self, fallbacks: list[Named], chosen: int | None) -> None:
		self.ui.fallback.clear()
		self.ui.fallback.addItem(_("None: the background programming"), None)
		for fallback in fallbacks:
			self.ui.fallback.addItem(fallback.name, fallback.identifier)
		self.ui.fallback.setCurrentIndex(self.ui.fallback.findData(chosen))

	def _show_edited(self, edited_fields: list[str]) -> None:
		self._edited_fields = edited_fields
		edited_text = ""
		if edited_fields != []:
			edited_text = _("Entered by hand, no longer changed by the indexer: {list}.").format(
				list=_labels(edited_fields)
			)
		self.ui.edited_fields.setText(edited_text)
		self.ui.edited_fields.setVisible(edited_text != "")
		self._refresh_check()

	def _show_date(self, box: QCheckBox, date: QDateTimeEdit, value: datetime | None) -> None:
		"""Une période sans date part de l'heure de l'horloge, à la minute, quand sa case se coche."""
		instant = (value) or (self.clock.now().replace(second=0, microsecond=0))
		date.setDateTime(QDateTime.fromSecsSinceEpoch(int(instant.timestamp())))
		# La case active la date quand elle change d'état (toggled).
		box.setChecked(value is not None)

	def _mode_stream(self) -> None:
		self.ui.url_stream.setEnabled(self.ui.by_address.isChecked())
		self.ui.feed.setEnabled(self.ui.by_feed.isChecked())

	def _inputs(self) -> dict[str, object]:
		"""Les champs modifiables, tels que la fiche les montre : colonne de sonores, ou music_metadata.<clé>."""
		inputs: dict[str, object] = {
			"artist": (conform(self.ui.artist.text())) or (None),
			"title": (conform(self.ui.title.text())) or (None),
		}
		for key, field in self.metadata.items():
			value: str | int | None = (conform(field.text())) or (None)
			if (key in INTEGERS) and (value is not None):
				value = int(value)
			inputs[f"music_metadata.{key}"] = value
		inputs["crossfade_start"] = _crossfade(self.ui.has_start_crossfade, self.ui.start_crossfade)
		inputs["crossfade_end"] = _crossfade(self.ui.has_end_crossfade, self.ui.end_crossfade)
		inputs["max_plays"] = (self.ui.playback_max.value()) or (None)
		inputs["hide_metadata"] = HIDINGS[self.ui.hiding.currentIndex()][0]
		inputs["broadcast_start"] = display.ticked_date(self.ui.has_start, self.ui.broadcast_start)
		inputs["broadcast_end"] = display.ticked_date(self.ui.has_end, self.ui.broadcast_end)
		if self.ui.silence_group.isVisibleTo(self):
			inputs["silence_detection"] = self.ui.detection_silences.isChecked()
			inputs["detected_start"] = _crossfade(self.ui.has_detected_start, self.ui.detected_start)
			inputs["detected_end"] = _crossfade(self.ui.has_detected_end, self.ui.detected_end)
		if self.ui.stream_group.isVisibleTo(self):
			inputs["stream_url"], inputs["feed_id"] = self._source()
			inputs["fallback_event_id"] = self.ui.fallback.currentData()
		inputs["state"] = self.ui.state.currentData()
		return inputs

	def _refuse_invalid(self, inputs: dict[str, object]) -> None:
		"""Lève Refusal pour une saisie que la fiche n'écrit pas : fin avant début, stream sans adresse, silences qui
		couvrent tout le fichier."""
		start, end = inputs["broadcast_start"], inputs["broadcast_end"]
		if (isinstance(start, datetime)) and (isinstance(end, datetime)) and (end <= start):
			raise Refusal(_("The end of the broadcast must follow its start."), self.ui.has_start, self.ui.has_end)
		if ("stream_url" in inputs) and (inputs["stream_url"] is None) and (inputs["feed_id"] is None):
			raise Refusal(_("The address of the stream is required."), self.ui.by_address, self.ui.by_feed)
		# Seuls des silences saisis sont refusés : l'indexeur ne mesure jamais des silences qui couvrent tout le
		# fichier.
		silences = {side: inputs.get(side) for side in ("detected_start", "detected_end")}
		entered = any(silence != self._initial_list.get(side) for side, silence in silences.items())
		total = sum((silence for silence in silences.values() if isinstance(silence, timedelta)), timedelta(0))
		if (entered) and (self._duration is not None) and (total >= self._duration):
			raise Refusal(
				_("The detected silences must leave some sound: together, shorter than the duration of the sound."),
				self.ui.has_detected_start,
				self.ui.has_detected_end,
			)

	def _source(self) -> tuple[str | None, int | None]:
		"""L'adresse propre du stream, ou le feed qu'il suit."""
		if self.ui.by_address.isChecked():
			return (self.ui.url_stream.text().strip()) or (None), None
		return None, self.ui.feed.currentData()

	def _write(self) -> int:
		inputs = self._inputs()
		self._refuse_invalid(inputs)
		identifier = self.identifier
		if identifier is None:
			# Un nouveau stream entre en base avec son adresse ; ses autres champs s'écrivent comme une modification.
			identifier = self.sounds.insert_stream(*self._source())
		modified = {field: value for field, value in inputs.items() if value != self._initial_list[field]}
		if modified.get("state") == "active":
			self.reenabled = self.states.ask_recheck([identifier])
		if not self.sounds.update(identifier, EditedSound(modified, self._settings()), self.clock.now()):
			raise Refusal(_("This sound is no longer in the database."))
		for category, item in self._removed_list:
			self.uses.remove(identifier, category, item)
		return identifier

	def _show_relations(self, relations: list[Relation]) -> None:
		table = self.ui.relations
		table.setRowCount(0)
		for relation in relations:
			row = table.rowCount()
			table.insertRow(row)
			# L'icône du genre (https://github.com/dascritch/machincast/issues/215).
			category = display.CATEGORIES.get(relation.category, relation.category)
			table.setItem(row, 0, QTableWidgetItem(icons.icon_of(relation.category), category))
			cell = QTableWidgetItem(relation.name)
			cell.setData(RELATION, (relation.category, relation.identifier))
			# Une banque dont le sonore sort des durées (https://github.com/dascritch/machincast/issues/147).
			gap = display.outside_durations(self._duration, relation.minimum, relation.maximum, relation.name)
			if gap is not None:
				cell.setIcon(display.anomaly_icon(self))
				cell.setToolTip(gap)
			table.setItem(row, 1, cell)
		self.ui.no_relation.setVisible(relations == [])
		self._show_applied_silences([relation.name for relation in relations if relation.silence_detection])

	def _show_applied_silences(self, banks: list[str]) -> None:
		"""Les banques qui jouent le sonore sans ses silences détectés, même sa case décochée
		(https://github.com/dascritch/machincast/issues/672) : seules les banques ont ce réglage."""
		named = []
		for name in banks:
			named.append(_("“{name}”").format(name=name))
		text = ""
		if banks != []:
			text = ngettext(
				"Played without its detected silences by the bank {names}.",
				"Played without its detected silences by the banks {names}.",
				len(banks),
			).format(names=", ".join(named))
		self.applied_silences.setText(text)
		self.applied_silences.setVisible(banks != [])
		self._banked = banks != []
		self._refresh_timeline()

	def relation_menu(self, row: int) -> QMenu | None:
		"""Le menu du clic droit sur cette ligne des relations : « ➖ Retirer de la banque « Jingles » » ; aucun hors
		d'une ligne, ou pour un sonore supprimé, dont la fiche ne se modifie pas."""
		name = self.ui.relations.item(row, 1)
		if (name is None) or (self.deleted_at is not None):
			return None
		category, _identifier = name.data(RELATION)
		menu = QMenu(self)
		remove = menu.addAction(
			label(REMOVE, _("Remove from {items} “{text}”").format(items=ITEMS[category], text=name.text()))
		)
		remove.triggered.connect(lambda _ticked=False: self.remove_relation(row))
		return menu

	def remove_relation(self, row: int) -> None:
		"""La relation quitte la fiche, jusqu'à « Enregistrer » ; d'une banque qui indexe le fichier, seulement après
		l'avertissement que la prochaine indexation l'y remettra."""
		name = self.ui.relations.item(row, 1)
		assert name is not None
		category, identifier = name.data(RELATION)
		directory = None
		if category == "bank":
			directory = self._bank_directory(identifier)
		if directory is not None:
			response = dialogs.confirm_removal(self, removal_warning(self._name, directory))
			if response is Removal.OPEN_FOLDER:
				dialogs.open_folder(Path(self.ui.location.text()).parent)
			if response is not Removal.REMOVE:
				return
		self._removed_list.append((str(category), int(identifier)))
		self.ui.relations.removeRow(row)
		self.ui.no_relation.setVisible(self.ui.relations.rowCount() == 0)
		self._modify()

	def _bank_directory(self, bank: int) -> str | None:
		"""Le répertoire de la banque où se trouve le fichier du sonore, même dans un sous-répertoire ; None hors de
		tous, ou pour un stream."""
		if not self._file:
			return None
		path = Path(self.ui.location.text())
		for directory in self.uses.bank_directories(bank):
			if path.is_relative_to(directory):
				return directory
		return None

	def _open_relation(self, cell: QTableWidgetItem) -> None:
		name = self.ui.relations.item(cell.row(), 1)
		assert name is not None
		category, identifier = name.data(RELATION)
		self.requested_opening.emit(category, identifier, name.text())

	def _show_file(self, path: Path, sound: StoredSound) -> None:
		"""Ce que la base sait du fichier, et ce que le fichier dit de lui-même, sans être modifié."""
		ui = self.ui
		ui.type_mime.setText((sound.mime_type) or (pgettext("masculine", "unknown")))
		ui.checks_at.setText(_("never"))
		if sound.checked_at is not None:
			ui.checks_at.setText(display.date(sound.checked_at))
		ui.encoding.setText("inconnu")
		try:
			state = path.stat()
		except OSError:
			for field in (ui.size, ui.created_at, ui.modified_at):
				field.setText(_("not found"))
			return
		ui.size.setText(display.size(state.st_size))
		ui.modified_at.setText(display.date(datetime.fromtimestamp(state.st_mtime).astimezone()))
		ui.created_at.setText(_("unknown"))
		birth = _birth(path)
		if birth is not None:
			ui.created_at.setText(display.date(birth))
		# La base refuse une durée nulle.
		if sound.duration is not None:
			ui.encoding.setText(f"≈ {round(state.st_size * 8 / sound.duration.total_seconds() / 1000)} kbit/s")

	def _show_plays(self, plays: list[SoundPlay]) -> None:
		table = self.ui.plays
		table.setRowCount(0)
		for play in plays:
			row = table.rowCount()
			table.insertRow(row)
			for column, text in enumerate(_cells(play)):
				table.setItem(row, column, QTableWidgetItem(text))
			details = [
				_("{hour} {kind}: {message}").format(
					hour=display.hour(incident.at), kind=logged(incident.kind), message=logged(incident.message)
				)
				for incident in play.incidents
			]
			last = table.item(row, table.columnCount() - 1)
			assert last is not None
			last.setToolTip("\n".join(details))

	def _address(self) -> str:
		if self.ui.by_address.isChecked():
			return self.ui.url_stream.text().strip()
		return str(self.ui.feed.currentData(URL))

	def _test(self) -> None:
		self.ui.test.setEnabled(False)
		self.ui.trial_result.setText(_("Stream test running…"))
		self.trial.launch(self._address())

	def _finished_trial(self, answers: bool, detail: str) -> None:  # noqa: FBT001  # signal de Qt : le booléen arrive par sa position
		self.ui.trial_result.setText(trial_result(answers=answers, detail=detail))
		self.ui.test.setEnabled(True)


def _crossfade(box: QCheckBox, count: QDoubleSpinBox | DurationSlider) -> timedelta | None:
	"""Le crossfade, ou le silence détecté, saisi ; None s'il n'est pas paramétré, ou pas détecté."""
	if not box.isChecked():
		return None
	return timedelta(seconds=count.value())


def _seconds(value: timedelta | None) -> float:
	return ((value) or (timedelta(0))).total_seconds()


def _labels(fields: list[str]) -> str:
	"""Le nom à l'écran de ces champs."""
	return ", ".join(LABELS.get(field, field) for field in fields)


def _cells(play: SoundPlay) -> list[str]:
	"""Un passage : son début, sa fin, sa durée, ce qui l'a fait jouer et le genre de ses incidents."""
	end, duration = _("ongoing"), ""
	if play.end is not None:
		end = display.hour(play.end)
	if play.duration is not None:
		duration = display.duration(play.duration)
	origins = [(name) or ("") for name in (play.event, play.sequence, play.bank)]
	kinds = ", ".join(logged(incident.kind) for incident in play.incidents)
	return [f"{play.start.astimezone():%Y-%m-%d %H:%M:%S}", end, duration, *origins, kinds]


def _birth(path: Path) -> datetime | None:
	"""La date de création du fichier, que stat lit dans le système de fichiers ; None si le système n'en garde pas.

	Python ne la donne pas sous Linux : stat (coreutils) la demande à statx.
	"""
	try:
		output = subprocess.run(
			["stat", "--format=%W", str(path)], capture_output=True, text=True, check=True, timeout=STAT_DELAY
		).stdout
		seconds = int((output.strip()) or ("0"))
	# Un partage réseau qui ne répond plus, ou une réponse inattendue, laisse la date inconnue, sans figer ni faire
	# planter la fiche (https://github.com/dascritch/machincast/issues/187).
	except (OSError, subprocess.SubprocessError, ValueError):
		return None
	if seconds <= 0:
		return None
	return datetime.fromtimestamp(seconds).astimezone()

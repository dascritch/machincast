"""Les réglages d'un sonore que l'onglet « Enchaînements » laisse changer, et où ils s'enregistrent
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Les commandes (Fields) sont celles du tableau « Paramètres fins de lecture » de la pré-écoute
(machincast.interface.fine_settings), pour le seul côté qui sert à l'enchaînement : la fin du sortant, le début de l'entrant.
Un réglage changé s'essaie aussitôt, comme l'antenne le jouerait : couper la lecture fait jouer le sonore sans ses silences,
et une position donne au fondu son point, sans quoi elle n'en tiendrait pas compte. Il ne s'enregistre que sur demande, pour
une cible (Target) : le sonore, une de ses banques, ou tous les sonores, par défaut.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta
from functools import partial
from typing import Any, Protocol

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QFormLayout, QPushButton, QSizePolicy, QWidget

from machincast.configuration import Crossfades
from machincast.i18n import _, counted
from machincast.interface import dialogs, preferences
from machincast.interface.banks_repository import BanksRepository
from machincast.interface.card import rank_of
from machincast.interface.fine_settings import (
	POSITION_CHOICES,
	ROWS,
	Chosen,
	Side,
	as_stored,
	chosen_plan,
	save_differences,
)
from machincast.interface.fine_settings_repository import Edge, FineSettingsRepository, StoredSettings
from machincast.interface.timeline import Plan, seconds
from machincast.shared.fades import RECEDE_LABELS

EDGES: dict[bool, Edge] = {True: "start", False: "end"}
"""Le côté du sonore, dans les noms des réglages, selon que son début ou sa fin s'enchaîne."""
INSIDE = {"start": "starts", "end": "ends"}
"""La position qui place le fondu dans la lecture, de chaque côté."""
CROSSFADES = {True: _("start crossfade"), False: _("end crossfade")}
RULES = {"sound": "default"}
"""Une banque qui gardait les crossfades de ses sonores en donne désormais un à ceux qui n'en ont pas ; une autre garde sa
règle."""
QUESTIONS = {
	"forced": _("Set the {crossfade} to {seconds} for all the sounds of the bank “{name}”, whatever their own?"),
	"default": _(
		"Set the {crossfade} to {seconds} for the sounds of the bank “{name}” that have none? The others keep "
		"theirs{including}."
	),
}
BY_DEFAULT = _(
	"Set the default {crossfade} to {seconds}? {sounds}{recede} The broadcast takes it from the next sound on."
)
RECEDE_TOOLTIP = _(
	"A fade that falls in a silence shorter than itself moves back into the sound to keep its duration. Manual "
	"editing: the playback, the fade point or the fade position is set by hand for this sound."
)
RECEDED = {
	True: _(" The fades of all the sounds played without their silences move back into the sound: {rule}."),
	False: "",
}
"""Ce que la question dit du recul, selon qu'il change."""
INCLUDING = {True: _(", including this one"), False: ""}


class Fields(QWidget):
	"""Les commandes d'un côté du sonore, et les boutons qui les enregistrent ou les oublient."""

	edited = Signal()

	def __init__(self, parent: QWidget, *, entry: bool) -> None:
		super().__init__(parent)
		self.side = Side(entry=entry, decimals=2)
		self.edge = EDGES[entry]
		self.silences = QCheckBox(_("Play without the detected silences"), self)
		self.recede = QComboBox(self)
		for rule, text in RECEDE_LABELS.items():
			self.recede.addItem(text, rule)
		self.save = QPushButton(self)
		self.revert = QPushButton(_("Back to the saved settings"), self)
		self.rows = QFormLayout(self)
		self.rows.setContentsMargins(0, 0, 0, 0)
		for text, controls in zip(ROWS, self.side.parts(), strict=True):
			self.rows.addRow(text, controls)
		self.rows.addRow(_("Fade moved back"), self.recede)
		self.rows.addRow(self.silences)
		# L'un sous l'autre : le texte du premier change avec ce qui est choisi, sans élargir le bloc.
		self.rows.addRow(self.save)
		self.rows.addRow(self.revert)
		# Une liste ou un nombre n'a que la largeur de ses textes.
		for control in (self.side.silence, self.side.point, self.side.position, self.recede):
			control.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
		self.side.silence.valueChanged.connect(partial(self._react, self._cut))
		self.side.position.currentIndexChanged.connect(partial(self._react, self._anchor))
		self.silences.toggled.connect(partial(self._react, self._loosen))
		self.side.duration.valueChanged.connect(partial(self._react, lambda: self.side.auto.setChecked(False)))
		self.side.follow(self._edit)
		self.silences.toggled.connect(self._edit)
		self.recede.currentIndexChanged.connect(self._edit)

	def _react(self, act: Callable[[], None], _value: object) -> None:
		"""Ce qu'entraîne une commande changée par l'utilisateur, pas par ce que l'onglet montre."""
		if not self.signalsBlocked():
			act()

	def _cut(self) -> None:
		"""La lecture se coupe à sa borne : les silences ne se jouent plus, et le fondu, dont aucune position n'est choisie, se
		place dans la lecture."""
		self.silences.setChecked(True)
		self.side.attach()
		if self.side.position.currentData() is None:
			self.side.position.setCurrentIndex(rank_of(POSITION_CHOICES, INSIDE[self.edge]))

	def _anchor(self) -> None:
		"""Quand les silences se jouent, l'antenne ne tient compte d'une position choisie qu'autour d'un point propre."""
		self.side.anchored = (self.side.position.currentData() is not None) and (not self.silences.isChecked())

	def _loosen(self) -> None:
		"""Jouer les silences, ou ne plus les jouer : le fondu suit de nouveau le bord de la lecture."""
		self.side.anchored = False

	def slide(self, name: str, position: float) -> None:
		"""Un curseur de la piste, posé à cette position du fichier."""
		self.side.put_slider(name, position, self.stored.duration.total_seconds(), preferences.crossfades())
		if name == self.edge:
			self._cut()

	def _enable(self) -> None:
		"""Le fade décoché grise ses réglages ; en auto, ils restent réglables."""
		for control in (self.side.auto, *self.side.controls()):
			control.setEnabled(self.side.fade.isChecked())

	def _show_rows(self) -> None:
		"""Seulement les réglages que garde ce qui est choisi, dans l'ordre des lignes : la lecture, le point, la position et les
		silences n'appartiennent qu'au sonore, et le recul est commun à tous
		(https://github.com/dascritch/machincast/issues/1291)."""
		own = self.own
		for row, kept in enumerate((own, True, own, own, True, self.by_default, own)):
			self.rows.setRowVisible(row, kept)
		self.side.auto.setVisible(own)

	def _edit(self) -> None:
		self._enable()
		self.edited.emit()

	def fill(self, stored: StoredSettings, plan: Plan, target: "Target") -> None:
		"""Montre ce plan de ce sonore, sans le dire changé. target : à qui sont ces réglages, et pour qui ils s'enregistrent.
		Au sonore, un crossfade qu'il ne
		règle pas est en auto ; par défaut, ses fondus n'ont ni point ni position propres."""
		self.stored, self.target = stored, target
		self.save.setText(target.button)
		self.own, self.by_default = isinstance(target, SoundTarget), isinstance(target, DefaultTarget)
		self._show_rows()
		self.blockSignals(True)
		self.side.fill(
			getattr(stored, f"detected_{self.edge}"),
			{True: {}, False: stored.properties}[self.by_default],
			getattr(plan, f"{self.edge}_crossfade"),
			auto=(self.own) and (self.crossfade() is None),
		)
		self.recede.setCurrentIndex(self.recede.findData(preferences.crossfades().recede))
		self.silences.setChecked(plan.removed_silences)
		self._enable()
		self.known, self.known_plan = self.chosen(), plan
		"""Ce que montrent les commandes quand rien n'est changé, et ce que l'antenne en fait."""
		self.blockSignals(False)

	def crossfade(self) -> timedelta | None:
		"""Le crossfade que le sonore règle lui-même, tel qu'enregistré."""
		found: timedelta | None = getattr(self.stored, f"crossfade_{self.edge}")
		return found

	def duration(self) -> timedelta:
		"""Celle que montrent les commandes, nulle quand le fondu est décoché."""
		return timedelta(seconds=self.side.seconds()) * self.side.fade.isChecked()

	def chosen(self) -> Chosen:
		"""Les réglages du sonore, ce côté tel que les commandes le montrent."""
		shown = {f"detected_{self.edge}": self.side.played(), f"crossfade_{self.edge}": self.side.crossfade()}
		silences = self.silences.isChecked()
		return replace(as_stored(self.stored), **shown, points=self.side.own(), silence_detection=silences)

	def changed(self) -> bool:
		"""Des réglages montrés ne sont pas enregistrés."""
		return (self.chosen() != self.known) or (self.recede.currentData() != preferences.crossfades().recede)

	def offer_saving(self) -> None:
		"""Les boutons s'offrent quand il y a de quoi faire ; le recul essayé ne s'enregistre que par défaut."""
		self.revert.setEnabled(self.changed())
		self.save.setEnabled((self.changed()) and ((self.by_default) or (self.chosen() != self.known)))

	def plan(self, defects: Crossfades) -> Plan:
		"""Ce que l'antenne en ferait, selon les règles de sa banque tant que seul le recul change ; un fondu en auto montre la
		durée qu'elle retient."""
		plan = chosen_plan(self.stored, self.chosen(), replace(defects, recede=self.recede.currentData()))
		if self.chosen() == self.known:
			plan = replace(self.known_plan, recede=plan.recede)
		if self.side.auto.isChecked():
			self.blockSignals(True)
			self.side.exact_duration.put(getattr(plan, f"{self.edge}_crossfade"))
			self.blockSignals(False)
		return plan


@dataclass(frozen=True)
class SavingPorts:
	fine_settings: FineSettingsRepository
	banks: BanksRepository
	change_defaults: Callable[[Crossfades], None]
	"""Fait valoir d'autres crossfades par défaut, dans la configuration, l'interface et la diffusion en marche ; lève
	OSError si la configuration ne s'écrit pas."""


class Target(Protocol):
	"""Ce pour quoi des réglages s'enregistrent."""

	@property
	def button(self) -> str:
		"""Ce que dit le bouton qui les enregistre."""
		...

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		"""Faux si l'utilisateur y renonce ; lève Unreachable quand la base ne répond pas, OSError quand la configuration ne
		s'écrit pas."""
		...


@dataclass(frozen=True)
class SoundTarget:
	sound: int
	button: str = _("Save for the sound")

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		save_differences(ports.fine_settings, self.sound, fields.stored, fields.chosen())
		return True


@dataclass(frozen=True)
class BankTarget:
	bank: int
	name: str
	button: str = _("Save for the bank")

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		"""Une banque ne règle que la durée du crossfade, pour tous ses sonores : elle se confirme."""
		bank, side = ports.banks.bank(self.bank), fields.side
		if bank is None:
			return True
		known = getattr(bank, f"crossfade_{fields.edge}_rule")
		rule = RULES.get(known, known)
		question = QUESTIONS[rule].format(
			crossfade=CROSSFADES[side.entry],
			seconds=seconds(fields.duration().total_seconds()),
			name=self.name,
			including=INCLUDING[fields.crossfade() is not None],
		)
		title, cancel = _("Save for the bank"), _("Cancel the saving for the bank")
		confirmed = dialogs.confirm_action(fields, title, question, cancel=cancel)
		if confirmed:
			changes: dict[str, Any] = {
				f"crossfade_{fields.edge}_rule": rule,
				f"crossfade_{fields.edge}": fields.duration(),
			}
			ports.banks.update(self.bank, replace(bank, **changes))
		return confirmed


@dataclass(frozen=True)
class DefaultTarget:
	"""Les durées par défaut des paramètres du service, seules à changer sans administrateur ni redémarrage de la
	diffusion."""

	button: str = _("Save by default")

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		"""Elles valent pour tous les sonores qui n'ont pas leur crossfade : la question dit combien."""
		sounds = counted(
			"It applies to the {count} sound that sets none itself, unless its bank gives it one.",
			"It applies to the {count} sounds that set none themselves, unless their bank gives them one.",
			ports.fine_settings.without_crossfade(fields.edge),
		)
		recede = fields.recede.currentData()
		question = BY_DEFAULT.format(
			crossfade=CROSSFADES[fields.side.entry],
			seconds=seconds(fields.duration().total_seconds()),
			sounds=sounds,
			recede=RECEDED[recede != preferences.crossfades().recede].format(rule=RECEDE_LABELS[recede]),
		)
		title, cancel = _("Save by default"), _("Cancel the saving of the default settings")
		confirmed = dialogs.confirm_action(fields, title, question, cancel=cancel)
		if confirmed:
			changes: dict[str, Any] = {fields.edge: (fields.duration()) or (None), "recede": recede}
			ports.change_defaults(replace(preferences.crossfades(), **changes))
		return confirmed

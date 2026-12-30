"""Les réglages d'un sonore que l'onglet « Enchaînements » laisse changer, et où ils s'enregistrent
(https://github.com/dascritch/machincast/issues/1006, spec § 8.16).

Les commandes (Fields) sont celles du tableau « Paramètres fins de lecture » de la pré-écoute
(machincast.interface.fine_settings), pour le seul côté qui sert à l'enchaînement : la fin du sortant, le début de l'entrant.
Un réglage changé s'essaie aussitôt. Il ne s'enregistre que sur demande, pour une cible (Target) : le sonore, ou une de ses
banques.
"""

from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any, Protocol

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QCheckBox, QFormLayout, QHBoxLayout, QMenu, QPushButton, QWidget

from machincast.configuration import Crossfades
from machincast.i18n import _
from machincast.interface import dialogs
from machincast.interface.banks_repository import BanksRepository
from machincast.interface.fine_settings import ROWS, Chosen, Side, as_stored, chosen_plan, save_differences
from machincast.interface.fine_settings_repository import FineSettingsRepository, StoredSettings
from machincast.interface.timeline import Plan, seconds

EDGES = {True: "start", False: "end"}
"""Le côté du sonore, dans les noms des réglages, selon que son début ou sa fin s'enchaîne."""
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
INCLUDING = {True: _(", including this one"), False: ""}


class Fields(QWidget):
	"""Les commandes d'un côté du sonore, et les boutons qui les enregistrent ou les oublient."""

	edited = Signal()

	def __init__(self, parent: QWidget, *, entry: bool) -> None:
		super().__init__(parent)
		self.side = Side(entry=entry)
		self.edge = EDGES[entry]
		self.silences = QCheckBox(_("Play without the detected silences"), self)
		self.save = QPushButton(_("Save for…"), self)
		self.menu = QMenu(self.save)
		self.menu.setToolTipsVisible(True)
		self.save.setMenu(self.menu)
		self.revert = QPushButton(_("Back to the saved settings"), self)
		buttons = QHBoxLayout()
		buttons.addWidget(self.save)
		buttons.addWidget(self.revert)
		arrangement = QFormLayout(self)
		arrangement.setContentsMargins(0, 0, 0, 0)
		for text, controls in zip(ROWS, self.side.parts(), strict=True):
			arrangement.addRow(text, controls)
		arrangement.addRow(self.silences)
		arrangement.addRow(buttons)
		self.side.follow(self._edit)
		self.silences.toggled.connect(self._edit)

	def _edit(self) -> None:
		self.side.enable()
		self.edited.emit()

	def fill(self, stored: StoredSettings, plan: Plan, *, own: bool) -> None:
		"""Montre ce plan de ce sonore, sans le dire changé. own : il ne vient que des réglages du sonore ; un crossfade qu'il
		ne règle pas est alors en auto."""
		self.stored = stored
		self.blockSignals(True)
		self.side.fill(
			getattr(stored, f"detected_{self.edge}"),
			stored.properties,
			getattr(plan, f"{self.edge}_crossfade"),
			auto=(own) and (self.crossfade() is None),
		)
		self.silences.setChecked(plan.removed_silences)
		self.side.enable()
		self.blockSignals(False)

	def crossfade(self) -> timedelta | None:
		"""Le crossfade que le sonore règle lui-même, tel qu'enregistré."""
		found: timedelta | None = getattr(self.stored, f"crossfade_{self.edge}")
		return found

	def chosen(self) -> Chosen:
		"""Les réglages du sonore, ce côté tel que les commandes le montrent."""
		shown = {f"detected_{self.edge}": self.side.played(), f"crossfade_{self.edge}": self.side.crossfade()}
		return replace(as_stored(self.stored), **shown, points=self.side.own())

	def plan(self, defects: Crossfades) -> Plan:
		return chosen_plan(self.stored, self.chosen(), defects, silences=self.silences.isChecked())


@dataclass(frozen=True)
class SavingPorts:
	fine_settings: FineSettingsRepository
	banks: BanksRepository


class Target(Protocol):
	"""Ce pour quoi des réglages s'enregistrent."""

	@property
	def label(self) -> str: ...

	@property
	def refusal(self) -> str:
		"""Pourquoi rien ne s'y enregistre d'ici ; vide sinon."""
		...

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		"""Faux si l'utilisateur y renonce ; lève Unreachable quand la base ne répond pas."""
		...


@dataclass(frozen=True)
class SoundTarget:
	sound: int
	label: str = _("This sound")
	refusal: str = ""

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		save_differences(
			ports.fine_settings, self.sound, fields.stored, fields.chosen(), silences=fields.silences.isChecked()
		)
		return True


@dataclass(frozen=True)
class BankTarget:
	bank: int
	name: str
	refusal: str = ""

	@property
	def label(self) -> str:
		return _("The bank “{name}”").format(name=self.name)

	def save(self, ports: SavingPorts, fields: Fields) -> bool:
		"""Une banque ne règle que la durée du crossfade, pour tous ses sonores : elle se confirme."""
		bank, side = ports.banks.bank(self.bank), fields.side
		if bank is None:
			return True
		known = getattr(bank, f"crossfade_{fields.edge}_rule")
		rule = RULES.get(known, known)
		duration = side.seconds() * side.fade.isChecked()
		question = QUESTIONS[rule].format(
			crossfade=CROSSFADES[side.entry],
			seconds=seconds(duration),
			name=self.name,
			including=INCLUDING[fields.crossfade() is not None],
		)
		title, cancel = _("Save for the bank"), _("Cancel the saving for the bank")
		confirmed = dialogs.confirm_action(fields, title, question, cancel=cancel)
		if confirmed:
			changes: dict[str, Any] = {
				f"crossfade_{fields.edge}_rule": rule,
				f"crossfade_{fields.edge}": timedelta(seconds=duration),
			}
			ports.banks.update(self.bank, replace(bank, **changes))
		return confirmed


@dataclass(frozen=True)
class DefaultTarget:
	"""Les paramètres du service : ils demandent un administrateur, et redémarrent la diffusion."""

	label: str = _("By default")
	refusal: str = _("The default settings are changed in File → Broadcast service settings…")

	def save(self, _ports: SavingPorts, _fields: Fields) -> bool:
		return False

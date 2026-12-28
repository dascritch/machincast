"""Les champs d'un mode d'envoi, dans le formulaire de l'onglet « Destinations »
(https://github.com/dascritch/machincast/issues/1138)."""

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

from PySide6.QtCore import Property, QObject, Signal
from PySide6.QtWidgets import QCheckBox, QComboBox, QLabel, QLineEdit, QSpinBox, QWidget

from machincast_push.messages import CONTACT, GAP
from machincast_push.model import Destination
from machincast_push.texts import t

KEPT = "saved, leave empty to keep it"
"""Le texte d'un champ secret déjà enregistré."""


class Editor(Protocol):
	"""Ce que l'onglet « Destinations » prête aux champs d'un mode d'envoi."""

	def widget(self) -> QWidget:
		"""Le parent des champs."""
		...

	def current_name(self) -> str:
		"""La clé de la destination montrée, ou "" sans destination."""
		...

	def save(self) -> bool:
		"""Enregistre la destination telle que le formulaire la montre ; vrai si elle l'est."""
		...

	def keeps_secrets(self) -> bool:
		"""machincast.toml a la clé qui chiffre les secrets : sans elle, enregistrer un secret est refusé."""
		...

	def tell(self, text: str) -> None:
		"""Écrit ce texte dans la ligne de résultat de la fenêtre."""
		...

	def notify(self, text: str, *, failure: bool) -> None:
		"""Un résultat à ne pas manquer : dans la ligne de résultat, et dans une fenêtre."""
		...


class Panel(QObject):
	"""Les champs d'un mode : l'onglet les place, et ne montre que ceux du mode choisi."""

	changed = Signal()
	"""Une saisie : la destination peut s'enregistrer."""
	arranged = Signal()
	"""Les champs à montrer ne sont plus les mêmes."""
	addressed = False
	"""Le mode envoie à une adresse : le champ « Adresse » se montre."""
	address_hint = "https://…"
	"""Une adresse de ce mode, en gris dans le champ vide."""

	def __init__(self, editor: Editor) -> None:
		super().__init__(editor.widget())
		self.editor = editor
		self.rows: list[tuple[str, QWidget]] = []
		"""Chaque champ et son étiquette, déjà traduite ; sans étiquette, il prend toute la largeur."""

	def shows(self, field: QWidget) -> bool:
		"""Ce champ se montre quand le mode est choisi."""
		return True

	def fill(self, destination: Destination) -> None:
		"""Montre les réglages de cette destination ; d'un secret, la fenêtre sait seulement s'il est enregistré
		(Destination.kept)."""

	def settings(self) -> dict[str, Any]:
		"""Les réglages en clair à enregistrer, par leur clé."""
		return {}

	def secrets(self, stored: Destination) -> dict[str, Any]:
		"""Les secrets à changer, par leur clé ; None en retire un, et un champ laissé vide garde celui qui est
		enregistré."""
		return {}


class NotePanel(Panel):
	"""Un mode sans réglage : une phrase, écrite à chaque destination montrée."""

	def __init__(self, editor: Editor, name: str, text: Callable[[], str]) -> None:
		super().__init__(editor)
		self.text = text
		self.note = _note(editor.widget(), name, "")
		self.rows = [("", self.note)]

	def fill(self, destination: Destination) -> None:
		self.note.setText(self.text())


class Choice(QComboBox):
	"""Une valeur parmi d'autres, chacune avec son nom, déjà traduit."""

	def __init__(self, parent: QWidget, choices: Sequence[tuple[str, str]]) -> None:
		super().__init__(parent)
		for value, name in choices:
			self.addItem(name, value)

	def _chosen(self) -> str:
		return str(self.currentData())

	def _choose(self, value: str) -> None:
		"""La première, pour une valeur inconnue."""
		self.setCurrentIndex(max(self.findData(value), 0))

	chosen = Property(str, _chosen, _choose)


@dataclass(frozen=True)
class Field:
	"""Un champ d'un mode d'envoi : sa clé, son étiquette, déjà traduite, et sa valeur par défaut, dont le type choisit le
	champ, un texte, un nombre ou une case à cocher."""

	key: str
	label: str
	default: str | int | bool = ""
	hint: str = ""
	"""En gris dans un texte vide."""
	secret: bool = False
	"""Un texte enregistré chiffré, et jamais réaffiché."""
	choices: Sequence[tuple[str, str]] = ()
	"""Les seules valeurs possibles, chacune avec son nom, déjà traduit."""
	suffix: str = ""
	largest: int = 65535

	def widget(self, parent: QWidget) -> QWidget:
		if self.choices != ():
			return Choice(parent, self.choices)
		kinds: dict[type, Callable[[QWidget], QWidget]] = {str: self._line, int: self._number, bool: QCheckBox}
		return kinds[type(self.default)](parent)

	def _line(self, parent: QWidget) -> QWidget:
		line = QLineEdit(parent)
		line.setPlaceholderText(self.hint)
		if self.secret:
			line.setEchoMode(QLineEdit.EchoMode.Password)
		return line

	def _number(self, parent: QWidget) -> QWidget:
		number = QSpinBox(parent)
		number.setRange(0, self.largest)
		number.setSuffix(self.suffix)
		return number


def contact_field() -> Field:
	"""La personne qui désinscrit un destinataire (machincast_push.messages.farewell)."""
	return Field(CONTACT, t("Contact to unsubscribe"), hint="Claire Martin, claire@radio.example")


def gap_field(minutes: int) -> Field:
	"""L'intervalle le plus court entre deux messages publics (machincast_push.messages.GAP), un jour au plus."""
	return Field(GAP, t("At most one message per"), minutes, suffix=" min", largest=24 * 60)


KINDS = {
	Choice: ("chosen", "currentIndexChanged"),
	QCheckBox: ("checked", "toggled"),
	QSpinBox: ("value", "valueChanged"),
	QLineEdit: ("text", "textChanged"),
}
"""De chaque sorte de champ, la propriété Qt de sa valeur, et le signal d'une saisie."""


def _value(widget: QWidget) -> Any:
	property_, _signal = KINDS[type(widget)]
	found = widget.property(property_)
	if isinstance(found, str):
		return found.strip()
	return found


def _show(widget: QWidget, value: Any) -> None:
	property_, _signal = KINDS[type(widget)]
	widget.setProperty(property_, value)


class FormPanel(Panel):
	"""Les champs que déclare un mode (https://github.com/dascritch/machincast/issues/1152) : ses réglages et ses secrets
	s'enregistrent sous le nom du mode, où Destination.option et Destination.hidden les lisent."""

	def __init__(
		self, editor: Editor, mode: str, fields: Sequence[Field], *, address_hint: str = "", note: str = ""
	) -> None:
		"""address_hint, une adresse d'exemple, montre le champ « Adresse » ; note, une phrase sous les champs."""
		super().__init__(editor)
		self.mode = mode
		self.address_hint = address_hint
		self.addressed = address_hint != ""
		self.open_fields: dict[str, tuple[Field, QWidget]] = {}
		self.secret_fields: dict[str, tuple[Field, QWidget]] = {}
		for field in fields:
			widget = field.widget(editor.widget())
			widget.setObjectName(f"{mode}_{field.key}")
			_property, signal = KINDS[type(widget)]
			getattr(widget, signal).connect(self.changed)
			{False: self.open_fields, True: self.secret_fields}[field.secret][field.key] = (field, widget)
			self.rows.append((field.label, widget))
		if note != "":
			self.rows.append(("", _note(editor.widget(), f"{mode}_note", note)))

	def fill(self, destination: Destination) -> None:
		shown = Destination(destination.name, transport=self.mode, settings=destination.settings)
		for key, (field, widget) in self.open_fields.items():
			_show(widget, shown.option(key, field.default))
		stored = destination.kept.get(self.mode, {})
		for key, (field, widget) in self.secret_fields.items():
			_show(widget, "")
			hint = field.hint
			if stored.get(key):
				hint = t(KEPT)
			widget.setProperty("placeholderText", hint)

	def settings(self) -> dict[str, Any]:
		return {self.mode: {key: _value(widget) for key, (_field, widget) in self.open_fields.items()}}

	def secrets(self, stored: Destination) -> dict[str, Any]:
		typed = {key: _value(widget) for key, (_field, widget) in self.secret_fields.items()}
		given = {key: text for key, text in typed.items() if text != ""}
		if given == {}:
			return {}
		return {self.mode: given}


def _note(parent: QWidget, name: str, text: str) -> QLabel:
	note = QLabel(text, parent)
	note.setObjectName(name)
	note.setWordWrap(True)
	return note

"""Ce qui filtre les sonores sans être dans une cellule (https://github.com/dascritch/machincast/issues/827) : leurs
diffusions, leur date de création, et ce qu'ajoutent les plugins, comme une étiquette.

L'entonnoir d'un tableau qui montre des sonores (machincast.interface.table_filters) propose chaque critère, que règle une
fenêtre, d'une phrase : « Seulement les sonores diffusés plus de 50 fois ».
"""

import logging
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import timedelta

from PySide6.QtCore import QDate, QObject, Qt
from PySide6.QtWidgets import (
	QComboBox,
	QDateEdit,
	QDialog,
	QDialogButtonBox,
	QHBoxLayout,
	QLabel,
	QSpinBox,
	QVBoxLayout,
	QWidget,
)

from machincast.clock import Clock, SystemClock
from machincast.i18n import _, pgettext
from machincast.interface.filters import Filter, Operator
from machincast.interface.inherited import inherited
from machincast.interface.plugin_questions import AskPlugins

log = logging.getLogger(__name__)

POINT = "interface.sound_criteria"
"""Le point des critères des plugins (machincast.plugins.points.CORE)."""
CLOCK: Clock = SystemClock()
"""Celle du jour proposé."""
AGO = timedelta(days=30)
"""Le jour proposé : un mois plus tôt."""
MOST = 1_000_000
PROPOSED = 50
"""Les diffusions proposées."""

type Value = tuple[str, str]
"""La valeur du filtre, et son texte s'il n'est pas le sien (Filter.label)."""
type Field = tuple[QWidget, Callable[[], Value]]
"""Le champ où se règle un critère, et de quoi le lire."""


@dataclass(frozen=True)
class Criterion:
	"""Un critère se règle d'une phrase : « Seulement » ou « Cacher », before, la comparaison, le champ, after."""

	column: str
	"""La colonne de ses filtres (machincast.interface.filter_words)."""
	entry: str
	"""Son entrée dans l'entonnoir : « Nombre de diffusions… »."""
	title: str
	before: str
	operators: Mapping[str, Operator]
	"""Les comparaisons, par leur texte ; une seule ne se choisit pas."""
	field: Callable[[], Field]
	after: str = ""


def _number() -> Field:
	field = QSpinBox()
	field.setMaximum(MOST)
	field.setValue(PROPOSED)
	return field, lambda: (str(field.value()), "")


def _day() -> Field:
	day = (CLOCK.now() - AGO).date()
	field = QDateEdit(QDate(day.year, day.month, day.day))
	field.setDisplayFormat("yyyy-MM-dd")
	field.setCalendarPopup(True)
	return field, lambda: (field.date().toString(Qt.DateFormat.ISODate), "")


PLAYS = Criterion(
	"plays",
	_("Number of plays…"),
	_("Filter by number of plays"),
	_("the sounds played"),
	{_("more than"): Operator.MORE, _("fewer than"): Operator.LESS},
	_number,
	_("times"),
)
CREATED = Criterion(
	"created",
	_("Creation date…"),
	_("Filter by creation date"),
	_("the sounds created"),
	{pgettext("day", "after"): Operator.MORE, pgettext("day", "before"): Operator.LESS},
	_day,
)


class PluginCriteria(QObject):
	"""Les critères des plugins, que tout tableau trouve en remontant ses parents, comme les formats d'export
	(machincast.interface.table_formats)."""

	def __init__(self, ask_plugins: AskPlugins, parent: QWidget) -> None:
		super().__init__(parent)
		self.ask_plugins = ask_plugins

	def offered(self) -> list[Criterion]:
		"""Une réponse d'un autre type est consignée, et laissée."""
		answers = self.ask_plugins(POINT, {})
		for plugin, answer in answers:
			if not isinstance(answer, Criterion):
				log.warning(_("plugin “{plugin}”: a criterion on the sounds is expected").format(plugin=plugin))
		return [answer for _plugin, answer in answers if isinstance(answer, Criterion)]


def offered(widget: QWidget) -> list[Criterion]:
	"""Les critères de l'entonnoir de ce tableau : ceux des plugins, puis ceux du cœur."""
	added = inherited(widget, PluginCriteria)
	if added is None:
		return [PLAYS, CREATED]
	return [*added.offered(), PLAYS, CREATED]


def _choice(texts: Mapping[str, object]) -> QComboBox:
	choice = QComboBox()
	for text, value in texts.items():
		choice.addItem(text, value)
	return choice


class CriterionDialog(QDialog):
	def __init__(self, criterion: Criterion, parent: QWidget) -> None:
		super().__init__(parent)
		self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
		self.setWindowTitle(criterion.title)
		self.criterion = criterion
		self.keeps = _choice({_("Only"): True, _("Hide"): False})
		self.keeps.setAccessibleName(_("Only or hide"))
		self.operator = _choice(criterion.operators)
		self.operator.setAccessibleName(_("Comparison"))
		self.field, self.read = criterion.field()
		self.field.setAccessibleName(criterion.title)
		sentence = QHBoxLayout()
		for widget in (self.keeps, QLabel(criterion.before), self.operator, self.field, QLabel(criterion.after)):
			sentence.addWidget(widget)
		sentence.addStretch()
		self.operator.setVisible(len(criterion.operators) > 1)
		buttons = QDialogButtonBox()
		buttons.addButton(_("Add the filter"), QDialogButtonBox.ButtonRole.AcceptRole)
		buttons.addButton(_("Cancel this filter"), QDialogButtonBox.ButtonRole.RejectRole)
		buttons.accepted.connect(self.accept)
		buttons.rejected.connect(self.reject)
		arrangement = QVBoxLayout(self)
		arrangement.addLayout(sentence)
		arrangement.addWidget(buttons)
		self.field.setFocus()

	def chosen(self) -> Filter:
		value, label = self.read()
		return Filter(self.criterion.column, value, self.keeps.currentData(), self.operator.currentData(), label)

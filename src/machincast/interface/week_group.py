"""Le groupe « Grille » des paramètres du service, page « Préférences locales » : le premier jour de la semaine
(https://github.com/dascritch/machincast/issues/762) et le début d'un jour du calendrier
(https://github.com/dascritch/machincast/issues/787).

Les réglages first_day et day_start de la section [grid] de machincast.toml (machincast.shared.week) :
- le premier jour de la semaine, celui de la locale du poste, le lundi ou le dimanche. Il vaut pour tous les binaires :
  l'interface le prend aussitôt, Machin player et Machin webserver à leur prochain démarrage ;
- l'heure où commence un jour du calendrier affiché, minuit, 2 h, 4 h ou 6 h, dans l'interface, aussitôt, et dans la
  page /calendar de l'intranet, au prochain démarrage de Machin webserver. Un réglage d'affichage seulement : les
  émissions gardent leurs jours et leurs heures.
"""

from PySide6.QtWidgets import QComboBox, QFormLayout, QGroupBox, QLabel, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.shared import week
from machincast.shared.grid import DAY_NAMES

EXPLANATION = _(
	"The calendars, the cards of the events, the intranet and the documents the plugins publish show the weeks from"
	" this day. Machin player and Machin webserver take it at their next start."
)
DAY_START_EXPLANATION = _(
	"A day of the calendar, in the interface and on the intranet, runs from this hour to the same hour the next day: a"
	" night of programming reads in one piece, with the evening before it. Only the display changes: a show set on"
	" Monday at 2:00 still starts on Monday at 2:00, drawn in Sunday's column when a day starts at 4:00. Machin"
	" webserver takes it at its next start."
)


def choices() -> list[tuple[str, str]]:
	"""Les valeurs de first_day, et leur texte : celle du système dit le jour qu'elle donne sur ce poste."""
	return [
		(week.SYSTEM, _("That of the system ({day})").format(day=DAY_NAMES[week.system_first()])),
		(week.MONDAY, DAY_NAMES[week.WEEKDAYS[week.MONDAY]]),
		(week.SUNDAY, DAY_NAMES[week.WEEKDAYS[week.SUNDAY]]),
	]


def hour_text(hour: int) -> str:
	"""« 04:00 », et « 00:00 (minuit) » pour 0 h : un choix du début d'un jour."""
	if hour == 0:
		return _("00:00 (midnight)")
	return f"{hour:02d}:00"


class WeekGroup(QGroupBox):
	def __init__(self, first_day: str, day_start: int = 0, parent: QWidget | None = None) -> None:
		super().__init__(_("Grid"), parent)
		self.setObjectName("week_group")
		self.first_day = QComboBox(self)
		self.first_day.setObjectName("first_day")
		for value, text in choices():
			self.first_day.addItem(text, value)
		self.first_day.setCurrentIndex(max(self.first_day.findData(first_day), 0))
		self.day_start = QComboBox(self)
		self.day_start.setObjectName("day_start")
		for hour in week.DAY_STARTS:
			self.day_start.addItem(hour_text(hour), hour)
		self.day_start.setCurrentIndex(max(self.day_start.findData(day_start), 0))
		form = QFormLayout()
		form.addRow(_("First day of the week"), self.first_day)
		explanation = QLabel(EXPLANATION, self)
		explanation.setObjectName("week_explanation")
		explanation.setWordWrap(True)
		day_form = QFormLayout()
		day_form.addRow(_("Start of a day"), self.day_start)
		day_explanation = QLabel(DAY_START_EXPLANATION, self)
		day_explanation.setObjectName("day_start_explanation")
		day_explanation.setWordWrap(True)
		layout = QVBoxLayout(self)
		layout.addLayout(form)
		layout.addWidget(explanation)
		layout.addLayout(day_form)
		layout.addWidget(day_explanation)

	def chosen(self) -> str:
		"""La valeur de first_day choisie."""
		return str(self.first_day.currentData())

	def chosen_day_start(self) -> int:
		"""La valeur de day_start choisie."""
		return int(self.day_start.currentData())

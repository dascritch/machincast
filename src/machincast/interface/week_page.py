"""La page « Grille » des paramètres du service : le premier jour de la semaine
(https://github.com/dascritch/machincast/issues/762).

Le réglage first_day de la section [grid] de machincast.toml (machincast.shared.week) : celui de la locale du poste, le
lundi ou le dimanche. Il vaut pour tous les binaires : l'interface le prend aussitôt, Machin player et Machin webserver
à leur prochain démarrage.
"""

from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QVBoxLayout, QWidget

from machincast.i18n import _
from machincast.shared import week
from machincast.shared.grid import DAY_NAMES

EXPLANATION = _(
	"The calendars, the cards of the events, the intranet and the documents the plugins publish show the weeks from"
	" this day. Machin player and Machin webserver take it at their next start."
)


def choices() -> list[tuple[str, str]]:
	"""Les valeurs de first_day, et leur texte : celle du système dit le jour qu'elle donne sur ce poste."""
	return [
		(week.SYSTEM, _("That of the system ({day})").format(day=DAY_NAMES[week.system_first()])),
		(week.MONDAY, DAY_NAMES[week.WEEKDAYS[week.MONDAY]]),
		(week.SUNDAY, DAY_NAMES[week.WEEKDAYS[week.SUNDAY]]),
	]


class WeekPage(QWidget):
	def __init__(self, first_day: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("week_page")
		self.first_day = QComboBox(self)
		self.first_day.setObjectName("first_day")
		for value, text in choices():
			self.first_day.addItem(text, value)
		self.first_day.setCurrentIndex(max(self.first_day.findData(first_day), 0))
		form = QFormLayout()
		form.addRow(_("First day of the week"), self.first_day)
		explanation = QLabel(EXPLANATION, self)
		explanation.setObjectName("week_explanation")
		explanation.setWordWrap(True)
		layout = QVBoxLayout(self)
		layout.addLayout(form)
		layout.addWidget(explanation)
		layout.addStretch()

	def chosen(self) -> str:
		"""La valeur de first_day choisie."""
		return str(self.first_day.currentData())

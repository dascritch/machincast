"""La page « Langue » des paramètres du service (https://github.com/dascritch/machincast/issues/855).

Le réglage language de la section [service] de machincast.toml : la langue de Machin player et de Machin webserver,
leurs journaux, leurs messages et le nom de leur flux dans PipeWire. Celle du poste, ou l'anglais ou le français ;
l'interface garde la langue de la session de l'utilisateur. Les services la prennent à leur prochain démarrage.
"""

from PySide6.QtWidgets import QComboBox, QFormLayout, QLabel, QVBoxLayout, QWidget

from machincast.configuration import SYSTEM_LANGUAGE
from machincast.i18n import _

EXPLANATION = _(
	"The language of Machin player and Machin webserver: their logs, their messages and the names they give to their"
	" streams in PipeWire. The interface keeps the language of your session. The services take it at their next start."
)

NAMES = {"en": "English", "fr": "Français"}
"""Chaque langue, dans la sienne : celui qui s'est trompé de langue doit pouvoir la retrouver."""


def choices() -> list[tuple[str, str]]:
	"""Les valeurs de service.language, et leur texte."""
	offered = [(SYSTEM_LANGUAGE, _("That of the system"))]
	for code, name in NAMES.items():
		offered.append((code, name))
	return offered


class LanguagePage(QWidget):
	def __init__(self, language: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setObjectName("language_page")
		self.language = QComboBox(self)
		self.language.setObjectName("service_language")
		for value, text in choices():
			self.language.addItem(text, value)
		self.language.setCurrentIndex(max(self.language.findData(language), 0))
		form = QFormLayout()
		form.addRow(_("Language of the services"), self.language)
		explanation = QLabel(EXPLANATION, self)
		explanation.setObjectName("language_explanation")
		explanation.setWordWrap(True)
		layout = QVBoxLayout(self)
		layout.addLayout(form)
		layout.addWidget(explanation)
		layout.addStretch()

	def chosen(self) -> str:
		"""La valeur de service.language choisie."""
		return str(self.language.currentData())

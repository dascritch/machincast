"""L'assistant de Machin prepare (https://github.com/dascritch/machincast/issues/372) : la langue des services, le nom de la radio, puis le scénario d'usage.

Trois pages, dans cet ordre. Le scénario présélectionne des plugins, que sa page liste ; les pages suivantes
(banques, plugins en plus, sorties son) viennent avec les scénarios qui les demandent. « Sauter l'installation »
n'écrit rien.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QComboBox,
	QFormLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QListWidgetItem,
	QVBoxLayout,
	QWidget,
	QWizard,
	QWizardPage,
)

from machincast.i18n import _
from machincast.interface.language_page import choices as language_choices
from machincast.prepare.choices import Choices
from machincast.prepare.scenarios import SCENARIOS, Scenario


class LanguagePage(QWizardPage):
	def __init__(self, language: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Language of the installation"))
		self.language = QComboBox(self)
		self.language.setObjectName("language")
		for value, text in language_choices():
			self.language.addItem(text, value)
		self.language.setCurrentIndex(max(self.language.findData(language), 0))
		form = QFormLayout(self)
		form.addRow(_("Language of the services"), self.language)


class NamePage(QWizardPage):
	def __init__(self, name: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Name of the radio"))
		self.name = QLineEdit(name, self)
		self.name.setObjectName("radio_name")
		self.registerField("radio_name*", self.name)
		form = QFormLayout(self)
		form.addRow(_("Default name of the radio"), self.name)


class ScenarioPage(QWizardPage):
	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Use case"))
		self.scenarios = QListWidget(self)
		self.scenarios.setObjectName("scenarios")
		for scenario in SCENARIOS:
			item = QListWidgetItem(_(scenario.name))
			item.setData(Qt.ItemDataRole.UserRole, scenario.key)
			self.scenarios.addItem(item)
		self.description = QLabel(self)
		self.description.setObjectName("scenario_description")
		self.description.setWordWrap(True)
		layout = QVBoxLayout(self)
		layout.addWidget(self.scenarios)
		layout.addWidget(self.description)
		self.scenarios.currentRowChanged.connect(self._describe)
		self.scenarios.setCurrentRow(1)

	def scenario(self) -> Scenario:
		return SCENARIOS[self.scenarios.currentRow()]

	def _describe(self, row: int) -> None:
		scenario = SCENARIOS[row]
		text = _(scenario.description)
		if scenario.plugins:
			text += "\n\n" + _("Preselected plugins: {list}").format(list=", ".join(scenario.plugins))
		self.description.setText(text)


class PrepareWizard(QWizard):
	"""L'assistant ; choices rend ce que l'installateur a choisi, une fois l'assistant achevé."""

	def __init__(self, language: str, name: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setWindowTitle(_("Machin prepare"))
		self.setObjectName("prepare")
		self.language_page = LanguagePage(language)
		self.name_page = NamePage(name)
		self.scenario_page = ScenarioPage()
		for page in (self.language_page, self.name_page, self.scenario_page):
			self.addPage(page)

	def choices(self) -> Choices:
		return Choices(
			str(self.language_page.language.currentData()),
			self.name_page.name.text().strip(),
			self.scenario_page.scenario(),
		)

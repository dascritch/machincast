"""L'assistant de Machin prepare (https://github.com/dascritch/machincast/issues/372) : la langue des services, le nom de la radio, puis le scénario d'usage.

Trois pages, dans cet ordre, et une quatrième, celle du répertoire de chaque banque, pour les scénarios qui en créent. Le
scénario présélectionne des plugins, que sa page liste ; les pages suivantes (banques, plugins en plus, sorties son)
viennent avec les scénarios qui les demandent. « Sauter l'installation » n'écrit rien.
"""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QCheckBox,
	QComboBox,
	QFileDialog,
	QFormLayout,
	QHBoxLayout,
	QLabel,
	QLineEdit,
	QListWidget,
	QListWidgetItem,
	QPushButton,
	QVBoxLayout,
	QWidget,
	QWizard,
	QWizardPage,
)

from machincast.access import personal_home, welcome
from machincast.i18n import _
from machincast.interface.language_page import choices as language_choices
from machincast.prepare.choices import Choices
from machincast.prepare.scenarios import OPTIONS, SCENARIOS, STATION_ID, Scenario

PAGE_OPTIONS = 3
PAGE_FEEDS = 4
PAGE_DIRECTORIES = 5
"""Les numéros des pages des options, des feeds et des répertoires : l'assistant ne montre que celles dont le scénario
a besoin, dans cet ordre, après la page du scénario."""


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
		self.name.textChanged.connect(self.completeChanged)
		form = QFormLayout(self)
		form.addRow(_("Default name of the radio"), self.name)

	def isComplete(self) -> bool:
		"""Un champ obligatoire de Qt reste incomplet tant qu'il garde sa valeur initiale : un nom déjà dans la
		configuration devrait être retapé. Ici, un nom non vide suffit."""
		return self.name.text().strip() != ""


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


class OptionsPage(QWizardPage):
	"""Les questions du scénario, une case à cocher chacune ; seules celles du scénario choisi se montrent."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Options of the use case"))
		self.shown: tuple[str, ...] = ()
		layout = QVBoxLayout(self)
		self.boxes = {key: QCheckBox(_(text), self) for key, text in OPTIONS.items()}
		for box in self.boxes.values():
			layout.addWidget(box)

	def initializePage(self) -> None:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		self.shown = wizard.scenario_page.scenario().options
		for key, box in self.boxes.items():
			box.setVisible(key in self.shown)
			box.setChecked(key == STATION_ID)

	def chosen(self) -> tuple[str, ...]:
		return tuple(key for key in self.shown if self.boxes[key].isChecked())


class FeedsPage(QWizardPage):
	"""L'adresse de chaque feed du scénario : elle doit en avoir une, avec son protocole."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Address of each feed"))
		self.fields: list[QLineEdit] = []
		self.form = QFormLayout(self)

	def initializePage(self) -> None:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		while self.form.rowCount():
			self.form.removeRow(0)
		self.fields = []
		for feed in wizard.scenario_page.scenario().feeds():
			field = QLineEdit(self)
			field.setPlaceholderText("https://")
			field.textChanged.connect(self.completeChanged)
			self.form.addRow(_(feed.name), field)
			self.fields.append(field)

	def isComplete(self) -> bool:
		return all("://" in field.text() for field in self.fields)

	def addresses(self) -> tuple[str, ...]:
		return tuple(field.text().strip() for field in self.fields)


class DirectoryPage(QWizardPage):
	"""Le répertoire de chaque banque du scénario : chacun doit exister. Les lignes se refont à chaque arrivée sur la
	page, d'après le scénario choisi."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Directory of the sounds of each bank"))
		self.fields: list[QLineEdit] = []
		self.names: list[str] = []
		self.form = QFormLayout()
		self.warning = QLabel(self)
		self.warning.setObjectName("personal_warning")
		self.warning.setWordWrap(True)
		layout = QVBoxLayout(self)
		layout.addLayout(self.form)
		layout.addWidget(self.warning)

	def initializePage(self) -> None:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		while self.form.rowCount():
			self.form.removeRow(0)
		self.names = [_(bank.name) for bank in wizard.scenario_page.scenario().asked(wizard.options_page.chosen())]
		self.fields = [self._row(name) for name in self.names]
		self._warn()

	def _row(self, bank: str) -> QLineEdit:
		field = QLineEdit(self)
		field.textChanged.connect(self.completeChanged)
		field.textChanged.connect(self._warn)
		browse = QPushButton(_("Browse…"), self)
		browse.clicked.connect(lambda: self._browse(field))
		row = QHBoxLayout()
		row.addWidget(field)
		row.addWidget(browse)
		self.form.addRow(bank, row)
		return field

	def isComplete(self) -> bool:
		return all(Path(field.text().strip()).is_dir() for field in self.fields)

	def _warn(self) -> None:
		"""Le service de diffusion ne lit jamais un répertoire personnel : ceux des banques qui y sont se signalent, avec
		où les mettre ; le déplacement n'est pas celui de Machin prepare, qui ne déplace aucun sonore, mais celui de
		install.sh --service, avec l'accord de l'administrateur (machincast.personal)."""
		inside = [
			name
			for name, field in zip(self.names, self.fields, strict=True)
			if (field.text().strip()) and (personal_home(Path(field.text().strip())) is not None)
		]
		text = ""
		if inside:
			text = _(
				"The broadcast service never reads a personal directory: the sounds of {banks} would not be played on"
				" air. Move these directories elsewhere, for example in {welcome}, or let ./install.sh --service move"
				" them there, with your agreement."
			).format(banks=", ".join(inside), welcome=welcome())
		self.warning.setText(text)

	def directories(self) -> tuple[str, ...]:
		return tuple(field.text().strip() for field in self.fields)

	def _browse(self, field: QLineEdit) -> None:
		chosen = QFileDialog.getExistingDirectory(self, _("Directory of the sounds"), field.text())
		field.setText((chosen) or (field.text()))


class PrepareWizard(QWizard):
	"""L'assistant ; choices rend ce que l'installateur a choisi, une fois l'assistant achevé."""

	def __init__(self, language: str, name: str, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setWindowTitle(_("Machin prepare"))
		self.setObjectName("prepare")
		self.resize(640, 400)
		self.language_page = LanguagePage(language)
		self.name_page = NamePage(name)
		self.scenario_page = ScenarioPage()
		self.options_page = OptionsPage()
		self.feeds_page = FeedsPage()
		self.directory_page = DirectoryPage()
		pages = (
			self.language_page,
			self.name_page,
			self.scenario_page,
			self.options_page,
			self.feeds_page,
			self.directory_page,
		)
		for number, page in enumerate(pages):
			self.setPage(number, page)

	def nextId(self) -> int:
		"""Après la page du scénario : la première des pages dont le scénario a besoin, après la page en cours."""
		if self.currentId() < PAGE_OPTIONS - 1:
			return self.currentId() + 1
		scenario = self.scenario_page.scenario()
		needed = {
			PAGE_OPTIONS: bool(scenario.options),
			PAGE_FEEDS: bool(scenario.feeds()),
			PAGE_DIRECTORIES: bool(scenario.banks),
		}
		return next((page for page, wanted in needed.items() if (wanted) and (page > self.currentId())), -1)

	def choices(self) -> Choices:
		return Choices(
			str(self.language_page.language.currentData()),
			self.name_page.name.text().strip(),
			self.scenario_page.scenario(),
			self.directory_page.directories(),
			self.options_page.chosen(),
			self.feeds_page.addresses(),
		)

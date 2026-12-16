"""L'assistant de Machin prepare (https://github.com/dascritch/machincast/issues/372) : la langue des services, le nom de la radio, puis le scénario d'usage.

Trois pages, dans cet ordre, et une quatrième, celle du répertoire de chaque banque, pour les scénarios qui en créent. Le
scénario présélectionne des plugins, que sa page liste ; les pages suivantes (banques, plugins en plus, sorties son)
viennent avec les scénarios qui les demandent. « Sauter l'installation » n'écrit rien.
"""

from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
	QButtonGroup,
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
	QRadioButton,
	QTreeWidget,
	QTreeWidgetItem,
	QVBoxLayout,
	QWidget,
	QWizard,
	QWizardPage,
)

from machincast import plugins
from machincast.access import personal_home, welcome
from machincast.configuration import DUMMY, AudioOutput
from machincast.i18n import _
from machincast.interface.language_page import choices as language_choices
from machincast.interface.sound_cards import SoundCards
from machincast.prepare.choices import Choices, selected
from machincast.prepare.recovery import Gap, Outcome, RecoveryError, Resumption
from machincast.prepare.scenarios import OPTIONS, RECOVERED, SCENARIOS, SKIP, STATION_ID, Scenario
from machincast.service import ABSENT, ServiceState

PAGE_OPTIONS = 3
PAGE_FEEDS = 4
PAGE_DIRECTORIES = 5
PAGE_PLUGINS = 6
PAGE_SOUNDS = 7
"""Les numéros des pages des options, des feeds, des répertoires, des plugins en plus et des sorties son : l'assistant
ne montre que celles dont le scénario a besoin, dans cet ordre, après la page du scénario."""
PAGE_RESUME = 8
PAGE_RECAP = 9
PAGE_GAPS = 10
"""Les pages de la reprise d'activité, après la langue : les fichiers à reprendre, le bilan de la reprise et les
répertoires de banques qui manquent."""


@dataclass(frozen=True)
class PluginInfo:
	"""Un plugin que l'installateur peut activer : son nom, son titre, et s'il fait quelque chose de l'antenne sans
	carte son (la sortie virtuelle)."""

	name: str
	title: str
	virtual_output: bool = False


@dataclass(frozen=True)
class Setup:
	"""Ce que l'assistant lit de l'installation : les plugins que l'on peut activer, déjà activés ou non, la sortie audio
	et les cartes son du fichier de configuration, et l'état du service de diffusion."""

	plugins: tuple[PluginInfo, ...] = ()
	enabled: tuple[str, ...] = ()
	output: AudioOutput = "alsa"
	on_air: str | None = None
	preview: str | None = DUMMY
	service: ServiceState = ABSENT
	resumption: Resumption | None = None
	"""La reprise d'activité, proposée seulement sur une installation neuve."""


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


class PluginsPage(QWizardPage):
	"""Les plugins que le scénario ne présélectionne pas, ni déjà activés : une case chacun, décochée."""

	def __init__(self, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Other plugins"))
		self.boxes: dict[str, QCheckBox] = {}
		self.layout_ = QVBoxLayout(self)

	def offer(self, offered: tuple[PluginInfo, ...]) -> None:
		"""Les plugins proposés : une case de chacun, une fois pour toutes."""
		for plugin in offered:
			box = QCheckBox(f"{plugin.title}", self)
			box.setObjectName(plugin.name)
			self.boxes[plugin.name] = box
			self.layout_.addWidget(box)

	def initializePage(self) -> None:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		offered = {plugin.name for plugin in wizard.offered()}
		for name, box in self.boxes.items():
			box.setVisible(name in offered)
			box.setChecked(box.isChecked() and (name in offered))

	def chosen(self) -> tuple[str, ...]:
		return tuple(name for name, box in self.boxes.items() if box.isChecked())


class SoundsPage(QWizardPage):
	"""Les sorties son : le type de sortie, et les cartes de l'antenne et de la pré-écoute, avec leur essai."""

	def __init__(self, setup: Setup, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setTitle(_("Sound outputs"))
		self.setup = setup
		self.cards: SoundCards | None = None
		self.layout_ = QVBoxLayout(self)

	def initializePage(self) -> None:
		"""Les cartes se refont à chaque arrivée : les plugins du scénario peuvent permettre l'antenne virtuelle."""
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		if self.cards is not None:
			self.cards.halt()
			self.cards.deleteLater()
		plugins.active().virtual_outputs[:] = wizard.virtual_outputs()
		setup = self.setup
		self.cards = SoundCards(setup.output, setup.on_air, setup.preview, setup.service, self)
		self.cards.changed.connect(self.completeChanged)
		self.layout_.addWidget(self.cards)

	def isComplete(self) -> bool:
		return (self.cards is None) or (self.cards.valid())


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


class ResumePage(QWizardPage):
	"""Le fichier de configuration et la sauvegarde de la base d'une installation à reprendre ; les deux vides, l'installation
	se fait à neuf. La reprise se fait en quittant la page : en cas d'échec, l'erreur s'affiche et l'on reste."""

	def __init__(self, resumption: Resumption, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.resumption = resumption
		self.setTitle(_("Resume a previous installation"))
		self.setSubTitle(_("Leave both empty to start a new installation."))
		self.parameters = QLineEdit(self)
		self.dump = QLineEdit(self)
		self.error = QLabel(self)
		self.error.setObjectName("resume_error")
		self.error.setWordWrap(True)
		form = QFormLayout()
		form.addRow(_("Configuration file (machincast.toml)"), self._row(self.parameters))
		form.addRow(_("Backup of the database (.dump)"), self._row(self.dump))
		layout = QVBoxLayout(self)
		layout.addLayout(form)
		layout.addWidget(self.error)

	def _row(self, field: QLineEdit) -> QHBoxLayout:
		field.textChanged.connect(self.completeChanged)
		browse = QPushButton(_("Browse…"), self)
		browse.clicked.connect(lambda: self._browse(field))
		row = QHBoxLayout()
		row.addWidget(field)
		row.addWidget(browse)
		return row

	def _browse(self, field: QLineEdit) -> None:
		chosen, _filter = QFileDialog.getOpenFileName(self, _("File to resume"), field.text())
		field.setText((chosen) or (field.text()))

	def wanted(self) -> bool:
		return bool(self.parameters.text().strip() or self.dump.text().strip())

	def isComplete(self) -> bool:
		files = (self.parameters.text().strip(), self.dump.text().strip())
		return (not self.wanted()) or all(Path(file).is_file() for file in files)

	def validatePage(self) -> bool:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		wizard.outcome = None
		if not self.wanted():
			return True
		try:
			wizard.outcome = self.resumption.run(Path(self.parameters.text().strip()), Path(self.dump.text().strip()))
		except RecoveryError as error:
			self.error.setText(str(error))
			return False
		self.error.setText("")
		wizard.setup = replace(
			wizard.setup,
			enabled=wizard.outcome.configuration.plugins.enabled,
			output=wizard.outcome.configuration.audio.output,
			on_air=wizard.outcome.configuration.audio.device,
			preview=wizard.outcome.configuration.audio.preview,
		)
		wizard.plugins_page.offer(wizard.setup.plugins)
		return True


CONTINUE = "continue"
RETRY = "retry"
BLANK = "blank"
INTERRUPT = "interrupt"


class RecapPage(QWizardPage):
	"""Ce que la reprise a installé, et quatre suites : continuer, reprendre d'une autre sauvegarde, repartir d'un cas
	d'usage vierge, ou interrompre l'installation."""

	def __init__(self, resumption: Resumption, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.resumption = resumption
		self.setTitle(_("What has been resumed"))
		self.summary = QLabel(self)
		self.summary.setObjectName("recap")
		self.summary.setWordWrap(True)
		self.tree = QTreeWidget(self)
		self.tree.setHeaderHidden(True)
		layout = QVBoxLayout(self)
		layout.addWidget(self.summary)
		layout.addWidget(self.tree)
		self.options: dict[str, QRadioButton] = {}
		group = QButtonGroup(self)
		for key, text in (
			(CONTINUE, _("Continue with this installation")),
			(RETRY, _("Try again with another backup")),
			(BLANK, _("Start again with a blank use case")),
			(INTERRUPT, _("Interrupt the installation")),
		):
			button = QRadioButton(text, self)
			group.addButton(button)
			layout.addWidget(button)
			self.options[key] = button
		self.options[CONTINUE].setChecked(True)

	def initializePage(self) -> None:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		assert wizard.outcome is not None
		recap = wizard.outcome.recap
		lines = [_("Radio name: {name}").format(name=recap.radio_name)]
		if recap.password_lost:
			lines.append(
				_("The passwords could not be recovered: the key of the configuration file does not open them.")
			)
		self.summary.setText("\n".join(lines))
		self.tree.clear()
		events = QTreeWidgetItem(self.tree, [_("Recurring events: {count}").format(count=len(recap.events))])
		for name in recap.events:
			QTreeWidgetItem(events, [name])
		banks = QTreeWidgetItem(self.tree, [_("Banks: {count}").format(count=len(recap.banks))])
		for name, sounds in recap.banks:
			QTreeWidgetItem(banks, [_("{name}: {sounds} usable sounds").format(name=name, sounds=sounds)])

	def chosen(self) -> str:
		return next(key for key, button in self.options.items() if button.isChecked())

	def validatePage(self) -> bool:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		chosen = self.chosen()
		if chosen == INTERRUPT:
			wizard.reject()
			return False
		if chosen in (RETRY, BLANK):
			wizard.outcome = None
		if chosen == BLANK:
			self.resumption.start_over()
		return True


class GapsPage(QWizardPage):
	"""Les répertoires des banques qui manquent sur le disque, ou sans certains de leurs sonores ; chacun peut être
	donné à une autre place, que la base retient : jamais un fichier n'est touché. La page ne bloque pas."""

	def __init__(self, resumption: Resumption, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.resumption = resumption
		self.setTitle(_("Directories of the banks not found"))
		self.gaps: tuple[Gap, ...] = ()
		self.fields: list[QLineEdit] = []
		self.form = QFormLayout()
		layout = QVBoxLayout(self)
		layout.addLayout(self.form)

	def initializePage(self) -> None:
		wizard = self.wizard()
		assert isinstance(wizard, PrepareWizard)
		assert wizard.outcome is not None
		self.gaps = wizard.outcome.gaps
		while self.form.rowCount():
			self.form.removeRow(0)
		self.fields = [self._row(gap) for gap in self.gaps]

	def _row(self, gap: Gap) -> QLineEdit:
		field = QLineEdit(gap.directory, self)
		browse = QPushButton(_("Browse…"), self)
		browse.clicked.connect(lambda: self._browse(field))
		row = QHBoxLayout()
		row.addWidget(field)
		row.addWidget(browse)
		if gap.absent:
			text = _("{bank}: directory not found, {missing} sounds").format(bank=gap.bank, missing=gap.missing)
		else:
			text = _("{bank}: {missing} sounds not found").format(bank=gap.bank, missing=gap.missing)
		self.form.addRow(text, row)
		return field

	def _browse(self, field: QLineEdit) -> None:
		chosen = QFileDialog.getExistingDirectory(self, _("Directory of the sounds"), field.text())
		field.setText((chosen) or (field.text()))

	def validatePage(self) -> bool:
		for gap, field in zip(self.gaps, self.fields, strict=True):
			new = field.text().strip()
			if (new) and (new != gap.directory):
				self.resumption.relocate(gap.directory, new)
		return True


class PrepareWizard(QWizard):
	"""L'assistant ; choices rend ce que l'installateur a choisi, une fois l'assistant achevé."""

	def __init__(self, language: str, name: str, setup: Setup | None = None, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.setup = setup or Setup()
		self.outcome: Outcome | None = None
		self.setWindowTitle(_("Machin prepare"))
		self.setObjectName("prepare")
		self.resize(640, 400)
		self.language_page = LanguagePage(language)
		self.name_page = NamePage(name)
		self.scenario_page = ScenarioPage()
		self.options_page = OptionsPage()
		self.feeds_page = FeedsPage()
		self.directory_page = DirectoryPage()
		self.plugins_page = PluginsPage()
		self.plugins_page.offer(self.setup.plugins)
		self.sounds_page = SoundsPage(self.setup)
		pages = (
			self.language_page,
			self.name_page,
			self.scenario_page,
			self.options_page,
			self.feeds_page,
			self.directory_page,
			self.plugins_page,
			self.sounds_page,
		)
		for number, page in enumerate(pages):
			self.setPage(number, page)
		if self.setup.resumption is not None:
			self.setPage(PAGE_RESUME, ResumePage(self.setup.resumption))
			self.setPage(PAGE_RECAP, RecapPage(self.setup.resumption))
			self.setPage(PAGE_GAPS, GapsPage(self.setup.resumption))

	def scenario(self) -> Scenario:
		"""Le scénario choisi ; celui de la reprise une fois la base reprise."""
		if self.outcome is not None:
			return RECOVERED
		return self.scenario_page.scenario()

	def nextId(self) -> int:
		"""Après la page du scénario : la première des pages dont le scénario a besoin, après la page en cours. Les pages
		de la reprise se suivent à part."""
		current = self.currentId()
		if (current < PAGE_OPTIONS - 1) or (current >= PAGE_RESUME):
			return self._resumption_next(current)
		return self._after(current)

	def _resumption_next(self, current: int) -> int:
		"""La page qui suit la langue, le nom ou une page de la reprise."""
		following: dict[int, Callable[[], int]] = {
			0: self._after_language,
			1: lambda: 2,
			PAGE_RESUME: self._after_resume,
			PAGE_RECAP: self._after_recap,
			PAGE_GAPS: lambda: self._after(PAGE_DIRECTORIES),
		}
		return following[current]()

	def _after_language(self) -> int:
		if self.setup.resumption is not None:
			return PAGE_RESUME
		return 1

	def _after_resume(self) -> int:
		if self.outcome is not None:
			return PAGE_RECAP
		return 1

	def _after_recap(self) -> int:
		"""Le bilan : ses suites sont la reprise d'une autre sauvegarde, le nom de la radio d'un cas vierge, les
		répertoires manquants ou la suite de l'assistant."""
		if self.outcome is None:
			return self._after_discarded()
		if self.outcome.gaps:
			return PAGE_GAPS
		return self._after(PAGE_DIRECTORIES)

	def _after_discarded(self) -> int:
		if self.recap_page().chosen() == RETRY:
			return PAGE_RESUME
		return 1

	def recap_page(self) -> RecapPage:
		page = self.page(PAGE_RECAP)
		assert isinstance(page, RecapPage)
		return page

	def _after(self, current: int) -> int:
		scenario = self.scenario()
		needed = {
			PAGE_OPTIONS: bool(scenario.options),
			PAGE_FEEDS: bool(scenario.feeds()),
			PAGE_DIRECTORIES: bool(scenario.banks),
			PAGE_PLUGINS: bool(self.offered()),
			PAGE_SOUNDS: True,
		}
		if scenario == SKIP:
			return -1
		return next((page for page, wanted in needed.items() if (wanted) and (page > current)), -1)

	def offered(self) -> tuple[PluginInfo, ...]:
		"""Les plugins à proposer : ni ceux du scénario, ni ceux déjà activés."""
		kept = set(selected(replace(self.choices(), extra_plugins=()))) | set(self.setup.enabled)
		return tuple(plugin for plugin in self.setup.plugins if plugin.name not in kept)

	def virtual_outputs(self) -> list[str]:
		"""Les plugins choisis qui font quelque chose de l'antenne sans carte son."""
		chosen = set(selected(self.choices()))
		return [plugin.name for plugin in self.setup.plugins if (plugin.virtual_output) and (plugin.name in chosen)]

	def choices(self) -> Choices:
		return Choices(
			str(self.language_page.language.currentData()),
			self._radio_name(),
			self.scenario(),
			self.directory_page.directories(),
			self.options_page.chosen(),
			self.feeds_page.addresses(),
			self.plugins_page.chosen(),
			*self._sounds(),
		)

	def _radio_name(self) -> str:
		if self.outcome is not None:
			return self.outcome.recap.radio_name
		return self.name_page.name.text().strip()

	def _sounds(self) -> tuple[str | None, str | None, str | None]:
		"""Le type de sortie et les cartes son choisis ; rien tant que la page des sorties n'a pas été montrée."""
		cards = self.sounds_page.cards
		if cards is None:
			return None, None, None
		return cards.chosen_output(), cards.chosen_on_air(), cards.chosen_preview()

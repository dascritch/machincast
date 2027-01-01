"""Les plugins dans l'interface (https://github.com/dascritch/machincast/issues/587, ticket enfant de
https://github.com/dascritch/machincast/issues/348).

- L'onglet « Plugins » des « Paramètres du service… » (PluginsPage) : un élément dépliable par plugin du répertoire
  des plugins, son nom, sa version et s'il peut être activé ; déplié, sa description, s'il ne peut pas l'être chacune de
  ses raisons (machincast.plugins.availability), déplié d'emblée, puis le lien vers sa documentation et ses
  illustrations (machincast.interface.plugin_presentation) ; une case l'active ou le désactive. La liste s'enregistre dans [plugins] enabled
  du fichier de configuration (machincast.interface.preferences.write), et l'onglet dit qu'il faut relancer la
  diffusion, l'indexation et l'interface : chaque binaire ne charge ses plugins qu'à son démarrage.
- Le menu « Plugins » de la fenêtre principale (fill_menu) : une entrée par plugin activé, qui ouvre sa fenêtre
  (PluginWindow), son nom, sa version, sa description et les réglages qu'il apporte, au point d'extension
  « interface.plugin_window ». À chaque ouverture du menu, un plugin y signale ce qui demande d'agir dans sa fenêtre, au
  point « interface.plugin_notice » : un court texte, après son nom, avec l'icône d'avertissement
  (https://github.com/dascritch/machincast/issues/781).
"""

import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from itertools import chain
from pathlib import Path

import psycopg
from PySide6.QtCore import QObject, QProcess, QProcessEnvironment, Qt, QTimer, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
	QCheckBox,
	QDialog,
	QFrame,
	QHBoxLayout,
	QLabel,
	QMenu,
	QPushButton,
	QScrollArea,
	QStyle,
	QToolButton,
	QVBoxLayout,
	QWidget,
)

from machincast import plugins
from machincast.configuration import Configuration
from machincast.i18n import _
from machincast.interface import scrolling
from machincast.interface.plugin_presentation import PluginPresentation
from machincast.plugins.manifest import Manifest

WINDOW_POINT = "interface.plugin_window"
NOTICE_POINT = "interface.plugin_notice"
"""Ce qu'un plugin signale sur son entrée du menu « Plugins » (https://github.com/dascritch/machincast/issues/781)."""
WINDOW_WIDTH = 70
"""La largeur la plus petite de la fenêtre d'un plugin, en caractères : sa description et ses réglages s'y lisent sans
se tasser (https://github.com/dascritch/machincast/issues/43)."""
AVAILABLE = _("can be enabled")
UNAVAILABLE = _("cannot be enabled")
NOT_AVAILABLE = _("It cannot be enabled:")
ABSENT = _("absent from the directory of the plugins")
RESTART = _(
	"The plugins change at the next start of the broadcast, of the indexing, of the intranet and of the interface: "
	"restart them."
)
NONE_ENABLED = _("No plugin enabled")
NO_SETTINGS = _("This plugin brings no settings here.")
INTERFACE = "Machin_interface"
NOT_LOADED = _("This plugin is not loaded in Machin interface, so its settings are missing:")
OUTDATED = _(
	"Machin player and Machin cast still run with the former settings of the broadcast service, its plugins included: "
	"launch them again."
)
"""La diffusion en cours garde ses réglages (https://github.com/dascritch/machincast/issues/1138)."""
TO_INSTALL = _("Its tables will be created when the settings are validated, after a backup of the database.")
INSTALLING = _("Installation of the plugins: {names}…")
INSTALLED = _("plugin “{name}” installed")
INSTALL_FAILED = _("installation of the plugin “{name}” failed, code {code}: {output}")


@dataclass(frozen=True)
class Offered:
	"""Un plugin, tel que l'onglet le propose."""

	name: str
	label: str
	version: str
	description: str
	reasons: tuple[str, ...]
	"""Pourquoi il ne peut pas être activé ; vide s'il le peut."""
	manifest: Manifest | None = None
	directory: Path | None = None
	to_install: bool = False
	"""Ses tables sont à créer : l'onglet l'installe à sa validation (https://github.com/dascritch/machincast/issues/587)."""
	functions: tuple[str, ...] = ()
	"""Les fonctions du cœur qu'il active (https://github.com/dascritch/machincast/issues/1169)."""


def _executable(manifest: Manifest) -> str:
	"""Le binaire au rôle duquel vérifier ses tables : le premier où il s'accroche."""
	return sorted(manifest.binaries)[0]


def offered(configuration: Configuration) -> list[Offered]:
	"""Les plugins du répertoire, puis ceux de [plugins] enabled qui n'y sont pas, pour qu'ils se désactivent."""
	found_list = plugins.discover(plugins.directory(configuration))
	# Un plugin qui en demande un autre n'est pas gêné par lui : le cocher coche aussi celui qu'il demande
	# (https://github.com/dascritch/machincast/issues/374).
	everything = replace(
		configuration,
		plugins=replace(configuration.plugins, enabled=tuple(found.name for found in found_list)),
	)
	manifests: dict[str, Manifest] = {}
	for found in found_list:
		if found.manifest is not None:
			manifests[found.name] = found.manifest
	offered_list = []
	names = []
	for found in found_list:
		names.append(found.name)
		offered_list.append(_offered(found, manifests, everything))
	for name in configuration.plugins.enabled:
		if name not in names:
			offered_list.append(Offered(name, name, "", "", (ABSENT,)))
	return offered_list


def _offered(found: plugins.Found, manifests: dict[str, Manifest], configuration: Configuration | None) -> Offered:
	"""Le plugin, et ce qui l'empêche d'être activé, sauf sans configuration : pour le menu, qui ne vérifie rien."""
	manifest = found.manifest
	if manifest is None:
		return Offered(found.name, found.name, "", "", (str(found.problem),))
	reasons: list[str] = []
	to_install = False
	if configuration is not None:
		reasons = plugins.availability(found, manifests, configuration, _executable(manifest), installing=True)
		to_install = _to_install(configuration, found)
	return Offered(
		found.name,
		manifest.localised("name"),
		str(manifest.version),
		manifest.localised("description"),
		tuple(reasons),
		manifest,
		found.directory,
		to_install,
		manifest.offers,
	)


def _to_install(configuration: Configuration, found: plugins.Found) -> bool:
	"""Ses tables sont-elles à créer ? Une base qui ne répond pas est déjà dans ses raisons."""
	try:
		return plugins.pending_migrations(configuration, found) != []
	except psycopg.Error:
		return False


class Heading(QLabel):
	"""La ligne d'un plugin, qui le déplie ou le replie d'un clic, comme sa flèche."""

	clicked = Signal()

	def mouseReleaseEvent(self, event: QMouseEvent) -> None:
		if event.button() == Qt.MouseButton.LeftButton:
			self.clicked.emit()
		super().mouseReleaseEvent(event)


class PluginEntry(QFrame):
	"""Un plugin, élément dépliable de l'onglet : sa case, s'il en a une, et sa ligne, « nom version · état », qui le
	déplie ou le replie ; déplié, sa description, ce qui l'empêche d'être activé, une raison par ligne, le lien
	vers sa documentation et ses illustrations (https://github.com/dascritch/machincast/issues/940)."""

	changed = Signal()
	"""Sa case, cochée ou décochée."""

	def __init__(self, plugin: Offered, *, enabled: bool, parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.plugin = plugin
		self.setObjectName(f"plugin-{plugin.name}")
		self.setFrameShape(QFrame.Shape.StyledPanel)
		layout = QVBoxLayout(self)
		heading = QHBoxLayout()
		self.fold = QToolButton(self)
		self.fold.setObjectName("fold")
		self.fold.setAutoRaise(True)
		self.fold.setAccessibleName(plugin.label)
		self.fold.clicked.connect(lambda: self._fold(unfolded=not self.unfolded()))
		heading.addWidget(self.fold)
		# Un plugin activé se décoche toujours ; un autre n'a de case que s'il peut être activé. Il n'est jamais grisé :
		# ses raisons doivent se lire.
		self.box: QCheckBox | None = None
		if (enabled) or (plugin.reasons == ()):
			self.box = QCheckBox(self)
			self.box.setChecked(enabled)
			self.box.setAccessibleName(plugin.label)
			self.box.toggled.connect(lambda _checked: self.changed.emit())
			heading.addWidget(self.box)
		self.heading = Heading(" · ".join(_heading(plugin)), self)
		self.heading.clicked.connect(lambda: self._fold(unfolded=not self.unfolded()))
		heading.addWidget(self.heading, 1)
		layout.addLayout(heading)
		self.details = QWidget(self)
		details = QVBoxLayout(self.details)
		details.setContentsMargins(24, 0, 0, 0)
		self.lines: list[QLabel] = []
		for line in _lines(plugin):
			label = QLabel(line, self.details)
			label.setWordWrap(True)
			label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
			if line == NOT_AVAILABLE:
				font = label.font()
				font.setBold(True)
				label.setFont(font)
			details.addWidget(label)
			self.lines.append(label)
		self.presentation = PluginPresentation(plugin.directory, plugin.label, self.details)
		details.addWidget(self.presentation)
		layout.addWidget(self.details)
		self._unfolded = False
		self._fold(unfolded=plugin.reasons != ())

	def _fold(self, *, unfolded: bool) -> None:
		"""Déplie ou replie : la flèche, vers le bas ou vers la droite, et les lignes du plugin."""
		self._unfolded = unfolded
		self.fold.setArrowType(Qt.ArrowType.RightArrow)
		if unfolded:
			self.fold.setArrowType(Qt.ArrowType.DownArrow)
		self.details.setVisible(unfolded)

	def unfolded(self) -> bool:
		return self._unfolded

	def checked(self) -> bool:
		return (self.box is not None) and (self.box.isChecked())


class PluginsPage(QWidget):
	"""L'onglet « Plugins » : un élément dépliable par plugin (PluginEntry), les uns sous les autres, sans tableau. Un
	plugin qui ne peut pas être activé est déplié d'emblée."""

	def __init__(self, offered_list: Sequence[Offered], enabled: Sequence[str], parent: QWidget | None = None) -> None:
		super().__init__(parent)
		self.offered_list = list(offered_list)
		self.initial = tuple(enabled)
		layout = QVBoxLayout(self)
		scroll = QScrollArea(self)
		scroll.setObjectName("plugins")
		scroll.setWidgetResizable(True)
		scroll.setFrameShape(QFrame.Shape.NoFrame)
		inside = QWidget(scroll)
		entries = QVBoxLayout(inside)
		self.entries: list[PluginEntry] = []
		for plugin in self.offered_list:
			entry = PluginEntry(plugin, enabled=plugin.name in self.initial, parent=inside)
			entry.changed.connect(lambda entry=entry: self._follow(entry))
			entry.changed.connect(self._changed)
			entries.addWidget(entry)
			self.entries.append(entry)
		entries.addStretch(1)
		scroll.setWidget(inside)
		inside.setAutoFillBackground(False)
		scroll.viewport().setAutoFillBackground(False)
		layout.addWidget(scroll)
		self.restart = QLabel(RESTART, self)
		self.restart.setObjectName("restart")
		self.restart.setWordWrap(True)
		layout.addWidget(self.restart)
		self._changed()

	def enabled(self) -> tuple[str, ...]:
		"""Les plugins cochés : ceux qui l'étaient, dans leur ordre, puis les nouveaux, dans celui de l'onglet."""
		checked = []
		for entry in self.entries:
			if entry.checked():
				checked.append(entry.plugin.name)
		kept = []
		for name in self.initial:
			if name in checked:
				kept.append(name)
		for name in checked:
			if name not in kept:
				kept.append(name)
		return tuple(kept)

	def functions(self) -> frozenset[str]:
		"""Les fonctions du cœur que les plugins cochés activent (https://github.com/dascritch/machincast/issues/1169)."""
		return frozenset(chain.from_iterable(entry.plugin.functions for entry in self.entries if entry.checked()))

	def _follow(self, changed: PluginEntry) -> None:
		"""Cocher un plugin coche ceux qu'il demande ; en décocher un décoche ceux qui le demandent
		(https://github.com/dascritch/machincast/issues/374)."""
		targets = _requires(changed.plugin)
		if not changed.checked():
			targets = tuple(
				entry.plugin.name for entry in self.entries if changed.plugin.name in _requires(entry.plugin)
			)
		for entry in self.entries:
			if (entry.box is not None) and (entry.plugin.name in targets):
				entry.box.setChecked(changed.checked())

	def _changed(self) -> None:
		"""L'avertissement de la relance, dès que la liste diffère de celle du fichier."""
		self.restart.setVisible(self.enabled() != self.initial)


def _requires(plugin: Offered) -> tuple[str, ...]:
	"""Les plugins que celui-ci demande."""
	if plugin.manifest is None:
		return ()
	return tuple(plugin.manifest.requires.plugins)


def _heading(plugin: Offered) -> list[str]:
	parts = [plugin.label]
	if plugin.version != "":
		parts = [f"{plugin.label} {plugin.version}"]
	parts.append(_state(plugin))
	return parts


def _lines(plugin: Offered) -> list[str]:
	"""Ce que le plugin déplié dit : sa description, ses tables à créer, ou ses raisons."""
	lines = []
	if plugin.description != "":
		lines.append(plugin.description)
	if (plugin.to_install) and (plugin.reasons == ()):
		lines.append(TO_INSTALL)
	if plugin.reasons != ():
		lines.append(NOT_AVAILABLE)
	for reason in plugin.reasons:
		lines.append(f"• {reason}")
	return lines


def _state(plugin: Offered) -> str:
	if plugin.reasons == ():
		return AVAILABLE
	return UNAVAILABLE


class PluginWindow(QDialog):
	"""La fenêtre d'un plugin activé : son nom, sa version, sa description, et les réglages qu'il apporte. Sans bouton
	« Fermer » : la croix et Échap la ferment, et un plugin qui enregistre la ferme à la fin de son enregistrement
	(https://github.com/dascritch/machincast/issues/959)."""

	def __init__(
		self,
		plugin: Offered,
		parent: QWidget | None = None,
		configuration: Configuration | None = None,
		*,
		outdated: bool = False,
	) -> None:
		super().__init__(parent)
		self.setWindowTitle(plugin.label)
		self.setMinimumWidth(self.fontMetrics().averageCharWidth() * WINDOW_WIDTH)
		self.arrangement = layout = QVBoxLayout(self)
		for name, text in (("name", plugin.label), ("version", plugin.version), ("description", plugin.description)):
			label = QLabel(text, self)
			label.setObjectName(name)
			label.setWordWrap(True)
			layout.addWidget(label)
		if outdated:
			# Seul le service redémarre de lui-même (https://github.com/dascritch/machincast/issues/1138).
			label = QLabel(f"⚠️ {OUTDATED}", self)
			label.setObjectName("outdated")
			label.setWordWrap(True)
			layout.addWidget(label)
		self.settings: list[QWidget] = []
		# Un plugin activé après le démarrage de l'interface se charge à l'ouverture de sa fenêtre ; s'il ne le peut pas,
		# la fenêtre dit pourquoi, à la place de ses réglages.
		self.reasons: list[str] = []
		if configuration is not None:
			self.reasons = plugins.load_late(configuration, INTERFACE, plugin.name)
		if self.reasons != []:
			self._not_loaded(layout)
		for answer in plugins.active().points.collect_from(plugin.name, WINDOW_POINT, {"parent": self}):
			if isinstance(answer, QWidget):
				self.settings.append(answer)
				layout.addWidget(answer)
		if (self.settings == []) and (self.reasons == []):
			none = QLabel(NO_SETTINGS, self)
			none.setObjectName("no_settings")
			layout.addWidget(none)
		# Des réglages plus grands que l'écran défilent, entiers (https://github.com/dascritch/machincast/issues/978).
		scrolling.Fitted(self)

	def offer_tab(self, text: str, open_tab: Callable[[], None]) -> None:
		"""Un bouton qui ferme la fenêtre, puis ouvre l'onglet que ce plugin offre
		(https://github.com/dascritch/machincast/issues/1280)."""
		button = QPushButton(text, self)
		button.setObjectName("open_tab")
		button.clicked.connect(self.accept)
		self.accepted.connect(open_tab)
		self.arrangement.addWidget(button)

	def offer_settings(self, settings: QWidget) -> None:
		"""Les réglages que le cœur a pour ce plugin (https://github.com/dascritch/machincast/issues/170)."""
		self.settings.append(settings)
		for none in self.findChildren(QLabel, "no_settings"):
			none.hide()
		self.arrangement.addWidget(settings)

	def _not_loaded(self, layout: QVBoxLayout) -> None:
		"""Pourquoi le plugin n'est pas chargé dans l'interface, une raison par ligne."""
		lines = [NOT_LOADED]
		for reason in self.reasons:
			lines.append(f"• {reason}")
		label = QLabel("\n".join(lines), self)
		label.setObjectName("not_loaded")
		label.setWordWrap(True)
		label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
		layout.addWidget(label)


def notice(name: str) -> str:
	"""Ce que ce plugin signale sur son entrée du menu « Plugins », ses textes joints ; vide s'il n'a rien à signaler
	(https://github.com/dascritch/machincast/issues/781)."""
	texts = []
	for answer in plugins.active().points.collect_from(name, NOTICE_POINT):
		if (isinstance(answer, str)) and (answer.strip() != ""):
			texts.append(answer.strip())
	return " ; ".join(texts)


def fill_menu(menu: QMenu, configuration: Configuration, open_window: Callable[[Offered], None]) -> None:
	"""Le menu « Plugins » : une entrée par plugin activé, dans l'ordre de [plugins] enabled, avec ce qu'il signale ;
	sans plugin activé, une entrée grisée le dit. L'entrée porte le nom du plugin dans ses données."""
	menu.clear()
	found: dict[str, Offered] = {}
	for each in plugins.discover(plugins.directory(configuration)):
		found[each.name] = _offered(each, {}, None)
	entries = 0
	for name in configuration.plugins.enabled:
		plugin = found.get(name)
		if (plugin is None) or (plugin.manifest is None):
			plugin = Offered(name, name, "", "", (ABSENT,))
		action = menu.addAction(plugin.label + "…")
		action.setData(name)
		signalled = notice(name)
		if signalled != "":
			action.setText(f"{plugin.label}… — {signalled}")
			action.setIcon(menu.style().standardIcon(QStyle.StandardPixmap.SP_MessageBoxWarning))
			action.setToolTip(signalled)
		action.triggered.connect(lambda _ticked=False, chosen=plugin: open_window(chosen))
		entries += 1
	if entries == 0:
		menu.addAction(NONE_ENABLED).setEnabled(False)


TIMESTAMP = re.compile(r"^\S+[+-]\d\d:\d\d\s+")
"""L'horodatage d'une ligne du journal, retiré de la raison d'un échec."""


def installation_command(plugin: Offered, configuration: Path | None, backups: Path) -> list[str]:
	"""Son install.sh, seul à créer ses tables (https://github.com/dascritch/machincast/issues/587), sur la base de la
	configuration, avec sa sauvegarde dans backups."""
	assert plugin.directory is not None
	options = ["--backups", str(backups)]
	if configuration is not None:
		options += ["--config", str(configuration)]
	return [str(plugin.directory / "install.sh"), *options]


def loaded_by(executable: str, offered_list: Sequence[Offered]) -> set[str]:
	"""Les plugins qui s'accrochent à ce binaire, activés ou non."""
	return {
		plugin.name
		for plugin in offered_list
		if (plugin.manifest is not None) and (executable in plugin.manifest.binaries)
	}


def newly_enabled(offered_list: Sequence[Offered], before: Sequence[str], after: Sequence[str]) -> list[Offered]:
	"""Les plugins que la validation active, dans l'ordre de [plugins] enabled, qui ont un install.sh : chacun
	s'installe, ses tables créées s'il en a ; un plugin désactivé ne perd rien."""
	found: dict[str, Offered] = {}
	for plugin in offered_list:
		# Un plugin sans install.sh n'a rien à installer : sans lui, il n'a pas de tables (schema.problems).
		if (plugin.directory is not None) and ((plugin.directory / "install.sh").is_file()):
			found[plugin.name] = plugin
	chosen = []
	for name in after:
		candidate = found.get(name)
		if (candidate is not None) and (name not in before):
			chosen.append(candidate)
	return chosen


class Installer(QObject):
	"""L'installation des plugins activés à la validation des paramètres du service, l'un après l'autre, chacun dans son
	propre processus, sans terminal (https://github.com/dascritch/machincast/issues/587). Sa fin émet finished, avec ce
	qu'en dit la barre d'état."""

	finished = Signal(str)

	def __init__(self, parent: QObject | None = None) -> None:
		super().__init__(parent)
		self.process: QProcess | None = None
		self.queue: list[tuple[str, list[str]]] = []
		self.outcomes: list[str] = []

	def running(self) -> bool:
		return self.process is not None

	def start(self, plugins_: Sequence[Offered], configuration: Path | None, backups: Path) -> str:
		"""Lance l'installation de chaque plugin ; ce qu'en dit la barre d'état."""
		names = []
		for plugin in plugins_:
			self.queue.append((plugin.name, installation_command(plugin, configuration, backups)))
			names.append(plugin.label)
		self.outcomes = []
		self._next()
		return INSTALLING.format(names=", ".join(names))

	def _next(self) -> None:
		if self.queue == []:
			self.finished.emit(" ; ".join(self.outcomes))
			return
		name, command = self.queue.pop(0)
		process = QProcess(self)
		environment = QProcessEnvironment.systemEnvironment()
		# Le Python de l'interface, celui du venv de MachinCast, pour l'install.sh du plugin.
		environment.insert("MACHINCAST_PYTHON", sys.executable)
		process.setProcessEnvironment(environment)
		process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
		process.finished.connect(lambda code, status: self._finished(name, code, status))
		self.process = process
		process.start(command[0], command[1:])

	def _finished(self, name: str, code: int, status: QProcess.ExitStatus) -> None:
		process = self.process
		assert process is not None
		self.process = None
		output = bytes(process.readAll().data()).decode(errors="replace")
		process.deleteLater()
		if (code == 0) and (status == QProcess.ExitStatus.NormalExit):
			self.outcomes.append(INSTALLED.format(name=name))
		else:
			last = ""
			for line in output.splitlines():
				if line.strip():
					last = TIMESTAMP.sub("", line.strip())
			self.outcomes.append(INSTALL_FAILED.format(name=name, code=code, output=last))
		# Le suivant, ou la fin, après le retour de ce signal : le processus fini n'est plus sur la pile.
		QTimer.singleShot(0, self._next)

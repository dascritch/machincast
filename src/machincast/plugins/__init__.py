"""Les plugins de MachinCast (https://github.com/dascritch/machincast/issues/348, socle :
https://github.com/dascritch/machincast/issues/585).

Un plugin est un répertoire de plugins/, à la racine du dépôt (ou de [plugins] directory) :

	plugins/<nom>/
		README.md
		manifest.json      son nom, sa version, ce qu'il demande, ses binaires (machincast.plugins.manifest)
		check.py           facultatif : check(context) rend les raisons qui l'empêchent d'être activé
		install.sh         son installation (https://github.com/dascritch/machincast/issues/586)
		src/machincast_<nom>/__init__.py    register(plugin), appelé à son chargement
		tests/  bin/  doc/

Il est activé dans machincast.toml, section [plugins], enabled = ["nom"] ; ses réglages sont dans [plugins.<nom>].
Au démarrage, chaque binaire (cli.launch) charge les plugins activés qui s'accrochent à lui (load) : il vérifie que
chacun est activable (availability : sa version de MachinCast, ses plugins demandés, ses modules Python, ses
programmes, ses tables, puis son check.py), les ordonne après ceux qu'ils demandent, puis appelle leur register. Un
plugin écarté l'est avec ses raisons, au journal ; le binaire démarre quand même. active() rend ce qui est chargé :
les plugins, et le registre des points d'extension (machincast.plugins.points).
"""

import importlib
import importlib.util
import logging
import shutil
import sys
import threading
from collections.abc import Callable, Iterable, Iterator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field
from itertools import chain
from pathlib import Path
from types import ModuleType
from typing import Any

import psycopg

from machincast import __version__, database
from machincast import log as journal
from machincast.configuration import PROJECT_DIRECTORY, Configuration
from machincast.i18n import _
from machincast.plugins import incidents, queries
from machincast.plugins.manifest import InvalidManifest, Manifest, read
from machincast.plugins.points import Points, Subscriber
from machincast.plugins.repository import Opener
from machincast.plugins.repository_postgres import reaching
from machincast.shared.protocol import player_pb2 as contract

log = logging.getLogger(__name__)

DIRECTORY = PROJECT_DIRECTORY / "plugins"
"""Le répertoire des plugins, sans [plugins] directory."""
CHECK = "check.py"
ROLES = {
	"Machin_player": database.Role.PLAYBACK,
	"Machin_cast": database.Role.CAST,
	"Machin_indexer": database.Role.INDEXING,
	"Machin_interface": database.Role.INTERFACE,
	"Machin_webserver": database.Role.INTRANET,
}
"""Le rôle sous lequel chaque binaire vérifie les tables d'un plugin, et ouvre son dépôt."""


class Live:
	"""Ce qui se joue, tel que le binaire le sait : le dernier état publié par Machin player, ou None."""

	def __init__(self) -> None:
		self._lock = threading.Lock()
		self._state: contract.State | None = None

	def set(self, state: contract.State | None) -> None:
		with self._lock:
			self._state = state

	def get(self) -> contract.State | None:
		"""Une copie : un plugin qui la modifie ne change pas ce que lisent les autres."""
		with self._lock:
			if self._state is None:
				return None
			copied = contract.State()
			copied.CopyFrom(self._state)
			return copied


@dataclass(frozen=True)
class Context:
	"""Ce que les fonctions d'un plugin reçoivent du binaire : de quoi dialoguer avec lui."""

	version: str
	"""La version de MachinCast."""
	executable: str
	"""Le binaire qui l'a chargé."""
	configuration: Configuration
	plugins: Mapping[str, str]
	"""Les plugins chargés dans ce binaire, et leurs versions."""
	settings: Mapping[str, Any]
	"""Ses réglages, la section [plugins.<nom>] de machincast.toml."""
	live: Live

	@property
	def playing(self) -> contract.State | None:
		"""Le dernier état de l'antenne, s'il est connu du binaire, dans le contrat des échanges avec Machin player."""
		return self.live.get()


def opener[R](context: Context, build: Callable[[Any], R]) -> Opener[R]:
	"""De quoi ouvrir un dépôt sur la base de production, au rôle du binaire de ce contexte."""

	@contextmanager
	def opened() -> Iterator[R]:
		settings = context.configuration.database
		role = ROLES[context.executable]
		with reaching(), database.open_connection(settings.socket, settings.production, role) as connection:
			yield build(connection)

	return opened


@dataclass
class Plugin:
	"""Un plugin chargé, tel que son register le reçoit."""

	manifest: Manifest
	directory: Path
	context: Context
	points: Points
	module: ModuleType | None = None

	@property
	def name(self) -> str:
		return self.manifest.name

	def on(self, point: str, function: Subscriber) -> None:
		"""S'abonne à un point d'extension, du cœur ou d'un plugin demandé."""
		self.points.subscribe(self.name, point, function)

	def repository[R](self, build: Callable[[Any], R]) -> Opener[R]:
		"""Dit comment construire le dépôt du plugin : les points qui touchent à la base le lui donnent, sous la clé
		« repository », construit sur leur connexion (https://github.com/dascritch/machincast/issues/925). Rend de quoi
		l'ouvrir ailleurs, sur sa propre connexion, au rôle du binaire."""
		self.points.repository(self.name, build)
		return opener(self.context, build)

	def watch_banks(self, names: Iterable[str]) -> None:
		"""Suit ces banques, par leur nom interne : « player.before_choice » donne le dernier passage de chacune
		(https://github.com/dascritch/machincast/issues/1155)."""
		self.points.watch_banks(names)

	def declare(self, point: str, description: str) -> None:
		"""Déclare un point d'extension du plugin, « <nom>.… », pour les plugins qui le demandent."""
		self.points.declare(self.name, point, description)


@dataclass(frozen=True)
class Found:
	"""Un répertoire de plugins/ : son manifest, ou pourquoi il n'est pas lisible."""

	name: str
	directory: Path
	manifest: Manifest | None
	problem: str | None = None


@dataclass
class Loaded:
	"""Les plugins d'un binaire : ceux qui sont chargés, dans l'ordre, et ceux qui sont écartés, avec leurs raisons."""

	points: Points = field(default_factory=Points)
	plugins: dict[str, Plugin] = field(default_factory=dict)
	versions: dict[str, str] = field(default_factory=dict)
	"""La version de chacun, que chaque plugin lit dans son contexte."""
	executable: str = ""
	"""Le binaire qui les a chargés."""
	refused: dict[str, list[str]] = field(default_factory=dict)
	live: Live = field(default_factory=Live)
	virtual_outputs: list[str] = field(default_factory=list)
	"""Les plugins chargés qui font quelque chose de l'antenne sans carte son : l'entrée « Sortie virtuelle » de
	l'antenne est alors permise (https://github.com/dascritch/machincast/issues/822)."""

	def names(self) -> list[str]:
		return list(self.plugins)

	def forget(self, name: str) -> None:
		"""Ce plugin n'est plus chargé, et ne répond plus à aucun point."""
		del self.plugins[name], self.versions[name]
		self.virtual_outputs[:] = sorted({*self.virtual_outputs} - {name})
		self.points.forget(name)

	@property
	def offered(self) -> frozenset[str]:
		"""Les fonctions du cœur que ces plugins activent, parmi machincast.plugins.manifest.FUNCTIONS. Le point d'entrée
		du binaire les donne à ce qui en dépend (https://github.com/dascritch/machincast/issues/1169)."""
		return frozenset(chain.from_iterable(plugin.manifest.offers for plugin in self.plugins.values()))


_active = Loaded()


def active() -> Loaded:
	"""Les plugins du binaire, chargés par load ; aucun avant."""
	return _active


def _enabled_manifests(configuration: Configuration) -> dict[str, Manifest]:
	manifests = _all_manifests(configuration)
	return {name: manifests[name] for name in configuration.plugins.enabled if name in manifests}


def virtual_outputs(configuration: Configuration) -> list[str]:
	"""Les plugins activés dont le manifest déclare virtual_output, même non chargés : l'installation du service les
	lit hors d'un binaire (https://github.com/dascritch/machincast/issues/822)."""
	return [name for name, manifest in _enabled_manifests(configuration).items() if manifest.virtual_output]


def enabled_functions(configuration: Configuration) -> frozenset[str]:
	"""Les fonctions du cœur qu'activent les plugins de la configuration, même non chargés : nginx les lit devant Machin
	webserver (https://github.com/dascritch/machincast/issues/999). Un binaire lit celles des siens, Loaded.offered."""
	return frozenset(chain.from_iterable(each.offers for each in _enabled_manifests(configuration).values()))


def directory(configuration: Configuration) -> Path:
	return (configuration.plugins.directory) or (DIRECTORY)


def discover(root: Path) -> list[Found]:
	"""Chaque répertoire de root, par nom, avec son manifest ou sa raison ; les fichiers et les répertoires cachés
	sont ignorés."""
	found_list: list[Found] = []
	if not root.is_dir():
		return found_list
	for path in sorted(root.iterdir()):
		if (path.is_dir()) and (not path.name.startswith(".")):
			found_list.append(_found(path))
	return found_list


def _found(path: Path) -> Found:
	try:
		return Found(path.name, path, read(path))
	except InvalidManifest as error:
		return Found(path.name, path, None, str(error))


def _requirements(manifest: Manifest, manifests: Mapping[str, Manifest], enabled: frozenset[str]) -> list[str]:
	"""Ce qui manque au plugin, sans base ni check.py."""
	reasons = []
	if __version__ not in manifest.machincast:
		reasons.append(
			_("MachinCast {version} is not one of its versions, {versions}").format(
				version=__version__, versions=manifest.machincast
			)
		)
	for name, versions in manifest.requires.plugins.items():
		other = manifests.get(name)
		if (other is None) or (name not in enabled):
			reasons.append(_("it requires the plugin “{name}”, which is not enabled").format(name=name))
		if (other is not None) and (other.version not in versions):
			reasons.append(
				_("it requires the plugin “{name}” {versions}, {version} found").format(
					name=name, versions=versions, version=other.version
				)
			)
	for module in manifest.requires.python:
		if importlib.util.find_spec(module) is None:
			reasons.append(_("the Python module “{module}” is missing").format(module=module))
	for program in manifest.requires.programs:
		if shutil.which(program) is None:
			reasons.append(_("the program “{program}” is missing").format(program=program))
	return reasons


def _missing_tables(configuration: Configuration, executable: str, found: Found, tables: tuple[str, ...]) -> list[str]:
	"""Les tables du plugin qui manquent à la base de production, et comment les créer : son install.sh
	(https://github.com/dascritch/machincast/issues/586)."""
	if tables == ():
		return []
	role = ROLES.get(executable, database.Role.INTERFACE)
	settings = configuration.database
	try:
		with database.open_connection(settings.socket, settings.production, role) as connection:
			missing = queries.missing_tables(connection, list(tables))
	except psycopg.Error as error:
		return [_("its tables cannot be checked: {error}").format(error=error)]
	reasons = []
	for table in missing:
		reasons.append(
			_("the table “{table}” is missing: install the plugin with {script}").format(
				table=table, script=found.directory / "install.sh"
			)
		)
	return reasons


def _module(path: Path, name: str) -> ModuleType:
	"""Le module d'un fichier, sous ce nom."""
	specification = importlib.util.spec_from_file_location(name, path)
	assert (specification is not None) and (specification.loader is not None)
	module = importlib.util.module_from_spec(specification)
	specification.loader.exec_module(module)
	return module


def module_name(name: str) -> str:
	"""Le paquet Python d'un plugin, dans son src/ : « machincast_<nom> », les « - » en « _ »."""
	return "machincast_" + name.replace("-", "_")


def _checked(found: Found, context: Context) -> list[str]:
	"""Les raisons que donne son check.py, s'il en a un."""
	path = found.directory / CHECK
	if not path.is_file():
		return []
	try:
		module = _module(path, f"{module_name(found.name)}_check")
		reasons = module.check(context)
	except Exception as error:
		return [_("its check.py failed: {error}").format(error=error)]
	if not isinstance(reasons, list):
		return [_("its check.py returns a list of reasons")]
	given = []
	for reason in reasons:
		given.append(str(reason))
	return given


def install_script(found: Found) -> Path:
	return found.directory / "install.sh"


def pending_migrations(configuration: Configuration, found: Found, executable: str = "Machin_interface") -> list[str]:
	"""Les migrations du plugin pas encore appliquées à la base de production : ses tables, que MachinCast crée à son
	installation (https://github.com/dascritch/machincast/issues/586). Lues sous le rôle du binaire, le seul droit du
	compte du service de diffusion ou du serveur intranet (https://github.com/dascritch/machincast/issues/759), jamais
	par yoyo, qui demanderait ceux du propriétaire de la base. Lève psycopg.Error."""
	from machincast.plugins import schema

	wanted = schema.identifiers(found.directory)
	if wanted == []:
		return []
	settings = configuration.database
	role = ROLES.get(executable, database.Role.INTERFACE)
	with database.open_connection(settings.socket, settings.production, role) as connection:
		applied = queries.applied_migrations(connection, wanted)
	pending = []
	for identifier in wanted:
		if identifier not in applied:
			pending.append(identifier)
	return pending


def _uninstalled(configuration: Configuration, found: Found, executable: str, *, installing: bool) -> list[str]:
	"""Ses migrations fautives (schema.problems) ; ses tables pas encore créées, sauf pour l'onglet « Plugins », qui
	l'installe à sa validation (installing)."""
	from machincast.plugins import schema

	assert found.manifest is not None
	faults = schema.problems(found.directory, found.manifest)
	if faults != []:
		return faults
	try:
		pending = pending_migrations(configuration, found, executable)
	except psycopg.Error as error:
		return [_("its tables cannot be checked: {error}").format(error=error)]
	if (pending == []) or (installing):
		return []
	return [
		_(
			"its tables are not created: enable it in the settings of the broadcast service of Machin interface, "
			"which installs it, or run {script}"
		).format(script=install_script(found))
	]


def availability(
	found: Found,
	manifests: Mapping[str, Manifest],
	configuration: Configuration,
	executable: str,
	*,
	installing: bool = False,
) -> list[str]:
	"""Les raisons qui empêchent le plugin d'être activé : aucune s'il est activable. installing : l'onglet « Plugins »
	des paramètres du service, qui crée ses tables à sa validation (https://github.com/dascritch/machincast/issues/587) ;
	ses tables à créer ne l'empêchent pas."""
	if found.manifest is None:
		return [str(found.problem)]
	reasons = _requirements(found.manifest, manifests, frozenset(configuration.plugins.enabled))
	reasons += _uninstalled(configuration, found, executable, installing=installing)
	reasons += _missing_tables(configuration, executable, found, found.manifest.requires.tables)
	if reasons != []:
		return reasons
	return _checked(found, _context(found.manifest, configuration, Loaded(executable=executable)))


def _context(manifest: Manifest, configuration: Configuration, loaded: Loaded) -> Context:
	return Context(
		version=__version__,
		executable=loaded.executable,
		configuration=configuration,
		plugins=loaded.versions,
		settings=configuration.plugins.settings.get(manifest.name, {}),
		live=loaded.live,
	)


def _ordered(manifests: dict[str, Manifest]) -> tuple[list[str], list[str]]:
	"""Les plugins, chacun après ceux qu'il demande, et ceux qui se demandent en cercle."""
	ordered: list[str] = []
	visiting: set[str] = set()
	circular: list[str] = []

	def visit(name: str) -> bool:
		if name in ordered:
			return True
		if name in visiting:
			return False
		visiting.add(name)
		success = True
		for wanted in sorted(manifests[name].requires.plugins):
			if (wanted in manifests) and (not visit(wanted)):
				success = False
		visiting.discard(name)
		if success:
			ordered.append(name)
		if (not success) and (name not in circular):
			circular.append(name)
		return success

	for name in sorted(manifests):
		visit(name)
	return ordered, circular


def _register(found: Found, manifest: Manifest, context: Context, points: Points) -> Plugin:
	"""Importe le paquet du plugin, depuis son src/, et appelle son register."""
	if manifest.virtual:
		return Plugin(manifest, found.directory, context, points)
	source = found.directory / "src"
	if str(source) not in sys.path:
		sys.path.insert(0, str(source))
	journal.include(module_name(found.name))
	module = importlib.import_module(module_name(found.name))
	plugin = Plugin(manifest, found.directory, context, points, module)
	register = getattr(module, "register", None)
	if not callable(register):
		raise TypeError(_("{module} has no register(plugin) function").format(module=module.__name__))
	register(plugin)
	return plugin


def _refuse(loaded: Loaded, name: str, reasons: list[str]) -> None:
	loaded.refused[name] = reasons
	log.warning(_("plugin “{name}” not loaded: {reasons}").format(name=name, reasons="; ".join(reasons)))


def _candidates(configuration: Configuration, loaded: Loaded) -> dict[str, tuple[Found, Manifest]]:
	"""Les plugins activés et pas encore chargés qui s'accrochent au binaire ; un plugin introuvable, ou au manifest
	illisible, est écarté."""
	root = directory(configuration)
	found_list = {found.name: found for found in discover(root)}
	candidates = {}
	for name in sorted({*configuration.plugins.enabled} - {*loaded.plugins}):
		missing = Found(name, root / name, None, _("no such plugin in {directory}").format(directory=root))
		found = found_list.get(name, missing)
		if found.manifest is None:
			_refuse(loaded, name, [str(found.problem)])
		if (found.manifest is not None) and (loaded.executable in found.manifest.binaries):
			candidates[name] = found, found.manifest
	return candidates


def load(configuration: Configuration, executable: str) -> Loaded:
	"""Charge les plugins activés qui s'accrochent au binaire, et les rend actifs (active)."""
	global _active
	_active = Loaded()
	incidents.install()
	follow(configuration, executable)
	return _active


def follow(configuration: Configuration, executable: str) -> None:
	"""Les plugins du binaire suivent la liste de ceux qui sont activés, à son démarrage, puis chaque fois qu'elle change
	(https://github.com/dascritch/machincast/issues/1138) : un plugin désactivé ne lui répond plus, un plugin activé se
	charge, après ceux qu'il demande. Ce qu'un plugin a déjà ajouté à un écran ouvert y reste."""
	loaded = _active
	loaded.executable = executable
	loaded.refused.clear()
	for name in {*loaded.plugins} - {*configuration.plugins.enabled}:
		loaded.forget(name)
	candidates = _candidates(configuration, loaded)
	ordered, circular = _ordered({name: manifest for name, (_found, manifest) in candidates.items()})
	for name in circular:
		_refuse(loaded, name, [_("it requires itself, through the plugins it requires")])
	for name in ordered:
		_load_one(loaded, *candidates[name], configuration)


def load_late(configuration: Configuration, executable: str, name: str) -> list[str]:
	"""Charge dans le binaire en marche un plugin activé après son démarrage, par exemple dans l'onglet « Plugins », puis
	installé, à l'ouverture de sa fenêtre (https://github.com/dascritch/machincast/issues/587) : ses raisons, s'il ne
	peut pas l'être ; aucune s'il est chargé, ou l'était déjà."""
	if name not in _active.plugins:
		follow(configuration, executable)
	if name in _active.plugins:
		return []
	unhooked = _("it is not enabled, or does not hook into {executable}").format(executable=executable)
	return _active.refused.get(name, [unhooked])


def _all_manifests(configuration: Configuration) -> dict[str, Manifest]:
	manifests = {}
	for found in discover(directory(configuration)):
		if found.manifest is not None:
			manifests[found.name] = found.manifest
	return manifests


def _load_one(loaded: Loaded, found: Found, manifest: Manifest, configuration: Configuration) -> None:
	reasons = (availability(found, _all_manifests(configuration), configuration, loaded.executable)) or (
		[
			_("it requires the plugin “{name}”, which is not loaded").format(name=wanted)
			for wanted in manifest.requires.plugins
			if wanted not in loaded.plugins
		]
	)
	if reasons != []:
		_refuse(loaded, found.name, reasons)
		return
	context = _context(manifest, configuration, loaded)
	try:
		plugin = _register(found, manifest, context, loaded.points)
	except Exception as error:
		log.error(_("plugin “{name}” failed to load: {error}").format(name=found.name, error=error), exc_info=error)
		loaded.refused[found.name] = [str(error)]
		return
	loaded.versions[found.name] = str(manifest.version)
	loaded.plugins[found.name] = plugin
	if manifest.virtual_output:
		loaded.virtual_outputs.append(found.name)
	# En DEBUG : chaque binaire le dirait à chaque lancement, et Machin player à chaque sonore qu'il fait analyser
	# (https://github.com/dascritch/machincast/issues/1000).
	log.debug(_("plugin “{name}” {version} loaded").format(name=found.name, version=manifest.version))

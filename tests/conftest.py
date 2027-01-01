"""Fixtures communes aux scénarios (https://github.com/dascritch/machincast/issues/5)."""

import importlib
import os
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import psycopg
import pytest
from gi.repository import GLib
from PySide6.QtGui import QGuiApplication, QPalette
from pytest_bdd.scenario import scenario_wrapper_template_registry

from machincast import crash, plugins
from machincast.clock import FixedClock
from machincast.indexer import audit
from machincast.interface.application import translate_screens
from machincast.interface.sound_ports import SoundPorts
from tests.database_fixtures import check_authorisations, purge_database, reset_database, sample_connection
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.junit_location import feature_location

# Étapes partagées par plusieurs fonctionnalités : pytest-bdd les trouve comme celles de conftest.py.
pytest_plugins = [
	"tests.indexing_steps",
	"tests.playback_steps",
	"tests.broadcast_steps",
	"tests.interface_steps",
	"tests.panel_steps",
	"tests.kinds_steps",
	"tests.menu_steps",
	"tests.recheck_steps",
	"tests.list_steps",
	"tests.tab_steps",
	"tests.player_socket_steps",
	"tests.airplay_steps",
	"tests.filter_steps",
	"tests.indexer_launch_steps",
	"tests.preview_steps",
	"tests.end_of_list_steps",
	"tests.intranet_steps",
	"tests.plugin_steps",
	"tests.week_steps",
	"tests.wave_tint_steps",
	"tests.bank_writes_steps",
	"tests.saving_progress_steps",
]

# Les écrans de l'interface s'affichent hors de l'écran du poste : aucune fenêtre ne s'ouvre pendant les tests
# (https://github.com/dascritch/machincast/issues/23).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def _point_to_feature(item: pytest.Item, rootpath: Path) -> None:
	"""Situe un scénario pytest-bdd dans son fichier .feature, à la ligne de son titre."""
	emplacement = feature_location(getattr(item, "function", None), scenario_wrapper_template_registry, rootpath)
	if emplacement is None:
		return
	nom = item.location[2]
	# location est une propriété mise en cache par pytest : sa valeur se remplace dans le dictionnaire de l'item.
	item.__dict__["location"] = (emplacement[0], emplacement[1], nom)


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
	"""Le rapport JUnit de la CI désigne le fichier .feature de chaque scénario, pas pytest_bdd/scenario.py.

	https://github.com/dascritch/machincast/issues/846
	"""
	for item in items:
		_point_to_feature(item, config.rootpath)


def pytest_configure(config: pytest.Config) -> None:
	"""« Machin dev-test » nomme le fichier où garder les tests échoués, dans MACHINCAST_FAILED_TESTS
	(https://github.com/dascritch/machincast/issues/1024). La variable s'efface : un pytest lancé par un test n'y écrit
	rien."""
	file = os.environ.pop("MACHINCAST_FAILED_TESTS", "")
	if file != "":
		config.pluginmanager.register(FailedTests(Path(file)))


class FailedTests:
	"""Inscrit chaque test échoué dans le fichier, une fois, dès son échec : une suite interrompue garde les siens."""

	def __init__(self, file: Path) -> None:
		self.file = file
		self.noted: set[str] = set()

	def _note(self, report: pytest.TestReport | pytest.CollectReport) -> None:
		if (report.failed) and (report.nodeid not in self.noted):
			self.noted.add(report.nodeid)
			with self.file.open("a", encoding="utf-8") as opened:
				opened.write(f"{report.nodeid}\n")

	def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
		self._note(report)

	def pytest_collectreport(self, report: pytest.CollectReport) -> None:
		self._note(report)


@pytest.fixture(autouse=True, scope="session")
def translated_screens(qapp: Any) -> None:
	"""Les écrans se traduisent en français, comme dans l'interface
	(https://github.com/dascritch/machincast/issues/360) : l'application de pytest-qt reçoit la traduction des écrans,
	sans celle de Qt, qu'un scénario charge à part."""
	translate_screens(qapp)


@pytest.fixture(autouse=True)
def empty_clipboard() -> Iterator[None]:
	"""Le presse-papiers se vide après chaque scénario : sa copie ne passe pas au suivant. Hors écran, Qt ne détruit la
	dernière copie qu'après l'arrêt de Python : laissée là, elle faisait planter la fin des tests, tous réussis
	(https://github.com/dascritch/machincast/issues/1252)."""
	yield
	QGuiApplication.clipboard().clear()


GSTREAMER_NOISE = ("range start is not smaller than end", "gst_value_collect_int_range: assertion")
"""Les assertions de GStreamer que déclenchent, dans le moniteur de périphériques du processus, les sorties audio du
poste qui annoncent une plage de valeurs réduite à une seule, et qu'aucun scénario ne vérifie : elles brouillaient la
lecture des résultats."""


def _gstreamer_log(domain: str, level: Any, message: str, *_data: Any) -> None:
	for noise in GSTREAMER_NOISE:
		if noise in message:
			return
	GLib.log_default_handler(domain, level, message)


@pytest.fixture(autouse=True, scope="session")
def quiet_gstreamer() -> Iterator[None]:
	"""Le moniteur de périphériques, jamais arrêté (machincast.audio.appliances), suit les sorties audio du poste dans
	son propre fil : les assertions de GStreamer qu'il déclenche s'écrivaient au milieu des résultats, à n'importe quel
	scénario. Seules elles sont tues ; les autres messages de GStreamer s'écrivent toujours."""
	handler = GLib.log_set_handler("GStreamer", GLib.LogLevelFlags.LEVEL_CRITICAL, _gstreamer_log)
	yield
	GLib.log_remove_handler("GStreamer", handler)


_recreated_schema = False

AUDIT_LAUNCHING = datetime(2026, 10, 15, 6, 15, tzinfo=UTC)
"""Lancement de toute indexation des scénarios : 08:15 à Paris, pour le nom du document d'audit."""


@pytest.fixture(autouse=True)
def audit_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Les documents d'audit de l'indexation vont dans le répertoire du scénario, jamais dans /tmp, à heure fixe
	(https://github.com/dascritch/machincast/issues/11)."""
	directory = tmp_path / "audit"
	directory.mkdir()
	monkeypatch.setattr(audit, "DIRECTORY", directory)
	monkeypatch.setattr(audit, "CLOCK", FixedClock(AUDIT_LAUNCHING))
	return directory


@pytest.fixture(autouse=True)
def cache_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Le cache de l'utilisateur est celui du scénario : les formes d'onde ne vont jamais dans ~/.cache
	(https://github.com/dascritch/machincast/issues/945)."""
	directory = tmp_path / "xdg-cache"
	monkeypatch.setenv("XDG_CACHE_HOME", str(directory))
	return directory


@pytest.fixture(autouse=True)
def configuration_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Les réglages du compte sont ceux du scénario : aucun test ne fait démarrer l'interface à la connexion du compte qui
	le lance (https://github.com/dascritch/machincast/issues/1104)."""
	directory = tmp_path / "xdg-config"
	monkeypatch.setenv("XDG_CONFIG_HOME", str(directory))
	return directory


@pytest.fixture(autouse=True)
def crash_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Les rapports de crash des binaires lancés par les scénarios, dans le répertoire du scénario : jamais dans
	crash-dump/ du dépôt (https://github.com/dascritch/machincast/issues/342)."""
	directory = tmp_path / "crash-dump"
	monkeypatch.setattr(crash, "DIRECTORY", directory)
	monkeypatch.setattr(crash, "REPOSITORY", directory)
	# Les binaires que les scénarios lancent dans un autre processus aussi.
	monkeypatch.setenv(crash.ENVIRONMENT, str(directory))
	monkeypatch.setattr(crash, "FALLBACK", tmp_path / "crash-dump-de-secours")
	return directory


@pytest.fixture(autouse=True)
def log_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Les fichiers de log des binaires, dans le répertoire du scénario, s'il le crée : jamais dans /var/log/machincast
	(https://github.com/dascritch/machincast/issues/381), y compris pour les binaires lancés à part."""
	from machincast import log

	directory = tmp_path / "logs"
	monkeypatch.setenv(log.ENVIRONMENT, str(directory))
	return directory


@pytest.fixture(autouse=True)
def service_runtime(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Le répertoire d'exécution du service de diffusion, dans le répertoire du scénario, absent tant qu'il ne le crée
	pas : jamais /run/machincast, ni le PipeWire du service du poste (https://github.com/dascritch/machincast/issues/381),
	y compris pour les binaires lancés à part."""
	from machincast import service

	directory = tmp_path / "service"
	monkeypatch.setenv(service.RUNTIME_ENVIRONMENT, str(directory))
	# Un compte qui n'existe pas : le service n'est pas installé, tant que le scénario n'en choisit pas un.
	monkeypatch.setenv(service.ACCOUNT_ENVIRONMENT, "machincast-absent-des-tests")
	return directory


@pytest.fixture(autouse=True)
def created_files_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""La liste des fichiers créés, dans le répertoire du test, pour lui et les binaires qu'il lance : jamais à côté
	d'une configuration du dépôt (https://github.com/dascritch/machincast/issues/652). Sans liste dans le processus du
	test, rien n'y est vérifié, sauf dans les scénarios qui en posent une."""
	from machincast import created_files

	path = tmp_path / "liste-des-fichiers-crees.txt"
	monkeypatch.setenv(created_files.ENVIRONMENT, str(path))
	monkeypatch.setattr(created_files, "LIST", None)
	monkeypatch.setattr(created_files, "CONFIGURATION", None)
	return path


@pytest.fixture(autouse=True)
def view_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Les réglages des colonnes de l'interface, dans le répertoire du test : jamais ceux du compte qui lance les tests
	(https://github.com/dascritch/machincast/issues/207)."""
	from machincast.interface import columns

	path = tmp_path / "vues.ini"
	monkeypatch.setattr(columns, "FILE", path)
	return path


@pytest.fixture(autouse=True)
def sample_news(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""Les nouveautés des versions publiées, dans le répertoire du test, absentes tant que le scénario ne les écrit
	pas : jamais celles du dépôt, qui ouvriraient leur fenêtre au lancement
	(https://github.com/dascritch/machincast/issues/208)."""
	from machincast.interface import version

	path = tmp_path / "news.md"
	monkeypatch.setattr(version, "NEWS", path)
	return path


@pytest.fixture(autouse=True)
def sample_shortcuts(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Le menu des applications et le bureau, dans le répertoire du test : jamais les raccourcis du compte qui lance
	les tests (https://github.com/dascritch/machincast/issues/111)."""
	from machincast import shortcut

	monkeypatch.setattr(shortcut, "MENU_FOLDER", tmp_path / "applications")
	monkeypatch.setattr(shortcut, "DESKTOP_FOLDER", tmp_path / "Bureau")


@pytest.fixture
def empty_database() -> Iterator[psycopg.Connection[tuple[object, ...]]]:
	"""Base de test migrée et vide : le schéma est recréé une fois par session, puis les tables sont purgées."""
	global _recreated_schema
	with sample_connection() as connection:
		check_authorisations(connection)
		if not _recreated_schema:
			reset_database(connection)
			_recreated_schema = True
		purge_database(connection)
		yield connection


@pytest.fixture
def origin_palette(qapp: Any) -> Iterator[None]:
	"""La palette de l'application avant le scénario, remise à la fin : un scénario qui écrit un thème ne le laisse
	pas aux suivants (https://github.com/dascritch/machincast/issues/444)."""
	origin = QPalette(qapp.palette())
	yield
	qapp.setPalette(origin)


SESSION_STATE = (
	("machincast.interface.display", "_disabled_preview"),
	("machincast.interface.preferences", "_current_list"),
	("machincast.interface.preferences", "_retention"),
	("machincast.interface.preferences", "_table_rows"),
	("machincast.interface.preferences", "_waveform_cache"),
	("machincast.interface.preferences", "_blank_cards"),
)
"""Les variables qu'un module de l'interface garde pour la session, que la fenêtre règle à son ouverture : la
pré-écoute désactivée, les préférences. Un scénario de base.feature vérifie qu'aucune ne manque."""
BINARY_STATE = (
	("machincast.shared.week", "_first"),
	("machincast.shared.week", "_day_start"),
)
"""Les réglages qu'un binaire prend de sa configuration à son démarrage, et que l'interface change avec les paramètres
du service : le premier jour de la semaine et le début d'un jour (https://github.com/dascritch/machincast/issues/787)."""


@pytest.fixture(autouse=True)
def no_plugin_left() -> Iterator[None]:
	"""Les plugins qu'un scénario a chargés ne restent pas actifs pour le suivant
	(https://github.com/dascritch/machincast/issues/585)."""
	yield
	plugins.active().points.close()
	plugins._active = plugins.Loaded()


@pytest.fixture(autouse=True)
def session_state(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Chaque état de session de l'interface, et chaque réglage d'un binaire, est remis à la fin du scénario : un
	scénario qui ouvre une fenêtre, ou lance un binaire, ne le laisse pas aux suivants
	(https://github.com/dascritch/machincast/issues/346)."""
	for name, variable in (*SESSION_STATE, *BINARY_STATE):
		module = importlib.import_module(name)
		monkeypatch.setattr(module, variable, getattr(module, variable))


@pytest.fixture(autouse=True)
def administrator_allows(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les paramètres du service s'ouvrent au réglage sans demander polkit, sauf dans les scénarios qui l'éprouvent
	(https://github.com/dascritch/machincast/issues/603), ou ceux d'un module qui déclare TESTS_POLKIT, comme l'œil
	du mot de passe d'une destination de stream (https://github.com/dascritch/machincast/issues/797)."""
	if (request.module.__name__.endswith("test_service_settings_admin")) or (
		getattr(request.module, "TESTS_POLKIT", False)
	):
		return
	from machincast.interface.administrator import Administrator

	monkeypatch.setattr(Administrator, "ask", lambda self: self.decided.emit(True))


@pytest.fixture
def sound_ports() -> SoundPorts:
	"""Le son des écrans : en mémoire, sans GStreamer. Les scénarios qui le vérifient redéfinissent cette fixture dans leur
	module (https://github.com/dascritch/machincast/issues/1015)."""
	return in_memory_sound_ports()

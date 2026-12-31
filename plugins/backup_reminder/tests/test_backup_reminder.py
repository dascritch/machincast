"""Scénarios du rappel des sauvegardes (https://github.com/dascritch/machincast/issues/828).

Ceux des règles (reminder_rules.feature) se jouent sur un dépôt en mémoire et une liste de fichiers du scénario, sans
PostgreSQL. Pour les autres, le plugin chargé répond aux points des plugins du binaire (machincast.plugins.active), et ses
connexions vont à la base de test, jamais à celle de production.
"""

import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import machincast_backup_reminder
import pytest
from machincast_backup_reminder.reminder import Reminder
from machincast_backup_reminder.settings import ReminderSettings
from machincast_backup_reminder.watch import Watch
from PySide6.QtWidgets import QPushButton, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from reminder_doubles import InMemoryReminder
from tests.database_fixtures import configuration_test, sample_configuration_path, sample_database_parameters

from conftest import PLUGIN
from machincast import created_files, database, maintenance, plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface.plugin_banners import Banner, PluginBanners
from machincast.interface.preferences import copy_configuration

FEATURES = PLUGIN / "tests" / "features"
scenarios(str(FEATURES / "reminder_rules.feature"), str(FEATURES / "backup_reminder.feature"))

NOTHING = "rien"


@dataclass
class Context:
	stored: InMemoryReminder = field(default_factory=InMemoryReminder)
	clock: FixedClock = field(default_factory=lambda: FixedClock(datetime(2026, 12, 31, 12).astimezone()))
	paths: list[str] = field(default_factory=list)
	points: list[str] = field(default_factory=list)
	watch: Watch = field(init=False)

	def __post_init__(self) -> None:
		self.watch = Watch(self.stored.opened, self.clock, lambda: self.paths)

	def banners(self) -> list[Banner]:
		return self.watch.banners({})

	def text(self) -> str:
		"""Le seul message du bandeau."""
		(banner,) = self.banners()
		return banner.text.replace("\u00a0", " ")


@pytest.fixture
def context() -> Context:
	return Context()


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]*) »", text)


# ─── Les règles ────────────────────────────────────────────


@given(parsers.parse("l'horloge du rappel au « {instant} »"))
def clock_given(context: Context, instant: str) -> None:
	assert context.clock.now() == datetime.fromisoformat(instant).astimezone()


@given("les fichiers créés par MachinCast :")
def files_given(context: Context, datatable: list[list[str]]) -> None:
	context.paths = [path for (path,) in datatable[1:]]


@given("aucun fichier créé par MachinCast")
def no_file(context: Context) -> None:
	context.paths = []


@given(parsers.parse("un premier rappel après {first:d} jours, et les suivants après {later:d} jours"))
def delays_given(context: Context, first: int, later: int) -> None:
	context.stored.kept = Reminder(first, later)


@given("la base du rappel est injoignable")
def unreachable(context: Context) -> None:
	context.stored.reachable = False


@when("la base du rappel répond de nouveau")
def reachable(context: Context) -> None:
	context.stored.reachable = True


@when("MachinCast exporte la base et les paramètres")
def exported(context: Context) -> None:
	stem = f"/srv/machincast-{context.clock.now():%Y-%m-%dT%H-%M-%S}"
	context.paths = [f"{stem}.sql", f"{stem}.toml"]


@when(parsers.re(r"(?P<days>\d+) jours? passe(nt)?"))
def days_pass(context: Context, days: str) -> None:
	context.clock.advance(timedelta(days=int(days)))


@when("je clique sur « Me le rappeler plus tard » dans le bandeau du rappel")
def later(context: Context) -> None:
	(banner,) = context.banners()
	((label, act),) = banner.buttons
	assert label == "Me le rappeler plus tard"
	act()


@then(parsers.re(r"le bandeau du rappel dit (?P<said>rien|« .+ »)"))
def banner_says(context: Context, said: str) -> None:
	if said == NOTHING:
		assert context.banners() == []
		return
	assert f"({_names(said)[0]})" in context.text()


@then(parsers.re(r"le bandeau du rappel nomme (?P<named>« .+ »)"))
def banner_names(context: Context, named: str) -> None:
	text = context.text()
	for name in _names(named):
		assert name in text


@then(parsers.parse("le bandeau du rappel ne nomme pas « {name} »"))
def banner_does_not_name(context: Context, name: str) -> None:
	assert name not in context.text()


@then(parsers.parse("le journal dit « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in caplog.messages


# ─── La fenêtre ────────────────────────────────────────────


@when("j'ouvre la fenêtre du rappel", target_fixture="window")
def open_window(context: Context, qtbot: QtBot) -> ReminderSettings:
	window = ReminderSettings(context.watch)
	qtbot.addWidget(window)
	return window


@when(parsers.parse("je règle le premier rappel à {first:d} jours, et les suivants à {later:d} jours"))
def set_delays(window: ReminderSettings, first: int, later: int) -> None:
	window.first.setValue(first)
	window.later.setValue(later)


@when("j'enregistre la fenêtre du rappel")
def save(window: ReminderSettings) -> None:
	assert window.save_button.isEnabled()
	window.save_button.click()


@then(parsers.parse("la fenêtre du rappel dit « {database} » pour la base, et « {parameters} » pour les paramètres"))
def window_exports(window: ReminderSettings, database: str, parameters: str) -> None:
	assert (window.database.text(), window.parameters.text()) == (database, parameters)


@then(parsers.parse("la fenêtre du rappel dit « {message} »"))
def window_says(window: ReminderSettings, message: str) -> None:
	assert window.message.text() == message
	assert not window.save_button.isEnabled()


@then(parsers.parse("les délais vont de {shortest:d} à {longest:d} jours"))
def limits(window: ReminderSettings, shortest: int, longest: int) -> None:
	for delay in (window.first, window.later):
		assert (delay.minimum(), delay.maximum()) == (shortest, longest)


@then("« Enregistrer » est grisé")
def save_disabled(window: ReminderSettings) -> None:
	assert not window.save_button.isEnabled()


@then(parsers.parse("les délais enregistrés sont {first:d} et {later:d} jours"))
def kept(context: Context, first: int, later: int) -> None:
	assert (context.stored.kept.first, context.stored.kept.later) == (first, later)


# ─── Dans Machin interface ─────────────────────────────────


class _Plugin:
	"""Un plugin chargé, abonné aux points du binaire, ou qui note seulement ses abonnements."""

	def __init__(self, executable: str, noted: list[str] | None = None) -> None:
		self.context = SimpleNamespace(executable=executable, configuration=configuration_test())
		self.noted = noted

	def on(self, point: str, function: Any) -> None:
		if self.noted is not None:
			self.noted.append(point)
			return
		plugins.active().points.subscribe("backup_reminder", point, function)

	def repository(self, build: Any) -> Any:
		return plugins.opener(self.context, build)  # type: ignore[arg-type]


def _connect() -> Any:
	socket, name = sample_database_parameters()
	return open_connection(socket, name, Role.INTERFACE)


@pytest.fixture
def banner(qtbot: QtBot) -> Iterator[PluginBanners]:
	parent = QWidget()
	qtbot.addWidget(parent)
	yield PluginBanners(parent)
	parent.close()


@given(parsers.parse("le plugin du rappel, sur des points d'essai, dans « {executable} »"))
def noted(context: Context, executable: str) -> None:
	machincast_backup_reminder.register(_Plugin(executable, context.points))  # type: ignore[arg-type]


@then(parsers.re(r"il est abonné à (?P<points>.+)"))
def subscribed(context: Context, points: str) -> None:
	assert context.points == _names(points)


@given("le plugin du rappel, chargé dans Machin interface")
def loaded(empty_database: Any, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Ses connexions vont à la base de test : jamais à la base de production."""
	monkeypatch.setattr(database, "open_connection", lambda _socket, _database, _role: _connect())
	machincast_backup_reminder.register(_Plugin("Machin_interface"))  # type: ignore[arg-type]


@given("aucun export dans la liste des fichiers créés")
def no_export(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
	monkeypatch.setattr(created_files, "LIST", tmp_path / created_files.NAME)


@when("MachinCast exporte la base de test et ses paramètres")
def really_exported(tmp_path: Path) -> None:
	"""Les vrais exports, dont le plugin lit la date dans le nom."""
	configuration = configuration_test()
	tested = replace(configuration.database, production=configuration.database.test)
	maintenance.back_up(replace(configuration, database=tested), tmp_path)
	copy_configuration(sample_configuration_path(), tmp_path)


@when("Machin interface redémarre avec le plugin du rappel")
def restarted() -> None:
	plugins.active().points.forget("backup_reminder")
	machincast_backup_reminder.register(_Plugin("Machin_interface"))  # type: ignore[arg-type]


@when("le bandeau de l'interface se relit")
def refresh(banner: PluginBanners) -> None:
	banner.refresh()


@then(parsers.parse("le bandeau de l'interface propose « {label} »"))
def offers(banner: PluginBanners, label: str) -> None:
	assert [button.text() for button in banner.findChildren(QPushButton)] == [label]


@when(parsers.parse("je clique sur « {label} » dans le bandeau de l'interface"))
def click(banner: PluginBanners, label: str) -> None:
	(button,) = banner.findChildren(QPushButton)
	assert button.text() == label
	button.click()


@then("le bandeau de l'interface est caché")
def hidden(banner: PluginBanners) -> None:
	assert banner.isHidden()

"""Scénarios de la sauvegarde sur un support externe (https://github.com/dascritch/machincast/issues/828).

La commande travaille sur la base de test, désignée comme base de production d'une configuration du scénario
(tests/socle/test_database_maintenance.py) ; le support est un répertoire du scénario. La fenêtre se joue sans base, sur
des supports du scénario, avec une commande imitée.
"""

import dataclasses
import errno
import logging
import os
import re
import shutil
from pathlib import Path
from typing import NamedTuple

import pytest
from PySide6.QtWidgets import QLabel
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import backup, created_files
from machincast.cli import create_analyser
from machincast.configuration import Configuration
from machincast.interface import control, display, external_backup
from machincast.interface.external_backup import ExternalBackupWindow
from tests.doubles.maintenance import InMemoryMaintenance
from tests.interface_steps import Context
from tests.interface_steps import window as main_window
from tests.socle.test_database_maintenance import configuration as maintenance_configuration
from tests.socle.test_database_maintenance import without_dump_pg

scenarios("external_backup.feature")

given("une configuration dont la base de production est la base de test", target_fixture="configuration")(
	maintenance_configuration
)
given("pg_dump absent du poste")(without_dump_pg)


# ─── La commande ───────────────────────────────────────────


@pytest.fixture
def medium(tmp_path: Path) -> Path:
	return tmp_path / "CLE"


@given("le document « Votre installation » de l'équipe", target_fixture="configuration")
def with_document(configuration: Configuration, tmp_path: Path) -> Configuration:
	document = tmp_path / "Votre installation.md"
	document.write_text("Qui appeler : 06 39 98 00 11\n", encoding="utf-8")
	return dataclasses.replace(configuration, interface=dataclasses.replace(configuration.interface, notes=document))


@given("le document « Votre installation » illisible", target_fixture="configuration")
def unreadable_document(configuration: Configuration, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Configuration:
	def refused(source: Path, _copy: Path) -> None:
		raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), str(source))

	monkeypatch.setattr(shutil, "copyfile", refused)
	return with_document(configuration, tmp_path)


@given("un support externe")
def plugged(medium: Path) -> None:
	medium.mkdir()


@given("un support externe, débranché")
def unplugged(medium: Path) -> None:
	assert not medium.exists()


@given("ce support refuse de changer les droits d'un fichier")
def without_rights(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Comme une clé FAT, selon le pilote qui la monte."""

	def refused(*_arguments: object, **_options: object) -> None:
		raise OSError(errno.ENOSYS, os.strerror(errno.ENOSYS))

	monkeypatch.setattr(os, "chmod", refused)


@given("ce support perd les fichiers d'un dossier renommé")
def losing(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Comme le fait un pilote FAT défectueux."""
	monkeypatch.setattr(Path, "rename", lambda _old, new: new.mkdir())


@given(parsers.parse("le dossier « {name} » déjà sur ce support"))
def already_there(medium: Path, name: str) -> None:
	(medium / name).mkdir()
	(medium / name / "gardé.txt").write_text("d'avant\n", encoding="utf-8")


@when("je lance « Machin backup-db --external » sur ce support", target_fixture="code")
def run(
	configuration: Configuration, medium: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> int:
	if configuration.interface.notes is None:
		interface = dataclasses.replace(configuration.interface, notes=medium.parent / "absent.md")
		configuration = dataclasses.replace(configuration, interface=interface)
	configuration.path.write_text('[interface]\nlanguage = "fr"\n', encoding="utf-8")
	monkeypatch.setattr(created_files, "LIST", medium.parent / created_files.NAME)
	analyser = create_analyser(backup.BACKUP_EXECUTABLE, backup.BACKUP_DESCRIPTION)
	backup.backup_options(analyser)
	caplog.set_level(logging.INFO, logger="machincast")
	return backup.run_backup(configuration, analyser.parse_args(["--external", str(medium)]))


@then("la sauvegarde externe réussit")
def succeeded(code: int) -> None:
	assert code == 0


@then("la sauvegarde externe échoue")
def failed(code: int) -> None:
	assert code == 1


def _only_directory(medium: Path) -> Path:
	(directory,) = medium.iterdir()
	return directory


@then(parsers.parse("le support a un seul dossier, « {name} », avec :"))
def content(medium: Path, name: str, datatable: list[list[str]]) -> None:
	directory = _only_directory(medium)
	assert directory.name == name
	assert sorted(file.name for file in directory.iterdir()) == [file for (file,) in datatable[1:]]
	for file in directory.iterdir():
		assert file.stat().st_size > 0


@then(parsers.parse("le support a un seul dossier, « {name} », vide"))
def empty_directory(medium: Path, name: str) -> None:
	directory = _only_directory(medium)
	assert (directory.name, list(directory.iterdir())) == (name, [])


@then("ces fichiers sont inscrits à cette place dans la liste des fichiers de MachinCast, et aucun autre")
def recorded(medium: Path) -> None:
	assert created_files.LIST is not None
	listed = created_files.LIST.read_text(encoding="utf-8").splitlines()
	assert listed == sorted(str(file) for file in _only_directory(medium).iterdir())


@then(parsers.parse("la sauvegarde externe a annoncé « {text} »"))
def announced(medium: Path, caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text.replace("…", str(medium)) in caplog.messages


@then(parsers.re(r"la sauvegarde externe a averti « (?P<text>.+) »$"))
def warned(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in "\n".join(caplog.messages)


@then(parsers.parse("la sauvegarde externe a signalé « {first} » et « {second} »"))
def reported(caplog: pytest.LogCaptureFixture, first: str, second: str) -> None:
	error = caplog.messages[-1]
	assert (first in error) and (second in error), error


@then("la liste des fichiers de MachinCast n'a rien de cette sauvegarde")
def not_recorded() -> None:
	assert created_files.LIST is not None
	assert created_files.LIST.read_text(encoding="utf-8") == ""


@then("le support n'existe toujours pas")
def still_absent(medium: Path) -> None:
	assert not medium.exists()


@then("le dossier déjà là n'a pas changé")
def untouched(medium: Path) -> None:
	kept = next(directory for directory in medium.iterdir() if "en cours" not in directory.name)
	assert [file.read_text(encoding="utf-8") for file in kept.iterdir()] == ["d'avant\n"]


# ─── La fenêtre ────────────────────────────────────────────


class Station(NamedTuple):
	"""Un poste du scénario : où ses supports sont montés, sa base et ce que sa commande note."""

	mounted: Path
	repository: InMemoryMaintenance
	arguments: Path


@pytest.fixture
def station(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Station:
	mounted = tmp_path / "media" / "radio"
	mounted.mkdir(parents=True)
	monkeypatch.setattr(external_backup, "ROOTS", (tmp_path / "media", tmp_path / "absent"))
	monkeypatch.setattr(os.path, "ismount", lambda path: Path(path).parent == mounted)
	return Station(mounted, InMemoryMaintenance(), tmp_path / "arguments")


def _names(text: str) -> list[str]:
	return re.findall(r"« ([^»]*) »", text)


@given(parsers.re(r"les supports montés (?P<names>« .+ »)"))
def mounted(station: Station, names: str) -> None:
	for name in _names(names):
		(station.mounted / name).mkdir()


@given("aucun support monté")
def nothing_mounted(station: Station) -> None:
	assert list(station.mounted.iterdir()) == []


@when(parsers.parse("le support « {name} » est monté"))
def newly_mounted(station: Station, name: str) -> None:
	(station.mounted / name).mkdir()


@given(parsers.re(r"les répertoires de banque (?P<directories>« .+ »)"))
def bank_directories(station: Station, directories: str) -> None:
	station.repository.banks = {"Fil": _names(directories), "Nuit": _names(directories)[:1]}


@given(parsers.parse("une base de {size:d} Mo"))
def sized(station: Station, size: int) -> None:
	station.repository.size = size * 1_000_000


@given("une base plus grosse que la place libre")
def too_big(station: Station) -> None:
	station.repository.size = 10**18


@given("la base de la sauvegarde externe est injoignable")
def unreachable(station: Station) -> None:
	station.repository.error = "connexion refusée"


def _imitate(station: Station, monkeypatch: pytest.MonkeyPatch, *answer: str) -> None:
	"""Un Machin imité, qui note ses arguments et répond comme Machin backup-db."""
	machin = station.arguments.with_name("Machin")
	noted = f'for argument; do echo "$argument"; done >"{station.arguments}"'
	machin.write_text("\n".join(["#!/bin/bash", noted, *answer, ""]), encoding="utf-8")
	machin.chmod(0o755)
	monkeypatch.setattr(control, "MACHIN", machin)


@given("une commande de sauvegarde qui réussit")
def succeeding(station: Station, monkeypatch: pytest.MonkeyPatch) -> None:
	_imitate(station, monkeypatch)


@given(parsers.parse("une commande de sauvegarde qui échoue avec « {error} »"))
def failing(station: Station, monkeypatch: pytest.MonkeyPatch, error: str) -> None:
	_imitate(station, monkeypatch, f"echo '2026-12-31T13:00:00+01:00 {error}' >&2", "exit 1")


@given("une commande de sauvegarde qui dure")
def lasting(station: Station, monkeypatch: pytest.MonkeyPatch) -> None:
	_imitate(station, monkeypatch, f'until [[ -e "{station.arguments}.fin" ]]; do sleep 0.02; done')


@when("la commande de sauvegarde finit")
def ends(station: Station) -> None:
	station.arguments.with_name(station.arguments.name + ".fin").touch()


@when("j'ouvre la fenêtre de la sauvegarde externe", target_fixture="window")
def opened(station: Station, qtbot: QtBot) -> ExternalBackupWindow:
	export = control.Export(None, external_backup.KIND)
	window = ExternalBackupWindow(station.repository, export, None)
	qtbot.addWidget(window)
	window.show()
	return window


@when("la fenêtre de la sauvegarde externe relit les supports")
def reread(window: ExternalBackupWindow) -> None:
	window.reread()


@when(parsers.parse("je choisis le support « {name} »"))
def choose(station: Station, window: ExternalBackupWindow, name: str) -> None:
	window.medium.setCurrentIndex(window.medium.findData(str(station.mounted / name)))


@when("je clique sur « Sauvegarder » dans la sauvegarde externe")
def start(window: ExternalBackupWindow) -> None:
	window.start.click()


@then(parsers.re(r"les supports proposés sont (?P<names>« .+ »), avec leur place libre"))
def offered(window: ExternalBackupWindow, names: str) -> None:
	texts = [window.medium.itemText(index) for index in range(window.medium.count())]
	assert texts == [
		f"{name} — {display.size(mount.free)} libres" for name, mount in zip(_names(names), window.mounts, strict=True)
	]


@then(parsers.parse("le support choisi est « {name} »"))
def chosen(station: Station, window: ExternalBackupWindow, name: str) -> None:
	assert window.medium.currentData() == str(station.mounted / name)


def _said(window: ExternalBackupWindow) -> str:
	return "\n".join(label.text() for label in window.findChildren(QLabel))


@then(parsers.re(r"la fenêtre dit « (?P<text>.+) »$"))
def says(station: Station, window: ExternalBackupWindow, text: str) -> None:
	assert text.replace("…", str(station.mounted / "CLE")) in _said(window)


@then(parsers.re(r"la fenêtre dit bientôt « (?P<text>.+) »$"))
def says_soon(window: ExternalBackupWindow, qtbot: QtBot, text: str) -> None:
	qtbot.waitUntil(lambda: window.progress.text() == text, timeout=5000)


@then(parsers.re(r"la fenêtre demande de copier soi-même (?P<directories>« .+ »)"))
def to_copy(window: ExternalBackupWindow, directories: str) -> None:
	assert "Copiez vous-même ces répertoires ;" in _said(window)
	listed = window.directories
	assert [listed.item(row).text() for row in range(listed.count())] == _names(directories)


@then("la fenêtre avertit que le support contiendra des mots de passe")
def warns(window: ExternalBackupWindow) -> None:
	assert "⚠️ Le support contiendra les mots de passe de vos services." in _said(window)


@then(parsers.parse("la fenêtre propose « {cancel} » et « {start} »"))
def buttons(window: ExternalBackupWindow, cancel: str, start: str) -> None:
	assert (window.cancel.text(), window.start.text()) == (cancel, start)


@then("« Sauvegarder » de la sauvegarde externe est grisé")
def disabled(window: ExternalBackupWindow) -> None:
	assert not window.start.isEnabled()


@then("« Sauvegarder » de la sauvegarde externe est actif")
def enabled(window: ExternalBackupWindow) -> None:
	assert window.start.isEnabled()


@then(parsers.parse("la commande lancée est « backup-db {option} » sur le support « {name} »"))
def launched(station: Station, option: str, name: str) -> None:
	arguments = station.arguments.read_text(encoding="utf-8").splitlines()
	assert arguments == ["backup-db", option, str(station.mounted / name)]


# ─── Dans Machin interface ─────────────────────────────────


@when("je lance la sauvegarde externe, puis ferme sa fenêtre", target_fixture="closed")
def start_then_close(interface: Context) -> ExternalBackupWindow:
	opened = main_window(interface).external_backup
	assert opened is not None
	opened.start.click()
	opened.cancel.click()
	assert opened.isHidden()
	return opened


@then("la même fenêtre est de nouveau là, où « Sauvegarder » est grisé")
def same_window(interface: Context, closed: ExternalBackupWindow) -> None:
	assert main_window(interface).external_backup is closed
	assert closed.isVisible()
	assert not closed.start.isEnabled()


@then("la barre d'état annonce bientôt la fin de la sauvegarde externe")
def end_in_the_status_bar(interface: Context, qtbot: QtBot) -> None:
	bar = main_window(interface).statusBar()
	qtbot.waitUntil(lambda: bar.currentMessage().startswith("Sauvegarde finie."), timeout=5000)

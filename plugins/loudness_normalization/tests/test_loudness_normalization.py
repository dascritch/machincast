"""Scénarios de la normalisation du niveau (https://github.com/dascritch/machincast/issues/43), et de ses règles
(https://github.com/dascritch/machincast/issues/914).

Ceux des règles (level_rules.feature) se jouent sur des sonores en mémoire, sans PostgreSQL. Pour les autres, les sonores
sont en base de test. La diffusion joue au plus vite sur la sortie factice, avec les étapes de tests/broadcast_steps.py ;
le plugin s'abonne à ses points (Bench.points). Machin indexer et les fiches se connectent à la base de test, jamais à
celle de production ; la fenêtre écrit dans un fichier de configuration du scénario.
"""

import dataclasses
import json
import logging
import re
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import machincast_loudness_normalization
import psycopg
import pytest
from level_doubles import InMemoryLevels, unreachable
from machincast_loudness_normalization import gain
from machincast_loudness_normalization.bank_section import BankLevelSection
from machincast_loudness_normalization.gain import sound_gain
from machincast_loudness_normalization.levels_repository import LevelsRepository
from machincast_loudness_normalization.rule import (
	Current,
	Level,
	Measure,
	Own,
	Settings,
	applied,
	overridden,
	read_settings,
)
from machincast_loudness_normalization.section import GROUP, LevelSection
from machincast_loudness_normalization.settings import LevelSettings
from machincast_loudness_normalization.slider import LevelSlider
from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QDialog, QGroupBox, QMainWindow, QVBoxLayout, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.broadcast_steps import Bench, sound
from tests.database_fixtures import configuration_test, sample_database_parameters

from conftest import PLUGIN
from machincast import database, plugins
from machincast.clock import FixedClock
from machincast.database import Role, open_connection
from machincast.interface import expandable
from machincast.interface.bank_card import BankCard
from machincast.interface.bank_ports_postgres import bank_ports
from machincast.interface.sound_card import SoundCard
from machincast.interface.sound_card_ports_postgres import sound_card_ports
from machincast.interface.sound_ports import SoundPorts
from machincast.plugins.on_air import SoundToPlay
from machincast.plugins.points import Points
from machincast.plugins.repository import Opener

scenarios(
	str(PLUGIN / "tests" / "features" / "loudness_normalization.feature"),
	str(PLUGIN / "tests" / "features" / "level_rules.feature"),
)

Connection = psycopg.Connection[tuple[object, ...]]
NAME = re.compile(r"« ([^»]*) »")
CONFIGURATION = """# Le poste de l'antenne
[plugins]
enabled = ["loudness_normalization"]

[dead_air]
duration = 10
"""


@dataclass
class Context:
	stored: InMemoryLevels = field(default_factory=InMemoryLevels)
	open_levels: Opener[LevelsRepository] | None = None
	"""De quoi ouvrir le dépôt en mémoire ; None, celui de stored."""
	sounds: dict[str, int] = field(default_factory=dict)
	"""L'identifiant des sonores en mémoire, par emplacement."""
	settings: dict[str, Any] = field(default_factory=dict)
	points: list[str] = field(default_factory=list)
	sound: int | None = None
	location: str = ""
	connection: Connection | None = None
	section: LevelSection | None = None
	changes: list[None] = field(default_factory=list)
	window: LevelSettings | None = None
	path: Path | None = None
	card: SoundCard | BankCard | None = None
	bank: int | None = None
	bank_section: BankLevelSection | None = None
	progress: list[int] = field(default_factory=list)
	locker: Connection | None = None
	main: QMainWindow | None = None


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.main is not None:
		found.main.close()
	if found.window is not None:
		found.window.close()
	if found.card is not None:
		found.card.close()
	if found.connection is not None:
		found.connection.close()
	if found.locker is not None:
		found.locker.rollback()
		found.locker.close()


class _Plugin:
	"""Un plugin chargé, abonné aux points donnés, ou qui note seulement ses abonnements."""

	def __init__(
		self,
		executable: str,
		settings: dict[str, Any],
		points: Points | None = None,
		noted: list[str] | None = None,
		path: Path | None = None,
	) -> None:
		configuration = configuration_test()
		if path is not None:
			configuration = dataclasses.replace(configuration, path=path)
		self.context = SimpleNamespace(executable=executable, settings=settings, configuration=configuration)
		self.points = (points) or (plugins.active().points)
		self.noted = noted

	def on(self, point: str, function: Any) -> None:
		if self.noted is not None:
			self.noted.append(point)
			return
		self.points.subscribe("loudness_normalization", point, function)

	def repository(self, build: Any) -> Any:
		self.points.repository("loudness_normalization", build)
		return plugins.opener(self.context, build)  # type: ignore[arg-type]


def _register(plugin: _Plugin) -> None:
	machincast_loudness_normalization.register(plugin)  # type: ignore[arg-type]


def _decibels(text: str) -> float | None:
	if text.strip() == "inconnue":
		return None
	return float(text.strip().replace(",", "."))


def _current(context: Context) -> Current:
	found = read_settings(context.settings)
	assert isinstance(found, Settings), found
	return Current(found)


@pytest.fixture
def test_database(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les connexions du plugin vont à la base de test, au rôle demandé : jamais à la base de production."""

	def opened(_socket: object, _database: object, role: Role) -> Connection:
		return open_connection(*sample_database_parameters(), role)

	monkeypatch.setattr(database, "open_connection", opened)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.re(r"les réglages : cible (?P<target>-?\d+) LUFS, plafond (?P<ceiling>-?\d+) dBFS"))
def settings(context: Context, target: str, ceiling: str) -> None:
	context.settings = {"target": int(target), "ceiling": int(ceiling)}


@given(parsers.re(r"les réglages : maximum de dynamique, plafond (?P<ceiling>-?\d+) dBFS"))
def peak_settings(context: Context, ceiling: str) -> None:
	"""https://github.com/dascritch/machincast/issues/677"""
	context.settings = {"mode": "peak", "ceiling": int(ceiling)}


@given(parsers.parse("les propriétés du sonore « {name} » {properties}"))
def sound_properties(empty_database: Connection, name: str, properties: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = %s::jsonb WHERE id = %s", (properties, sound(empty_database, name))
	)


@given(parsers.parse("le sonore « {location} », de propriétés {properties}"))
def stored_sound(empty_database: Connection, context: Context, location: str, properties: str) -> None:
	line = empty_database.execute(
		"INSERT INTO sounds (type, location, state, properties) VALUES ('file', %s, 'active', %s::jsonb) RETURNING id",
		(location, properties),
	).fetchone()
	assert line is not None
	context.sound = int(str(line[0]))
	context.location = location


@given(
	parsers.re(
		r"le sonore en mémoire « (?P<location>[^»]+) »(?:, pas mesuré|, de sonie (?P<loudness>\S+) et de crête"
		r" (?P<peak>[^\s,]+(?:,\d+)?))(?:, ajusté de (?P<manual>\S+) dB)?$"
	)
)
def sound_in_memory(
	context: Context, location: str, loudness: str | None, peak: str | None, manual: str | None
) -> None:
	measured = Measure()
	if (loudness is not None) and (peak is not None):
		measured = Measure(_decibels(loudness), _decibels(peak))
	adjustment = _decibels((manual) or ("0"))
	assert adjustment is not None
	context.sound = context.stored.add_sound(Level(measured, adjustment))
	context.sounds[location] = context.sound
	context.location = location


@given("un stream en mémoire")
def stream_in_memory(context: Context) -> None:
	context.sound = context.stored.add_stream()


@given(
	parsers.re(
		r"la banque en mémoire « (?P<name>[^»]+) »(?:, de sonie visée (?P<target>-\d+))?(?:, de plafond (?P<ceiling>-\d+))?"
		r"(?P<holds>, qui contient ce sonore)?$"
	)
)
def bank_in_memory(context: Context, name: str, target: str | None, ceiling: str | None, holds: str | None) -> None:
	sounds = []
	if holds is not None:
		sounds.append(context.sounds[context.location])
	own = Own(_decibels((target) or ("inconnue")), _decibels((ceiling) or ("inconnue")))
	context.bank = context.stored.add_bank(name, own, sounds)


@given(
	parsers.re(
		r"en mémoire, (?P<count>\d+) sonores mesurés de sonie (?P<loudness>-?\d+) et de crête (?P<peak>-?\d+),"
		r" « m1\.flac » à « m\d+\.flac »$"
	)
)
def measured_in_memory(context: Context, count: str, loudness: str, peak: str) -> None:
	for number in range(1, int(count) + 1):
		sound_in_memory(context, f"m{number}.flac", loudness, peak, None)


@given("la base est injoignable")
def lost_base(context: Context) -> None:
	context.open_levels = unreachable


@given(
	parsers.re(
		r"(?P<count>\d+) sonores mesurés de sonie (?P<loudness>-?\d+) et de crête (?P<peak>-?\d+), « m1\.flac » à « m\d+\.flac »$"
	)
)
def measured_sounds(empty_database: Connection, count: str, loudness: str, peak: str) -> None:
	"""https://github.com/dascritch/machincast/issues/959"""
	for number in range(1, int(count) + 1):
		empty_database.execute(
			"INSERT INTO sounds (type, location, state, properties) VALUES ('file', %s, 'active', %s::jsonb)",
			(f"m{number}.flac", json.dumps({"loudness": {"integrated": float(loudness), "peak": float(peak)}})),
		)


@given(parsers.parse("des lots de {size:d} sonores au plus"))
def batches_of(monkeypatch: pytest.MonkeyPatch, size: int) -> None:
	monkeypatch.setattr(gain, "BATCH", size)


@given(parsers.parse("un délai de verrou de {seconds} seconde"))
def lock_delay(monkeypatch: pytest.MonkeyPatch, seconds: str) -> None:
	monkeypatch.setattr(gain, "LOCK_TIMEOUT", float(seconds.replace(",", ".")))


@given(parsers.parse("une autre transaction qui tient le sonore « {location} »"))
def held_sound(context: Context, location: str) -> None:
	context.locker = open_connection(*sample_database_parameters(), Role.INTERFACE)
	context.locker.execute("SELECT id FROM sounds WHERE location = %s FOR UPDATE", (location,))


@given(parsers.parse("les propriétés de la banque « {name} » {properties}"))
def bank_properties(empty_database: Connection, name: str, properties: str) -> None:
	empty_database.execute("UPDATE banks SET properties = %s::jsonb WHERE internal_name = %s", (properties, name))


@given(
	parsers.re(
		r"la banque « (?P<name>[^»]+) », de propriétés (?P<properties>\{.*\})(?P<holds>, qui contient ce sonore)?$"
	)
)
def stored_bank(empty_database: Connection, context: Context, name: str, properties: str, holds: str | None) -> None:
	line = empty_database.execute(
		"INSERT INTO banks (internal_name, mode, properties) VALUES (%s, 'sequential', %s::jsonb) RETURNING id",
		(name, properties),
	).fetchone()
	assert line is not None
	context.bank = int(str(line[0]))
	if holds is not None:
		empty_database.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)", (context.bank, context.sound)
		)


@given(parsers.parse("le stream « {name} »"))
def stream(empty_database: Connection, context: Context, name: str) -> None:
	line = empty_database.execute(
		"INSERT INTO sounds (type, title, stream_url, state) VALUES ('stream', %s, 'https://flux.exemple/direct',"
		" 'active') RETURNING id",
		(name,),
	).fetchone()
	assert line is not None
	context.sound = int(str(line[0]))


@given("le plugin de la normalisation du niveau, chargé dans Machin player")
def loaded_in_player(bench: Bench, context: Context) -> None:
	if bench.points is None:
		bench.points = Points()
	_register(_Plugin("Machin_player", context.settings, bench.points))


@given("le plugin de la normalisation du niveau, chargé dans Machin indexer")
def loaded_in_indexer(context: Context, test_database: None) -> None:
	_register(_Plugin("Machin_indexer", context.settings))


@given("le plugin de la normalisation du niveau, chargé dans Machin interface")
def loaded_in_interface(context: Context, tmp_path: Path, test_database: None) -> None:
	context.path = tmp_path / "machincast.toml"
	context.path.write_text(CONFIGURATION, encoding="utf-8")
	_register(_Plugin("Machin_interface", context.settings, path=context.path))


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le plugin de la normalisation du niveau s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	_register(_Plugin(executable, context.settings, noted=context.points))


@when("l'audit complet de Machin indexer le mesure")
def detailed(context: Context) -> None:
	assert context.sound is not None
	_notify(context, context.sound, context.location)


@when(parsers.parse("l'audit complet de Machin indexer mesure « {location} »"))
def detailed_named(context: Context, location: str) -> None:
	_notify(context, context.sounds[location], location)


def _notify(context: Context, sound: int, location: str) -> None:
	"""Ce que Machin indexer notifie aux plugins une fois le sonore audité, sa mesure comprise : au plugin chargé, sinon à
	sa seule réponse, sur les sonores en mémoire."""
	data = {"sound": sound, "location": location, "audited": True, "loudness": {}}
	if location in context.sounds:
		gain.detailed(_current(context), (context.open_levels) or (context.stored.opened))(data)
		return
	plugins.active().points.collect("indexer.sound_detailed", data)


@when("j'ouvre la fiche de ce sonore")
def open_card(sound_ports: SoundPorts, context: Context, qtbot: QtBot) -> None:
	context.connection = open_connection(*sample_database_parameters(), Role.INTERFACE)
	context.card = SoundCard(
		sound_card_ports(context.connection, sound_ports),
		context.sound,
		FixedClock(datetime(2026, 10, 14, 20, tzinfo=UTC)),
	)
	qtbot.addWidget(context.card)
	context.card.load()
	context.card.show()
	qtbot.waitExposed(context.card)
	context.section = context.card.findChild(LevelSection, "loudness_normalization")


@when("j'ouvre la fiche de cette banque")
def open_bank_card(context: Context, qtbot: QtBot) -> None:
	context.connection = open_connection(*sample_database_parameters(), Role.INTERFACE)
	context.card = BankCard(
		bank_ports(context.connection), context.bank, FixedClock(datetime(2026, 10, 14, 20, tzinfo=UTC))
	)
	qtbot.addWidget(context.card)
	context.card.load()
	context.bank_section = context.card.findChild(BankLevelSection, "loudness_normalization")


@when("j'enregistre la fiche")
def save_card(context: Context) -> None:
	assert context.card is not None
	assert context.card.save(), context.card.warning.text()


@when("la section « Niveau » de cette banque s'ouvre")
def open_bank_section(context: Context, qtbot: QtBot) -> None:
	context.bank_section = BankLevelSection(context.stored, _current(context))
	qtbot.addWidget(context.bank_section)
	context.bank_section.changed.connect(lambda: context.changes.append(None))
	context.bank_section.read(context.bank)


def _bank_section(context: Context) -> BankLevelSection:
	assert context.bank_section is not None
	return context.bank_section


@when(parsers.re(r"je coche « Sonie visée propre à la banque » et règle son curseur à (?P<value>-?\d+) LUFS"))
def tick_target(context: Context, value: str) -> None:
	section = _bank_section(context)
	section.has_target.setChecked(True)
	section.target.setValue(float(value))


@when("je décoche « Sonie visée propre à la banque »")
def untick_target(context: Context) -> None:
	_bank_section(context).has_target.setChecked(False)


@when("la section de la banque s'enregistre")
def write_bank_section(context: Context) -> None:
	assert context.bank is not None
	_bank_section(context).write(context.bank)


@when("la section « Niveau » de ce sonore s'ouvre")
def open_section(context: Context, qtbot: QtBot) -> None:
	context.section = LevelSection(context.stored, _current(context))
	qtbot.addWidget(context.section)
	context.section.changed.connect(lambda: context.changes.append(None))
	context.section.read(context.sound)


def _section(context: Context) -> LevelSection:
	assert context.section is not None
	return context.section


@when(parsers.re(r"je coche l'ajustement manuel et règle son curseur à (?P<gain>-?[\d,]+) dB"))
def adjust(context: Context, gain: str) -> None:
	value = _decibels(gain)
	assert value is not None
	section = _section(context)
	section.has_adjustment.setChecked(True)
	section.adjustment.setValue(value)


@when("je décoche l'ajustement manuel")
def no_adjustment(context: Context) -> None:
	_section(context).has_adjustment.setChecked(False)


@when("la section s'enregistre")
def write_section(context: Context) -> None:
	assert context.sound is not None
	_section(context).write(context.sound)


def _window(context: Context) -> LevelSettings:
	assert context.window is not None
	return context.window


def _in_memory(context: Context, tmp_path: Path, parent: QWidget | None) -> LevelSettings:
	"""La fenêtre, sur les sonores en mémoire et un fichier de configuration du scénario."""
	context.path = tmp_path / "machincast.toml"
	context.path.write_text(CONFIGURATION, encoding="utf-8")
	context.window = LevelSettings(context.path, _current(context), context.stored.opened, parent)
	context.window.progress.valueChanged.connect(context.progress.append)
	return context.window


@when("j'ouvre la fenêtre du plugin")
def open_window(context: Context, tmp_path: Path, qtbot: QtBot) -> None:
	window = _in_memory(context, tmp_path, None)
	qtbot.addWidget(window)
	window.show()


@when("j'ouvre la fenêtre du plugin chargé")
def open_loaded_window(context: Context, qtbot: QtBot) -> None:
	answers = plugins.active().points.collect_from(
		"loudness_normalization", "interface.plugin_window", {"parent": None}
	)
	assert len(answers) == 1, answers
	window = answers[0]
	assert isinstance(window, LevelSettings), window
	context.window = window
	qtbot.addWidget(window)
	window.show()


@when("j'ouvre la fenêtre du plugin depuis la fenêtre principale")
def open_window_from_main(context: Context, tmp_path: Path, qtbot: QtBot) -> None:
	"""Comme l'interface : la fenêtre du plugin est une boîte de dialogue de la fenêtre principale."""
	context.main = QMainWindow()
	qtbot.addWidget(context.main)
	dialog = QDialog(context.main)
	QVBoxLayout(dialog).addWidget(_in_memory(context, tmp_path, dialog))
	dialog.show()


@when(parsers.re(r"je règle la sonie visée à (?P<target>-?\d+) LUFS et le plafond à (?P<ceiling>-?\d+) dBFS"))
def set_window(context: Context, target: str, ceiling: str) -> None:
	window = _window(context)
	window.target.setValue(float(target))
	window.ceiling.setValue(float(ceiling))


@when(parsers.parse("je choisis le préréglage « {text} »"))
def choose_preset(context: Context, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/677"""
	field = _window(context).preset
	index = field.findText(text)
	assert index >= 0, text
	field.setCurrentIndex(index)
	field.activated.emit(index)


@when("la fenêtre perd la base")
def window_loses_base(context: Context) -> None:
	_window(context).open_levels = unreachable


@when("j'enregistre les réglages du plugin")
def save_window(context: Context, qtbot: QtBot) -> None:
	window = _window(context)
	window.save_button.click()
	qtbot.waitUntil(lambda: not window.is_updating(), timeout=10000)


# ─── Alors ─────────────────────────────────────────────────


@then(
	parsers.re(
		r"un sonore de sonie (?P<integrated>\S+), de crête (?P<peak>\S+), ajusté de (?P<manual>\S+) dB,"
		r" reçoit un gain de (?P<gain>\S+) dB"
	)
)
def rule(context: Context, integrated: str, peak: str, manual: str, gain: str) -> None:
	found = read_settings(context.settings)
	assert isinstance(found, Settings), found
	adjustment = _decibels(manual)
	assert adjustment is not None
	measured = Measure(_decibels(integrated), _decibels(peak))
	assert applied(found, measured, adjustment) == _decibels(gain)


@then(parsers.re(r"les réglages (?P<written>.+) sont refusés : « (?P<reason>.+) »$"))
def refused(written: str, reason: str) -> None:
	section: dict[str, Any] = {"target": -23, "ceiling": -1}
	if written == "cible « fort »":
		section["target"] = "fort"
	if written == "mode « fort »":
		section["mode"] = "fort"
	found = re.fullmatch(r"(cible|plafond) (-?\d+)", written)
	if found is not None:
		section[{"cible": "target", "plafond": "ceiling"}[found.group(1)]] = int(found.group(2))
	assert read_settings(section) == reason


@then(parsers.parse("il s'abonne seulement à {points}"))
def subscribed(context: Context, points: str) -> None:
	assert context.points == NAME.findall(points)


@then(parsers.re(r"la voie de « (?P<name>[^»]+) »(?:, pas encore mesuré,)? joue avec un gain de (?P<gain>-?\d+) dB"))
def track_gain(bench: Bench, name: str, gain: str) -> None:
	assert bench.engine is not None
	track = bench.engine.played_list[str(bench.files[name])]
	assert track.gain == float(gain)


@then(parsers.parse("le journal dit « {text} »"))
def journal(caplog: pytest.LogCaptureFixture, text: str) -> None:
	found = []
	for record in caplog.records:
		if (record.levelno >= logging.ERROR) and (record.getMessage() == text):
			found.append(record)
	assert found != [], caplog.records


@then("le gain répondu pour un sonore de sonie -17 est nul")
def no_gain() -> None:
	measured = {"loudness": {"integrated": -17.0, "peak": -3.0}}
	sound = SoundToPlay(sound=1, bank=None, event=1, stream=False, properties=measured, bank_properties={})
	assert sound_gain(Current())(sound) is None


@then(parsers.parse("les propriétés du sonore « {location} » sont {expected}"))
def stored_named(empty_database: Connection, location: str, expected: str) -> None:
	line = empty_database.execute("SELECT properties FROM sounds WHERE location = %s", (location,)).fetchone()
	assert line is not None
	assert line[0] == json.loads(expected)


@then(parsers.parse("ses propriétés sont {expected}"))
def stored(empty_database: Connection, context: Context, expected: str) -> None:
	line = empty_database.execute("SELECT properties FROM sounds WHERE id = %s", (context.sound,)).fetchone()
	assert line is not None
	assert line[0] == json.loads(expected)


@then(parsers.re(r"le log a l'incident « (?P<kind>[^»]+) » : « (?P<message>.+) »$"))
def incident(request: pytest.FixtureRequest, context: Context, kind: str, message: str) -> None:
	found: list[Any] = context.stored.incidents
	if context.sounds == {}:
		query = "SELECT kind, message, sound_id FROM log WHERE level = 'incident'"
		found = request.getfixturevalue("empty_database").execute(query).fetchall()
	assert found == [(kind, message, context.sound)], found


@then("le log n'a aucun incident")
def no_incident(context: Context) -> None:
	assert context.stored.incidents == []


@then(parsers.re(r"il est ajusté de (?P<manual>\S+) dB, de gain rangé (?P<given>\S+) dB$"))
def level_stored(context: Context, manual: str, given: str) -> None:
	named_level_stored(context, context.location, manual, given)


@then(parsers.re(r"« (?P<location>[^»]+) » est ajusté de (?P<manual>\S+) dB, de gain rangé (?P<given>\S+) dB$"))
def named_level_stored(context: Context, location: str, manual: str, given: str) -> None:
	sound = context.sounds[location]
	found = (context.stored.level(sound).manual, context.stored.applied.get(sound, 0.0))
	assert found == (_decibels(manual), _decibels(given))


@then(parsers.parse("elle ne parle pas de la banque « {name} », qui suit les réglages du plugin"))
def bank_not_shown(context: Context, name: str) -> None:
	assert name not in _section(context).applied.text()


@then("elle ne montre pas son encart")
def section_without_group(context: Context) -> None:
	assert _section(context).group.isHidden()


@then(parsers.parse("la banque a une sonie visée de {target:d} LUFS"))
def bank_target(context: Context, target: int) -> None:
	assert context.bank is not None
	assert context.stored.own(context.bank) == Own(float(target))


@then("la banque n'a pas de réglages propres")
def bank_without_own(context: Context) -> None:
	assert context.bank is not None
	assert context.stored.own(context.bank) == Own()


@then(parsers.parse("elle montre « {text} »"))
def shows(context: Context, text: str) -> None:
	section = _section(context)
	lines = [section.measure.text(), *section.applied.text().split("\n")]
	assert text in lines, lines


@then(
	parsers.re(
		r"l'ajustement manuel est (?P<state>coché|décoché), son curseur (?:grisé )?à « (?P<shown>[^»]+) »,"
		r" au plus (?P<highest>-?[\d,]+) dB"
	)
)
def adjustment(context: Context, state: str, shown: str, highest: str) -> None:
	section = _section(context)
	ticked = state == "coché"
	assert section.has_adjustment.isChecked() == ticked
	assert section.adjustment.isEnabled() == ticked
	assert section.adjustment.value_label.text() == shown
	assert section.adjustment.maximum() == _decibels(highest)


@then("la fiche est modifiée")
def modified(context: Context) -> None:
	assert context.changes != []


@then(
	parsers.re(
		r"la sonie visée et le plafond sont des curseurs, à (?P<target>-?[\d,]+) LUFS et (?P<ceiling>-?[\d,]+) dBFS"
	)
)
def window_values(context: Context, target: str, ceiling: str) -> None:
	window = _window(context)
	assert isinstance(window.target, LevelSlider)
	assert isinstance(window.ceiling, LevelSlider)
	assert (window.target.value(), window.ceiling.value()) == (_decibels(target), _decibels(ceiling))


@then(
	parsers.re(
		r"dans une banque de sonie visée (?P<target>-?\d+) LUFS, un sonore de sonie (?P<integrated>-?\d+), de crête"
		r" (?P<peak>-?\d+), reçoit un gain de (?P<gain>-?\d+) dB"
	)
)
def bank_rule(context: Context, target: str, integrated: str, peak: str, gain: str) -> None:
	found = read_settings(context.settings)
	assert isinstance(found, Settings), found
	own = overridden(found, Own(float(target)))
	assert applied(own, Measure(float(integrated), float(peak)), 0.0) == float(gain)


@then(parsers.re(r"le préréglage est « (?P<shown>[^»]+) »(?:, parmi (?P<offered>.+))?$"))
def preset_shown(context: Context, shown: str, offered: str | None) -> None:
	field = _window(context).preset
	assert field.currentText() == shown
	if offered is not None:
		texts = []
		for index in range(field.count()):
			texts.append(field.itemText(index))
		assert texts == re.findall(r"« ([^»]+) »", offered)


@then(parsers.re(r"la sonie visée est cochée, à (?P<target>-?[\d,]+) LUFS"))
def target_ticked(context: Context, target: str) -> None:
	window = _window(context)
	assert window.has_target.isChecked()
	assert window.target.isEnabled()
	assert window.target.value() == _decibels(target)


@then("la sonie visée est décochée, son curseur grisé")
def target_unticked(context: Context) -> None:
	window = _window(context)
	assert not window.has_target.isChecked()
	assert not window.target.isEnabled()


@then("la fenêtre est assez large pour lire ses textes")
def wide(context: Context) -> None:
	window = _window(context)
	assert window.minimumWidth() >= window.fontMetrics().averageCharWidth() * 60


def _group(context: Context) -> QGroupBox:
	assert context.card is not None
	found = context.card.findChild(QGroupBox, GROUP)
	assert isinstance(found, QGroupBox)
	return found


@then("l'encart « Niveau » est juste sous l'encart « Fichier », replié, et se déplie d'un clic sur son titre")
def below_file(context: Context, qtbot: QtBot) -> None:
	assert isinstance(context.card, SoundCard)
	group = _group(context)
	ui = context.card.ui
	assert ui.left_column.indexOf(group) == ui.left_column.indexOf(ui.file_group) + 1
	content = group.findChild(QWidget, expandable.CONTENT)
	assert content is not None
	assert not content.isVisible()
	qtbot.mouseClick(group, Qt.MouseButton.LeftButton, pos=QPoint(12, 4))
	assert content.isVisible()


@then("la section du plugin est cachée")
def section_hidden(context: Context) -> None:
	assert context.card is not None
	found = context.card.findChild(LevelSection, "loudness_normalization")
	assert isinstance(found, LevelSection)
	assert found.isHidden()


@then("l'encart « Niveau » est caché")
def group_hidden(context: Context) -> None:
	assert _group(context).isHidden()


@then(parsers.re(r"« (?P<label>[^»]+) » est décochée, son curseur grisé sur « (?P<shown>[^»]+) »"))
def unticked(context: Context, label: str, shown: str) -> None:
	_bank_setting(context, label, shown, ticked=False)


@then(parsers.re(r"« (?P<label>[^»]+) » est cochée, son curseur sur « (?P<shown>[^»]+) »"))
def ticked(context: Context, label: str, shown: str) -> None:
	_bank_setting(context, label, shown, ticked=True)


def _bank_setting(context: Context, label: str, shown: str, *, ticked: bool) -> None:
	section = _bank_section(context)
	box, slider = section.has_target, section.target
	if label == "Plafond de crête propre à la banque":
		box, slider = section.has_ceiling, section.ceiling
	assert box.text() == label
	assert (box.isChecked(), slider.isEnabled()) == (ticked, ticked)
	assert slider.value_label.text() == shown


def _bank_content(context: Context) -> tuple[QGroupBox, QWidget]:
	group = _bank_section(context).group
	content = group.findChild(QWidget, expandable.CONTENT)
	assert content is not None
	return group, content


@then("son encart « Niveau » est déplié, et se replie d'un clic sur son titre")
def bank_expanded(context: Context, qtbot: QtBot) -> None:
	group, content = _bank_content(context)
	assert not content.isHidden()
	qtbot.mouseClick(group, Qt.MouseButton.LeftButton, pos=QPoint(12, 4))
	assert content.isHidden()


@then("son encart « Niveau » est replié")
def bank_collapsed(context: Context) -> None:
	_group, content = _bank_content(context)
	assert content.isHidden()


@then(parsers.parse("les propriétés de la banque sont {expected}"))
def bank_stored(empty_database: Connection, context: Context, expected: str) -> None:
	line = empty_database.execute("SELECT properties FROM banks WHERE id = %s", (context.bank,)).fetchone()
	assert line is not None
	assert line[0] == json.loads(expected)


@then(
	parsers.re(
		r"la barre de progression de la fenêtre, sous « (?P<text>[^»]+) », est passée par (?P<values>[\d, ]+) sur (?P<total>\d+)$"
	)
)
def progressed(context: Context, text: str, values: str, total: str) -> None:
	"""https://github.com/dascritch/machincast/issues/959"""
	window = _window(context)
	assert window.progress_label.text() == text
	assert window.progress.maximum() == int(total)
	assert [value for value in context.progress if value > 0] == [int(value) for value in values.split(", ")]


@then(parsers.parse("le bouton « Enregistrer » de la fenêtre est {state}"))
def save_state(context: Context, state: str) -> None:
	assert _window(context).save_button.isEnabled() == (state == "disponible")


@then(parsers.parse("la barre d'état de la fenêtre principale dit « {text} »"))
def status_bar(context: Context, text: str) -> None:
	assert context.main is not None
	assert context.main.statusBar().currentMessage() == text


@then("la fenêtre s'est fermée")
def closed(context: Context) -> None:
	assert not _window(context).isVisible()


@then("la fenêtre est restée ouverte, son bouton « Enregistrer » disponible")
def stayed_open(context: Context) -> None:
	window = _window(context)
	assert (window.isVisible()) and (window.save_button.isEnabled())


@then(parsers.parse("le message de la fenêtre commence par « {text} »"))
def window_message_starts(context: Context, text: str) -> None:
	assert _window(context).message.text().startswith(text), _window(context).message.text()


@then(parsers.parse("le message de la fenêtre dit « {text} »"))
def window_message(context: Context, text: str) -> None:
	assert _window(context).message.text() == text


@then("le fichier de configuration a gardé son commentaire et ses autres sections")
def kept(context: Context) -> None:
	assert context.path is not None
	written = context.path.read_text(encoding="utf-8")
	assert written.startswith('# Le poste de l\'antenne\n[plugins]\nenabled = ["loudness_normalization"]\n'), written
	assert "[dead_air]\nduration = 10\n" in written, written


@then(
	parsers.re(r"sa section \[plugins.loudness_normalization\] est target (?P<target>\S+), ceiling (?P<ceiling>\S+)$")
)
def section_written(context: Context, target: str, ceiling: str) -> None:
	assert context.path is not None
	written = tomllib.loads(context.path.read_text(encoding="utf-8"))
	assert written["plugins"]["loudness_normalization"] == {"target": float(target), "ceiling": float(ceiling)}


@then(parsers.re(r'sa section \[plugins.loudness_normalization\] est mode "peak", ceiling (?P<ceiling>\S+)$'))
def peak_section_written(context: Context, ceiling: str) -> None:
	"""https://github.com/dascritch/machincast/issues/677"""
	assert context.path is not None
	written = tomllib.loads(context.path.read_text(encoding="utf-8"))
	assert written["plugins"]["loudness_normalization"] == {"mode": "peak", "ceiling": float(ceiling)}


@then(parsers.parse("la fiche d'un sonore de sonie -20 montre aussitôt un gain automatique de {gain} dB"))
def card_now(empty_database: Connection, context: Context, qtbot: QtBot, gain: str) -> None:
	stored_sound(empty_database, context, "mesuré.flac", '{"loudness": {"integrated": -20.0, "peak": -30.0}}')
	context.connection = open_connection(*sample_database_parameters(), Role.INTERFACE)
	answers = plugins.active().points.collect("interface.sound_card", {"parent": None}, context.connection)
	assert len(answers) == 1, answers
	section = answers[0][1]
	assert isinstance(section, LevelSection)
	qtbot.addWidget(section)
	with context.connection.transaction():
		section.read(context.sound)
	assert f"automatique {gain} dB" in section.applied.text(), section.applied.text()

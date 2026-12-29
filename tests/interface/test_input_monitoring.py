"""Scénarios du VU-mètre et de la pré-écoute de chaque entrée audio, dans les Paramètres du service
(https://github.com/dascritch/machincast/issues/624).

Les Paramètres du service s'affichent sur une sortie choisie ; sur la sortie factice, une entrée donne le signal de
test du moniteur de l'antenne, et la pré-écoute joue sur la sortie factice.
"""

import socket
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from typing import Any

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QHeaderView, QPushButton, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from shiboken6 import isValid

from machincast import audio, service
from machincast.antenna_port import input_source
from machincast.configuration import DUMMY, Audio, AudioInput, Crossfades
from machincast.devices import Device
from machincast.interface.audio_inputs import LEVEL, NAME, AudioInputs, InputLevel
from machincast.interface.playback_gstreamer import GStreamerPlayback, GStreamerPlaybacks
from machincast.interface.preferences import SERVICE, PreferencesWindow, Settings
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.vu_meter import VuMeter
from machincast.listening.level_gstreamer import GStreamerLevels
from tests.doubles.sound_ports import cards_of, in_memory_sound_ports

scenarios("input_monitoring.feature")

PREVIEW = "preecoute-factice"
WAIT = 5000
"""Millisecondes laissées à un VU-mètre pour montrer sa modulation."""


@pytest.fixture
def sound_ports() -> SoundPorts:
	"""Ces scénarios écoutent le signal de test, par GStreamer."""
	return replace(in_memory_sound_ports(), levels=GStreamerLevels(), playback=GStreamerPlaybacks())


@dataclass
class Shown:
	sound_ports: SoundPorts
	window: PreferencesWindow | None = None
	parent: QWidget | None = None
	sockets: list[socket.socket] = field(default_factory=list)
	source: Any = None
	"""La source de l'entrée du scénario."""


@pytest.fixture
def shown(qtbot: QtBot, sound_ports: SoundPorts) -> Iterator[Shown]:
	found = Shown(sound_ports)
	yield found
	if (found.window is not None) and (isValid(found.window)):
		block = found.window.inputs
		if block is not None:
			block.halt()
		found.window.close()
	for connection in found.sockets:
		connection.close()


def _block(shown: Shown) -> AudioInputs:
	assert shown.window is not None
	assert shown.window.inputs is not None
	return shown.window.inputs


def _level(shown: Shown, name: str) -> InputLevel:
	block = _block(shown)
	for row in range(block.table.rowCount()):
		cell = block.table.item(row, NAME)
		if (cell is not None) and (cell.text() == name):
			level = block.levels()[row]
			return level
	raise AssertionError(name)


def _button(shown: Shown, text: str) -> QPushButton:
	block = _block(shown)
	assert block.pre_listen.text() == text, block.pre_listen.text()
	return block.pre_listen


# ─── Étant donné ───────────────────────────────────────────


@given("les entrées de carte son du poste :")
def station_inputs(sound_ports: SoundPorts, monkeypatch: pytest.MonkeyPatch, datatable: list[list[str]]) -> None:
	found = cards_of(sound_ports).audio_inputs
	for identifier, name in datatable[1:]:
		found.append(Device(identifier.strip(), name.strip()))
	# L'adaptateur des niveaux cherche lui-même l'entrée parmi celles du poste.
	monkeypatch.setattr(audio, "input_devices", lambda _output: list(found))


@given(parsers.parse("le service de diffusion n'a pas l'entrée « {device} »"))
def not_reserved(sound_ports: SoundPorts, device: str) -> None:
	found = cards_of(sound_ports).audio_inputs
	for index, seen in enumerate(found):
		found[index] = replace(seen, reserved=seen.identifier != device)


@given("le PipeWire du service qui répond")
def service_pipewire(monkeypatch: pytest.MonkeyPatch, shown: Shown) -> None:
	def connected() -> socket.socket:
		ours, _theirs = socket.socketpair()
		shown.sockets += [ours, _theirs]
		return ours

	monkeypatch.setattr(service, "connect_pipewire", connected)


# ─── Quand ─────────────────────────────────────────────────


@when(
	parsers.re(
		r"les Paramètres du service s'affichent, sur la sortie « (?P<output>[^»]+) », avec l'entrée « (?P<name>[^»]+) »"
		r" sur « (?P<device>[^»]+) »(?P<dummy>, et la pré-écoute sur la sortie factice)?$"
	)
)
def show_settings(qtbot: QtBot, shown: Shown, output: str, name: str, device: str, dummy: str | None) -> None:
	preview = PREVIEW
	if dummy is not None:
		preview = DUMMY
	settings = Settings(Crossfades(), "alsa_output.usb-antenne", preview, inputs=(AudioInput(device, name),))
	shown.parent = QWidget()
	qtbot.addWidget(shown.parent)
	shown.window = PreferencesWindow(settings, output, shown.parent, kind=SERVICE, sound_ports=shown.sound_ports)  # type: ignore[arg-type]
	shown.window.ui.pages.setCurrentWidget(shown.window.ui.page_audio)
	shown.window.show()
	qtbot.waitExposed(shown.window)


@when("la fenêtre se ferme")
def close(shown: Shown) -> None:
	assert shown.window is not None
	shown.window.reject()


@when(parsers.parse("je choisis la ligne « {name} »"))
def choose(shown: Shown, name: str) -> None:
	block = _block(shown)
	for row in range(block.table.rowCount()):
		cell = block.table.item(row, NAME)
		if (cell is not None) and (cell.text() == name):
			block.table.setCurrentCell(row, NAME)


@when(parsers.parse("je clique sur « {text} »"))
def click(qtbot: QtBot, shown: Shown, text: str) -> None:
	qtbot.mouseClick(_button(shown, text), Qt.MouseButton.LeftButton)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le VU-mètre de « {name} » montre bientôt sa modulation"))
def modulation(qtbot: QtBot, shown: Shown, name: str) -> None:
	level = _level(shown, name)
	qtbot.waitUntil(lambda: level.meter.levels != [], timeout=WAIT)
	assert level.meter.isVisible()
	assert not level.unavailable.isVisible()


@then(parsers.parse("le VU-mètre de « {name} » n'écoute plus son entrée"))
def not_listening(shown: Shown, name: str) -> None:
	assert not _level(shown, name).monitor.active()


@then(parsers.parse("à la place du VU-mètre de « {name} », le bloc dit « {text} »"))
def unavailable(qtbot: QtBot, shown: Shown, name: str, text: str) -> None:
	level = _level(shown, name)
	qtbot.waitUntil(lambda: level.unavailable.isVisible(), timeout=WAIT)
	assert level.unavailable.text() == text
	assert not level.meter.isVisible()


@then(parsers.re(r"« Pré-écoute » est inactif(?:, avec l'infobulle « (?P<tip>[^»]+) »)?$"))
def pre_listen_inactive(shown: Shown, tip: str | None) -> None:
	button = _block(shown).pre_listen
	assert not button.isEnabled()
	if tip is not None:
		assert button.toolTip() == tip


@then(parsers.parse("l'entrée « {device} » s'écoute sur la sortie de pré-écoute « {preview} », jamais à l'antenne"))
def heard(shown: Shown, device: str, preview: str) -> None:
	player = _block(shown).preview_player
	assert player.active()
	assert player.device == device
	assert isinstance(player.playback, GStreamerPlayback)
	sinks: list[Any] = []
	player.playback.pipeline.iterate_sinks().foreach(sinks.append)
	assert len(sinks) == 1
	factory = sinks[0].get_factory()
	assert factory is not None
	# Sur la sortie factice, la pré-écoute joue sur la sortie factice : celle de la pré-écoute, pas l'antenne.
	assert factory.get_name() == audio.PLUGINS["dummy"].factory
	assert player.listening.preview == preview
	assert player.listening.device is None


@then(parsers.parse("le bouton s'appelle « {text} »"))
def button_text(shown: Shown, text: str) -> None:
	assert _block(shown).pre_listen.text() == text


@then("aucune entrée ne s'écoute")
def nothing_heard(shown: Shown) -> None:
	assert not _block(shown).preview_player.active()


@then(
	parsers.parse(
		"la source de l'entrée « {device} » sur la sortie « {output} » est pipewiresrc, sur ce périphérique, par le"
		" PipeWire du service"
	)
)
def service_source(shown: Shown, device: str, output: str) -> None:
	block = input_source(Audio(output=output, device=None, preview=PREVIEW), device)  # type: ignore[arg-type]
	elements: list[Any] = []
	block.iterate_elements().foreach(elements.append)
	found = []
	for element in elements:
		if element.get_factory().get_name() == "pipewiresrc":
			found.append(element)
	(source,) = found
	assert source.get_property("target-object") == device
	assert source.get_property("fd") == shown.sockets[0].fileno()
	properties = source.get_property("stream-properties")
	for key in ("node.dont-fallback", "node.dont-move"):
		assert properties.get_value(key) is True, key
	shown.source = source


@then("cette source n'attend pas une entrée qui manque : son écoute se referme, et se réessaie")
def not_waiting(shown: Shown) -> None:
	assert not shown.source.get_property("stream-properties").has_field("node.linger")


@then(parsers.parse("la ligne de « {name} » montre ce message en entier, même dans une colonne étroite"))
def whole_message(qtbot: QtBot, shown: Shown, name: str) -> None:
	block, level = _block(shown), _level(shown, name)
	row = block.levels().index(level)

	def whole() -> bool:
		label = level.unavailable
		return label.height() >= label.heightForWidth(label.width())

	qtbot.waitUntil(whole, timeout=WAIT)
	wide = block.table.rowHeight(row)
	block.table.horizontalHeader().setSectionResizeMode(LEVEL, QHeaderView.ResizeMode.Fixed)
	block.table.setColumnWidth(LEVEL, 90)
	qtbot.waitUntil(lambda: (block.table.rowHeight(row) > wide) and (whole()), timeout=WAIT)


@then(parsers.parse("dans un formulaire qui n'étire que les champs qui le demandent, {which} prend toute la largeur"))
def full_width(qtbot: QtBot, sound_ports: SoundPorts, which: str) -> None:
	place = QWidget()
	qtbot.addWidget(place)
	form = QFormLayout(place)
	form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.ExpandingFieldsGrow)
	shown = {
		"le VU-mètre d'une entrée": InputLevel(None, "", place, level_port=sound_ports.levels),
		"un VU-mètre couché, sans son cadre": VuMeter(place),
	}[which]
	form.addRow("Niveau", shown)
	place.resize(600, 80)
	place.show()
	qtbot.waitExposed(place)
	assert shown.geometry().right() >= place.width() - form.contentsMargins().right() - 1

"""Scénarios du VU-mètre de la sortie d'antenne (https://github.com/dascritch/machincast/issues/24).

Les étapes de la fenêtre sont dans tests/interface_steps.py, celles de la pré-écoute dans
tests/preview_steps.py. Sur la sortie factice, le port de monitoring est un signal de test de GStreamer, que le
scénario choisit (monitor.DUMMY_SIGNAL).
"""

import itertools
import re
import subprocess
import threading
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import psycopg
import pytest
from PySide6.QtCore import QEvent, QObject, QRectF, Qt
from PySide6.QtDBus import QDBusConnection, QDBusMessage
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QApplication, QLabel
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import antenna_port, service, service_mixer
from machincast.antenna_port import monitor_source
from machincast.configuration import Audio
from machincast.interface import binding, card_level, default_screen, icons, monitor, playback_gstreamer, screen_saver
from machincast.interface.monitor import Monitor
from machincast.interface.playback_gstreamer import GStreamerPlayback, GStreamerPlaybacks
from machincast.interface.playback_port import Destination
from machincast.interface.preview import PreviewWindow
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.vu_meter import VuMeter
from machincast.listening import level_gstreamer, states
from machincast.listening.level_gstreamer import GStreamerLevels, GStreamerListening
from machincast.listening.level_reading import Reading, reading
from tests.doubles.levels import InMemoryLevels
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.interface_steps import Context, actions, window
from tests.menu_steps import same_icon
from tests.preview_steps import SIGNALS, home, preview_window
from tests.waiting import quiet

scenarios("vu_meter.feature")

Connection = psycopg.Connection[tuple[object, ...]]

DELAY = 5000


@pytest.fixture
def sound_ports() -> SoundPorts:
	"""Ces scénarios écoutent le signal de test, par GStreamer."""
	return replace(in_memory_sound_ports(), levels=GStreamerLevels(), playback=GStreamerPlaybacks())


class Pendulum:
	"""Une horloge fictive, en secondes, pour le moniteur et le VU-mètre."""

	def __init__(self) -> None:
		self.instant = 0.0

	def __call__(self) -> float:
		return self.instant


def decibels(text: str) -> list[float]:
	"""« -10, -1,1 » : un niveau par canal, à la virgule décimale."""
	decibels = []
	for value in text.split(", "):
		decibels.append(float(value.replace(",", ".")))
	return decibels


def lines(datatable: list[list[str]]) -> list[dict[str, str]]:
	header, *rest = datatable
	lines = []
	for line in rest:
		lines.append(dict(zip(header, line, strict=True)))
	return lines


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.re(r"le blanc de l'antenne constaté après (?P<duration>une demi-seconde|5 secondes)"))
def dead_air_notes(monkeypatch: pytest.MonkeyPatch, duration: str) -> None:
	monkeypatch.setattr(monitor, "DEAD_AIR_DURATION", {"une demi-seconde": 0.5, "5 secondes": 5.0}[duration])


@given("une station qui a déjà un événement")
def station_with_event(empty_database: Connection) -> None:
	"""Sans événement, l'invitation couvre et désactive l'onglet Antenne, VU-mètre compris
	(https://github.com/dascritch/machincast/issues/882)."""
	empty_database.execute(
		"INSERT INTO events (internal_name, priority) VALUES ('Fil de jour', 'background_programming')"
	)


@given("un moniteur de l'antenne, à l'horloge fictive", target_fixture="pendulum")
def fictitious_monitor(qtbot: QtBot) -> tuple[Pendulum, Monitor]:
	pendulum = Pendulum()
	return pendulum, Monitor(None, clock=pendulum, level_port=InMemoryLevels())


@given("un VU-mètre, à l'horloge fictive", target_fixture="pendulum")
def fictitious_vu_meter(qtbot: QtBot) -> tuple[Pendulum, VuMeter]:
	pendulum = Pendulum()
	vu_meter = VuMeter(clock=pendulum)
	qtbot.addWidget(vu_meter)
	return pendulum, vu_meter


@given(
	parsers.re(
		r"la carte de l'antenne, au PipeWire du service, à (?P<percent>\d+) %, (?P<muted>en sourdine|sans sourdine)"
	),
	target_fixture="card",
)
def service_card_at(monkeypatch: pytest.MonkeyPatch, percent: str, muted: str) -> dict[str, bool]:
	card = {"muted": muted == "en sourdine"}
	monkeypatch.setattr(card_level, "REREAD", 100)
	monkeypatch.setattr(default_screen, "service_card", lambda _audio: "carte-1")
	monkeypatch.setattr(service_mixer, "level", lambda _name: service_mixer.Level(int(percent) / 100, card["muted"]))
	return card


@given(parsers.parse("le PipeWire du service {presence}"))
def service_pipewire(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, presence: str) -> None:
	monkeypatch.setattr(service, "pipewire_socket", lambda: {"présent": tmp_path, "absent": None}[presence])


# ─── Quand ─────────────────────────────────────────────────


@when("la sourdine de la carte est levée ailleurs")
def unmuted(card: dict[str, bool]) -> None:
	card["muted"] = False


@when("le VU-mètre de l'antenne se met en pause")
def paused_meter(interface: Context) -> None:
	home(interface).monitor.pause()


@when(parsers.parse("le signal de test « {signal} » remplace celui de l'antenne factice"))
def reinstate(monkeypatch: pytest.MonkeyPatch, signal: str) -> None:
	monkeypatch.setattr(antenna_port, "DUMMY_SIGNAL", SIGNALS[signal])


@when("je clique sur le VU-mètre de l'antenne")
def click(interface: Context, qtbot: QtBot) -> None:
	qtbot.mouseClick(home(interface).vu_meter, Qt.MouseButton.LeftButton)


@when("je double-clique sur le VU-mètre de l'antenne")
def double_click(interface: Context, qtbot: QtBot) -> None:
	qtbot.mouseDClick(home(interface).vu_meter, Qt.MouseButton.LeftButton)


class Sizes(QObject):
	"""Les hauteurs de la fenêtre de pré-écoute, depuis qu'elle s'est montrée."""

	def __init__(self) -> None:
		super().__init__()
		self.heights: list[int] = []

	def eventFilter(self, watched: QObject, event: QEvent) -> bool:
		if (isinstance(watched, PreviewWindow)) and (event.type() in (QEvent.Type.Show, QEvent.Type.Resize)):
			if event.type() == QEvent.Type.Show:
				self.heights.clear()
			self.heights.append(watched.height())
		return False


@when("je double-clique sur le VU-mètre de l'antenne, en notant les tailles de la pré-écoute", target_fixture="sizes")
def noted(interface: Context, qtbot: QtBot) -> Iterator[Sizes]:
	application = QApplication.instance()
	assert application is not None
	sizes = Sizes()
	application.installEventFilter(sizes)
	double_click(interface, qtbot)
	yield sizes
	application.removeEventFilter(sizes)


@then("la pré-écoute n'a pas changé de taille depuis qu'elle s'est montrée")
def same_size(interface: Context, qtbot: QtBot, sizes: Sizes) -> None:
	quiet(qtbot, 200, reason="la disposition est faite")
	opened = preview_window(interface)
	assert opened.live_wave.isVisible()
	assert sizes.heights == [opened.height()]


@when("l'invitation d'une station sans événement s'affiche, puis s'efface")
def invitation(interface: Context) -> None:
	for empty in (True, False):
		home(interface).show_empty(empty=empty)


@when(
	parsers.parse("je construis le port de monitoring de la sortie « {output} », périphérique « {device} »"),
	target_fixture="port",
)
def build(output: str, device: str) -> object:
	return monitor_source(Audio(output, device, "casque"))  # type: ignore[arg-type]


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le VU-mètre de l'antenne est intitulé « {title} », avec l'infobulle « {tooltip} »"))
def heading(interface: Context, title: str, tooltip: str) -> None:
	screen = home(interface)
	assert (screen.ui.on_air_column.title(), screen.vu_meter.toolTip()) == (title, tooltip)


@when(
	parsers.re(
		r"le VU-mètre de l'antenne montre bientôt (?P<count>\d+) canaux, entre (?P<bottom>-?\d+) et (?P<top>-?\d+) dB"
	)
)
@then(
	parsers.re(
		r"le VU-mètre de l'antenne montre bientôt (?P<count>\d+) canaux, entre (?P<bottom>-?\d+) et (?P<top>-?\d+) dB"
	)
)
def channels(interface: Context, qtbot: QtBot, count: str, bottom: str, top: str) -> None:
	vu_meter = home(interface).vu_meter

	def shown_list() -> bool:
		levels = vu_meter.levels
		if len(levels) != int(count):
			return False
		return all(int(bottom) <= level <= int(top) for level in levels)

	qtbot.waitUntil(shown_list, timeout=DELAY)


def _listening(interface: Context) -> GStreamerListening:
	listening = home(interface).monitor.listening
	assert isinstance(listening, GStreamerListening)
	return listening


@when("le port de monitoring de l'antenne cesse de donner du son, sans erreur ni fin")
def cut_port(interface: Context) -> None:
	"""Le signal « coupable » passe par une valve : fermée, plus rien n'en sort, comme d'un flux PipeWire mis en pause
	(https://github.com/dascritch/machincast/issues/311)."""
	tap = _listening(interface).pipeline.get_by_name("robinet")
	assert tap is not None
	tap.set_property("drop", True)


@then(parsers.parse("le VU-mètre de l'antenne reste disponible pendant {seconds:d} secondes"))
def remains_available(interface: Context, qtbot: QtBot, seconds: int) -> None:
	"""Un port qui donne du son n'est jamais gelé, même passé le délai du gel."""
	monitor_ = home(interface).monitor
	limit = time.monotonic() + seconds
	while time.monotonic() < limit:
		qtbot.wait(100)
		assert monitor_.unavailable is None, monitor_.unavailable


@then("le VU-mètre de l'antenne ne montre aucun canal")
def no_channel(interface: Context) -> None:
	screen = home(interface)
	assert (screen.monitor.levels, screen.vu_meter.levels) == ([], [])


@then("la crête de chaque canal est au moins au niveau du VU")
def peaks(interface: Context) -> None:
	vu_meter = home(interface).vu_meter
	every_one = True
	for peak, level in zip(vu_meter.peaks, vu_meter.levels, strict=True):
		if not (peak >= level):
			every_one = False
			break
	assert every_one


@then("le VU-mètre de l'antenne est disponible")
def available(interface: Context) -> None:
	screen = home(interface)
	assert screen.monitor.unavailable is None
	assert screen.ui.on_air_meter.isEnabled()
	assert screen.vu_meter.toolTip().startswith("Port de monitoring : ")


@then(parsers.parse("l'infobulle du VU-mètre de l'antenne ne dit plus « {text} »"))
def says_more(interface: Context, text: str) -> None:
	assert home(interface).vu_meter.toolTip() != text


@then(parsers.parse("la barre d'état a annoncé une fois « {text} »"))
def announced_once(interface: Context, text: str) -> None:
	"""Annoncée à l'ouverture de la fenêtre, puis plus, même si le VU-mètre se relit."""
	assert interface.announcements.count(text) == 1, interface.announcements


@then("la barre d'état n'a rien annoncé du VU-mètre")
def nothing_announced(interface: Context) -> None:
	for announcement in interface.announcements:
		assert not announcement.startswith(("Indisponible", "En pause")), interface.announcements


@then("la colonne de l'antenne n'a aucun texte sous ses voyants")
def no_text(interface: Context) -> None:
	"""Les voyants « Saturation » et « Blanc » sont ses seuls textes : rien ne s'ajoute, rien ne bouscule la fenêtre."""
	ui = home(interface).ui
	labels = []
	for label in ui.on_air_column.findChildren(QLabel):
		if label.isVisibleTo(ui.on_air_column):
			labels.append(label.objectName())
	assert sorted(labels) == ["clipping_light", "dead_air_light"], labels


@then("le port de monitoring ne sera pas rouvert")
def not_reopened(interface: Context) -> None:
	assert not home(interface).monitor.planned_retry()


@then("la colonne de l'antenne montre, de haut en bas : « Saturation », le VU-mètre, « Blanc »")
def column_order(interface: Context) -> None:
	ui = home(interface).ui
	arrangement = ui.on_air_meter_layout
	order = []
	for index in range(arrangement.count()):
		order.append(arrangement.itemAt(index).widget())
	assert order[:3] == [ui.clipping_light, ui.vu_meter_place, ui.dead_air_light]


@then("ses voyants sont écrits plus petit que le titre de la colonne")
def small_lights(interface: Context) -> None:
	ui = home(interface).ui
	title = ui.on_air_column.font().pointSizeF()
	every_one = True
	for lamp in (ui.dead_air_light, ui.clipping_light):
		if not (lamp.font().pointSizeF() < title):
			every_one = False
			break
	assert every_one


@then(parsers.parse("le voyant « {name} » de l'antenne reste éteint une seconde"))
def remains_off(interface: Context, qtbot: QtBot, name: str) -> None:
	lamp = light(interface, name)
	for _times in range(10):
		qtbot.wait(100)
		assert not lamp.property("allume")  # type: ignore[attr-defined]


@then("ses voyants suivent ses relevés du VU et de la crête de chaque canal :")
def reading_lights(pendulum: tuple[Pendulum, Monitor], datatable: list[list[str]]) -> None:
	clock, monitor = pendulum
	for line in lines(datatable):
		clock.instant = decibels(line["instant"])[0]
		monitor.note(decibels(line["vu"]), decibels(line["crete"]))
		expected = (line["blanc"] == "oui", line["saturation"] == "oui")
		assert (monitor.dead_air, monitor.clipping) == expected, line


@then("son repère suit le VU et la crête de chaque canal qu'il montre :")
def marker(pendulum: tuple[Pendulum, VuMeter], datatable: list[list[str]]) -> None:
	clock, vu_meter = pendulum
	for line in lines(datatable):
		clock.instant = decibels(line["instant"])[0]
		vu_meter.display(decibels(line["vu"]), decibels(line["crete"]))
		assert vu_meter.peaks == decibels(line["crete"]), line
		since_list = []
		for kept, _since in vu_meter.maintained:
			since_list.append(kept)
		assert since_list == decibels(line["repere"]), line


@then("les voyants de l'antenne sont éteints")
def off_list(interface: Context) -> None:
	ui = home(interface).ui
	assert [bool(ui.dead_air_light.property("allume")), bool(ui.clipping_light.property("allume"))] == [False] * 2


def light(interface: Context, name: str) -> object:
	ui = home(interface).ui
	return {"Blanc": ui.dead_air_light, "Saturation": ui.clipping_light}[name]


@then(parsers.parse("le voyant « {name} » de l'antenne s'allume bientôt"))
def lit_s(interface: Context, qtbot: QtBot, name: str) -> None:
	lamp = light(interface, name)
	qtbot.waitUntil(lambda: bool(lamp.property("allume")), timeout=DELAY)  # type: ignore[attr-defined]


@then(parsers.parse("le voyant « {name} » de l'antenne est éteint"))
def is_off(interface: Context, name: str) -> None:
	assert not light(interface, name).property("allume")  # type: ignore[attr-defined]


@then(parsers.parse("la zone du VU-mètre de l'antenne est grisée, avec l'infobulle « {text} »"))
def unavailable(interface: Context, text: str) -> None:
	screen = home(interface)
	assert not screen.ui.on_air_meter.isEnabled()
	assert (screen.vu_meter.toolTip(), screen.ui.on_air_meter.toolTip()) == (text, text)
	assert screen.vu_meter.levels == []


@then("l'onglet Antenne ne capture rien")
def nothing_screenshot(interface: Context) -> None:
	monitor = home(interface).monitor
	assert (monitor.active(), monitor.levels, monitor.peaks) == (False, [], [])


@then(parsers.re(r"c'est l'élément « (?P<factory>[^»]+) », avec (?P<properties>.+)"))
def item(port: object, factory: str, properties: str) -> None:
	found_list = []
	for child in port.children:
		if child.get_factory().get_name() == factory:
			found_list.append(child)
	assert len(found_list) == 1, port.children  # type: ignore[attr-defined]
	source = found_list[0]

	def check_property(key, value) -> None:
		if key == "stream-properties":
			field, expected = value.split("=")
			assert source.get_property(key).get_value(field) == (expected == "true")
			return
		assert source.get_property(key) == value

	for key, value in re.findall(r"([\w-]+) « ([^»]+) »", properties):
		check_property(key, value)


@then(parsers.parse("le port de monitoring donne {count:d} canaux"))
def port_channels(port: object, count: int) -> None:
	"""Sans contrainte, pipewiresrc et pulsesrc se contentent d'un canal : le port en demande deux."""
	output = port.get_static_pad("src")  # type: ignore[attr-defined]
	assert output is not None
	caps = output.query_caps(None)
	assert not caps.is_empty()
	for index in range(caps.get_size()):
		found, channels = caps.get_structure(index).get_int("channels")
		assert (found, channels) == (True, count), caps.to_string()


@when("l'onglet Antenne rouvre le port de monitoring de la même antenne", target_fixture="previous_screenshot")
def reopen(interface: Context) -> object:
	screen = home(interface)
	previous = None
	if screen.monitor.active():
		previous = _listening(interface).pipeline
	screen.change_on_air(screen.monitor.audio)
	return previous


@then("la capture précédente de l'antenne est arrêtée")
def previous_stopped(previous_screenshot: object) -> None:
	_return, state, _waiting = previous_screenshot.get_state(0)  # type: ignore[attr-defined]
	assert state.value_nick == "null"


# ─── Échelle ───────────────────────────────────────────────


@given(
	parsers.re(r"un VU-mètre (?P<direction>vertical|couché) de (?P<width>\d+) × (?P<height>\d+) pixels"),
	target_fixture="only_vu_meter",
)
def size_vu_meter(qtbot: QtBot, direction: str, width: str, height: str) -> VuMeter:
	vu_meter = VuMeter(vertical=direction == "vertical")
	qtbot.addWidget(vu_meter)
	vu_meter.setFixedSize(int(width), int(height))
	vu_meter.display([-20.0, -20.0])
	return vu_meter


@then(parsers.parse("son échelle porte les nombres « {counts} »"))
def scale_counts(only_vu_meter: VuMeter, counts: str) -> None:
	frame_list = []
	for text, _frame in only_vu_meter.captions():
		frame_list.append(text)
	assert frame_list == counts.split(", ")


@then("son échelle commence à 0 et finit à -60")
def bounds(only_vu_meter: VuMeter) -> None:
	texts = []
	for text, _frame in only_vu_meter.captions():
		texts.append(text)
	assert (texts[0], texts[-1]) == ("0", "-60"), texts


@then("ses nombres ne se chevauchent pas, hors 0 et -60, toujours écrits même sur un tout petit VU-mètre")
def without_only_overlap(only_vu_meter: VuMeter) -> None:
	captions = only_vu_meter.captions()
	for index, (text, frame) in enumerate(captions):
		for other, other_frame in captions[index + 1 :]:
			if {text, other} != {"0", "-60"}:
				assert not frame.intersects(other_frame), captions


@then(parsers.re(r"chaque nombre écarté chevauche un nombre gardé plus important, dans l'ordre (?P<order>.+)"))
def discarded_list(only_vu_meter: VuMeter, order: str) -> None:
	"""Un nombre n'est écarté que parce qu'il chevauche un nombre gardé, venu avant lui dans l'ordre d'importance."""
	importance = []
	for count in order.split(", "):
		importance.append(int(count))
	candidates = only_vu_meter.candidates()
	frame_list = []
	for tick, _frame in candidates:
		frame_list.append(tick)
	assert frame_list == importance
	kept_list = set()
	for text, _frame in only_vu_meter.captions():
		kept_list.add(int(text))

	def discarded_frame(frame, rank, tick) -> None:
		if tick in kept_list:
			return
		before = []
		for other, other_frame in candidates[:rank]:
			if (other in kept_list) and (frame.intersects(other_frame)):
				before.append(other)
		assert before != [], f"{tick} écarté sans chevaucher un nombre gardé plus important"

	for rank, (tick, frame) in enumerate(candidates):
		discarded_frame(frame, rank, tick)


def without_overlap(vu_meter: VuMeter) -> list[tuple[str, QRectF]]:
	captions = vu_meter.captions()
	for index, (_text, frame) in enumerate(captions):
		every_one = True
		for _t, other in captions[index + 1 :]:
			if frame.intersects(other):
				every_one = False
				break
		assert every_one, captions
		assert vu_meter.rect().toRectF().contains(frame), (frame, vu_meter.rect())
	return captions


@then("de gauche à droite, le VU-mètre de l'antenne montre le canal « G », l'échelle, le canal « D »")
def separated_channels(interface: Context) -> None:
	vu_meter = home(interface).vu_meter
	arrangement = vu_meter.arrangement()
	left, right = arrangement.channels
	assert left.right() < arrangement.scale.left() < arrangement.scale.right() < right.left()
	frame_list = []
	for name, _frame in arrangement.names:
		frame_list.append(name)
	assert frame_list == ["G", "D"]
	name_list = []
	for _name, frame in arrangement.names:
		name_list.append(frame.center().x())
	assert name_list == [left.center().x(), right.center().x()]
	every_one = True
	for _name, frame in arrangement.names:
		if not (frame.top() >= left.bottom()):
			every_one = False
			break
	assert every_one


@then("l'échelle du VU-mètre de l'antenne va de 0 dB en haut à -60 dB en bas, sans nombres qui se chevauchent")
def vertical_scale(interface: Context) -> None:
	vu_meter = home(interface).vu_meter
	captions = without_overlap(vu_meter)
	channel = vu_meter.arrangement().channels[0]
	assert (captions[0][0], captions[-1][0]) == ("0", "-60")
	assert abs(captions[0][1].center().y() - channel.top()) <= 1
	assert abs(captions[-1][1].center().y() - channel.bottom()) <= 1
	tops = []
	for _text, frame in captions:
		tops.append(frame.center().y())
	assert tops == sorted(tops)


@then(
	"l'échelle du VU-mètre de la pré-écoute va de -60 dB à gauche à 0 dB à droite, sous ses canaux, "
	"sans nombres qui se chevauchent"
)
def lying_scale(interface: Context) -> None:
	preview = window(interface).preview
	assert preview is not None
	vu_meter = preview.vu_meter
	captions = without_overlap(vu_meter)
	arrangement = vu_meter.arrangement()
	channel = arrangement.channels[0]
	assert (captions[0][0], captions[-1][0]) == ("0", "-60")
	assert abs(captions[0][1].center().x() - channel.right()) <= 1
	assert abs(captions[-1][1].center().x() - channel.left()) <= 1
	frame_list = []
	for frame in arrangement.channels:
		frame_list.append(frame.bottom())
	assert arrangement.scale.top() >= max(frame_list)
	every_one = True
	for _text, frame in captions:
		if not (frame.top() >= arrangement.scale.top()):
			every_one = False
			break
	assert every_one


# ─── PipeWire simulé ───────────────────────────────────────

FAKE_LINK_PW = """#!/bin/bash
# Le pw-link des scénarios : il note chaque appel, et liste les ports du scénario.
dossier="${0%/*}"
echo "$*" >> "${dossier}/journal"
case "$1" in
	-o) cat "${dossier}/sorties" ;;
	-i) cat "${dossier}/entrees" ;;
	-d) ;;
	*)
		if [[ -f "${dossier}/refus" ]]; then
			cat "${dossier}/refus" >&2
			exit 1
		fi
		;;
esac
"""


def simulate_monitoring_port(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les ports de PipeWire n'existent pas en test : le VU-mètre et la pré-écoute écoutent le signal de test."""

	def sample_signal(_audio: Audio, *_presentation: object) -> object:
		return monitor_source(Audio("dummy", None, "casque"))  # type: ignore[arg-type]

	monkeypatch.setattr(level_gstreamer, "monitor_source", sample_signal)
	monkeypatch.setattr(playback_gstreamer, "monitor_source", sample_signal)


@given(
	parsers.re(r"PipeWire simulé, avec les ports de sortie « (?P<outputs>[^»]+) » et d'entrée « (?P<entries>[^»]+) »"),
	target_fixture="pipewire",
)
def simulated_pipewire(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, outputs: str, entries: str) -> Path:
	folder = tmp_path / "pipewire"
	folder.mkdir()
	command = folder / "pw-link"
	command.write_text(FAKE_LINK_PW)
	command.chmod(0o755)
	(folder / "sorties").write_text("\n".join(outputs.split(", ")) + "\n")
	(folder / "entrees").write_text("\n".join(entries.split(", ")) + "\n")
	monkeypatch.setattr(binding, "COMMAND", str(command))
	simulate_monitoring_port(monkeypatch)
	return folder


@given("PipeWire simulé, sans pw-link", target_fixture="pipewire")
def pipewire_without_link_pw(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Path:
	monkeypatch.setattr(binding, "COMMAND", str(tmp_path / "pw-link-absent"))
	simulate_monitoring_port(monkeypatch)
	return tmp_path


def pipewire_links(pipewire: Path) -> set[tuple[str, str]]:
	"""Les liens en place, d'après les appels notés : « sortie entrée » relie, « -d sortie entrée » délie."""
	log = pipewire / "journal"
	links: set[tuple[str, str]] = set()
	if not log.exists():
		return links
	for line in log.read_text().splitlines():
		arguments = line.split(" ")
		if arguments[0] == "-d":
			links.discard((arguments[1], arguments[2]))
		else:
			if (arguments[0] not in ("-o", "-i")) and (not (pipewire / "refus").exists()):
				links.add((arguments[0], arguments[1]))
	return links


@then(parsers.re(r"PipeWire relie (?P<pairs>« .+)"))
def links(pipewire: Path, pairs: str) -> None:
	expected_list = set(re.findall(r"« ([^»]+) » à « ([^»]+) »", pairs))
	assert expected_list
	assert pipewire_links(pipewire) == expected_list


@then("PipeWire ne relie plus rien")
def linked_nothing(pipewire: Path) -> None:
	assert pipewire_links(pipewire) == set()


@given(parsers.parse("PipeWire simulé refuse de relier : « {message} »"))
def refused_pipewire(pipewire: Path, message: str) -> None:
	(pipewire / "refus").write_text(f"{message}\n")


@when(
	parsers.parse("je construis l'écoute de l'antenne sur la sortie « {output} », pré-écoute « {device} »"),
	target_fixture="listening",
)
def build_listening(output: str, device: str) -> object:
	on_air = Audio(output, "antenne-ua22", device)  # type: ignore[arg-type]
	playback = GStreamerPlaybacks().on_air(on_air, Destination(output, device))  # type: ignore[arg-type]
	assert isinstance(playback, GStreamerPlayback)
	return playback.pipeline


@then(parsers.parse("l'écoute de l'antenne finit par l'élément « {factory} »"))
def finishes_by(listening: object, factory: str) -> None:
	sink = []
	for element in listening.children:
		if not element.srcpads:
			sink.append(element)
	item_list = []
	for sink_element in sink:
		item_list.append(sink_element.get_factory().get_name())
	assert item_list == [factory]


# ─── Entrée d'écoute de l'antenne (https://github.com/dascritch/machincast/issues/256) ───


@then(
	parsers.parse(
		"l'entrée d'écoute de l'antenne du menu « {menu} » est « {text} », raccourci « {shortcut} », infobulle"
		" « {tooltip} »"
	)
)
def listening_entry(interface: Context, menu: str, text: str, shortcut: str, tooltip: str) -> None:
	"""L'entrée en tête du menu (https://github.com/dascritch/machincast/issues/245)."""
	first = actions(interface, menu)[0]
	assert (first.text(), first.shortcut().toString(), first.toolTip()) == (text, shortcut, tooltip)


@then(parsers.parse("le nom public de la fiche se saisit par « {keys} »"))
def public_name_to_keyboard(interface: Context, keys: str) -> None:
	card = window(interface).ui.tabs.currentWidget()
	captions = []
	for caption in card.findChildren(QLabel):
		if caption.buddy() is card.ui.public_name:
			captions.append(caption)
	assert len(captions) == 1, captions
	assert QKeySequence.mnemonic(captions[0].text()).toString() == keys


# ─── Session en veille ─────────────────────────────────────

BUS_NAMES = itertools.count()
"""Un nom par connexion à un bus de session à part : QtDBus garde les connexions par leur nom."""


class AudioServer:
	"""Un serveur audio qui ne répond plus aux changements d'état : chaque pilote attend, dans son fil, que la porte
	s'ouvre (https://github.com/dascritch/machincast/issues/346)."""

	def __init__(self) -> None:
		self.gate = threading.Event()
		self.pilots: list[states.Pilot] = []


@given("un serveur audio qui ne répond plus aux changements d'état", target_fixture="audio_server")
def stuck_audio_server(monkeypatch: pytest.MonkeyPatch) -> Iterator[AudioServer]:
	server = AudioServer()

	class StuckPilot(states.Pilot):
		def __init__(self, pipeline: object) -> None:
			server.pilots.append(self)
			super().__init__(pipeline)  # type: ignore[arg-type]

		def _change(self, pipeline: object) -> None:
			server.gate.wait()
			super()._change(pipeline)  # type: ignore[arg-type]

	monkeypatch.setattr(states, "Pilot", StuckPilot)
	yield server
	server.gate.set()


@when("le serveur audio répond de nouveau")
def audio_server_answers(audio_server: AudioServer) -> None:
	audio_server.gate.set()


@then(parsers.parse("le port de monitoring n'a été ouvert qu'une fois en {seconds:d} secondes"))
def opened_once(qtbot: QtBot, audio_server: AudioServer, seconds: int) -> None:
	quiet(qtbot, seconds * 1000, reason="une seconde ouverture du port de monitoring")
	assert len(audio_server.pilots) == 1, len(audio_server.pilots)


@given("un bus de session à part", target_fixture="session_bus")
def separate_session_bus(monkeypatch: pytest.MonkeyPatch) -> Iterator[QDBusConnection]:
	"""Un dbus-daemon à part : le bus où l'interface écoute l'économiseur d'écran, et d'où le scénario l'émet."""
	with subprocess.Popen(
		["dbus-daemon", "--session", "--nofork", "--print-address"],
		stdout=subprocess.PIPE,
		stderr=subprocess.DEVNULL,
		text=True,
	) as daemon:
		assert daemon.stdout is not None
		address = daemon.stdout.readline().strip()
		listening = f"machincast-tests-{next(BUS_NAMES)}"
		emitting = f"machincast-tests-{next(BUS_NAMES)}"
		monkeypatch.setattr(screen_saver, "bus", lambda: QDBusConnection.connectToBus(address, listening))
		yield QDBusConnection.connectToBus(address, emitting)
		QDBusConnection.disconnectFromBus(emitting)
		QDBusConnection.disconnectFromBus(listening)
		daemon.terminate()


def _screen_saver(session_bus: QDBusConnection, active: bool) -> None:
	message = QDBusMessage.createSignal(screen_saver.PATH, screen_saver.INTERFACE, screen_saver.SIGNAL)
	message.setArguments([active])
	assert session_bus.send(message)


@when("l'économiseur d'écran s'active")
def screen_saver_on(session_bus: QDBusConnection) -> None:
	_screen_saver(session_bus, True)


@when("l'économiseur d'écran s'arrête")
def screen_saver_off(session_bus: QDBusConnection) -> None:
	_screen_saver(session_bus, False)


@then("l'onglet Antenne ne capture bientôt plus rien")
def soon_nothing_captured(interface: Context, qtbot: QtBot) -> None:
	monitor_ = home(interface).monitor
	qtbot.waitUntil(lambda: not monitor_.active(), timeout=DELAY)
	assert (monitor_.levels, monitor_.peaks) == ([], [])


# ─── Moniteur de l'antenne (https://github.com/dascritch/machincast/issues/531) ───


@then("le moniteur de l'antenne montre « Arrêt », sans « Recommencer », et cache le temps")
def hidden_commands(interface: Context) -> None:
	"""https://github.com/dascritch/machincast/issues/732"""
	ui = window(interface).preview.ui
	assert (ui.playback.isHidden(), ui.stop.isHidden(), ui.restart.isHidden(), ui.time.isHidden()) == (
		True,
		False,
		True,
		True,
	)


@then("le moniteur de l'antenne cache « Début joué », « Fin joué » et « Écouter comme à l'antenne »")
def hidden_markers(interface: Context) -> None:
	ui = window(interface).preview.ui
	assert (ui.played_start.isHidden(), ui.played_end.isHidden(), ui.as_on_air.isHidden()) == (True, True, True)


@then("la pré-écoute montre « Début joué », « Fin joué » et « Écouter comme à l'antenne »")
def shown_markers(interface: Context) -> None:
	ui = window(interface).preview.ui
	assert (ui.played_start.isHidden(), ui.played_end.isHidden(), ui.as_on_air.isHidden()) == (False, False, False)


@then("la forme d'onde du direct avance bientôt, à la place de la frise")
def live_wave_moves(interface: Context, qtbot: QtBot) -> None:
	opened = window(interface).preview
	assert opened.timeline.isHidden()
	assert not opened.live_wave.isHidden()

	def heard() -> bool:
		filled = False
		for height in opened.live_wave.columns():
			if height > 0:
				filled = True
		return filled

	qtbot.waitUntil(heard, timeout=5000)


@then(
	parsers.re(
		r"le bouton du cartouche de la diffusion est (?P<soon>bientôt )?« (?P<text>[^»]+) »(?P<icon>, avec le casque)?"
	)
)
def monitor_button(interface: Context, qtbot: QtBot, soon: str | None, text: str, icon: str | None) -> None:
	button = home(interface).ui.monitor
	if soon is not None:
		qtbot.waitUntil(lambda: button.text() == text, timeout=5000)
	assert button.text() == text
	if icon is not None:
		assert same_icon(button.icon(), icons.icon("preview"))


@then(
	parsers.parse(
		"le bouton du moniteur est dans le cartouche de l'état de la diffusion, sans texte, avec l'infobulle « {tooltip} »"
	)
)
def monitor_in_frame(interface: Context, tooltip: str) -> None:
	ui = home(interface).ui
	assert ui.monitor.parentWidget() is ui.state_frame
	assert ui.playback_state.parentWidget() is ui.state_frame
	assert ui.monitor.toolButtonStyle() == Qt.ToolButtonStyle.ToolButtonIconOnly
	assert ui.monitor.toolTip() == tooltip


@when("je clique sur le bouton du cartouche de la diffusion")
def click_monitor(interface: Context, qtbot: QtBot) -> None:
	qtbot.mouseClick(home(interface).ui.monitor, Qt.MouseButton.LeftButton)


@when(parsers.parse("il reçoit le VU « {levels} » et la crête « {peaks} »"))
def received(pendulum: tuple[Pendulum, VuMeter], levels: str, peaks: str) -> None:
	pendulum[1].display(decibels(levels), decibels(peaks))


@then(parsers.parse("il montre le VU « {levels} » et la crête « {peaks} »"))
def shown(pendulum: tuple[Pendulum, VuMeter], levels: str, peaks: str) -> None:
	vu_meter = pendulum[1]
	assert (vu_meter.levels, vu_meter.peaks) == (decibels(levels), decibels(peaks))


@then("il se dessine sans erreur")
def drawn(pendulum: tuple[Pendulum, VuMeter]) -> None:
	"""pytest-qt fait échouer le scénario sur une exception levée dans paintEvent."""
	vu_meter = pendulum[1]
	vu_meter.resize(120, 40)
	assert not vu_meter.grab().isNull()


class _Structure:
	"""Un message de GStreamer imité : son nom, et les listes rms et peak de l'élément level."""

	def __init__(self, name: str, values: dict[str, list[float]]) -> None:
		self.name = name
		self.values = values

	def get_name(self) -> str:
		return self.name

	def get_value(self, fieldname: str) -> object:
		return self.values.get(fieldname)


@pytest.fixture
def read_off() -> list[Reading | None]:
	return []


@when(parsers.parse("je lis le message GStreamer « {name} », de VU « {levels} » et de crête « {peaks} »"))
def read_message(read_off: list[Reading | None], name: str, levels: str, peaks: str) -> None:
	read_off.append(reading(_Structure(name, {"rms": decibels(levels), "peak": decibels(peaks)})))


@then(parsers.re(r"le relevé est (?:le VU « (?P<levels>[^»]+) » et la crête « (?P<peaks>[^»]+) »|(?P<empty>vide))$"))
def read_reading(read_off: list[Reading | None], levels: str | None, peaks: str | None, empty: str | None) -> None:
	expected = None
	if (levels is not None) and (peaks is not None):
		expected = Reading(decibels(levels), decibels(peaks))
	assert read_off == [expected]


# ─── Niveau et sourdine de la carte ────────────────────────


@then(parsers.re("le voyant « Muet » de l'antenne (?P<fate>s'affiche|disparaît) bientôt"))
def muted_light(interface: Context, qtbot: QtBot, fate: str) -> None:
	ui = home(interface).ui
	wanted = fate == "s'affiche"
	qtbot.waitUntil(lambda: ui.muted_light.isVisibleTo(ui.on_air_column) == wanted, timeout=DELAY)


@then("le voyant « Muet » de l'antenne n'est pas affiché")
def no_muted_light(interface: Context) -> None:
	ui = home(interface).ui
	assert not ui.muted_light.isVisibleTo(ui.on_air_column)


@then(parsers.parse("l'infobulle du VU-mètre dit bientôt « {text} »"))
def vu_tooltip(interface: Context, qtbot: QtBot, text: str) -> None:
	qtbot.waitUntil(lambda: home(interface).vu_meter.toolTip().endswith(f"\n{text}"), timeout=DELAY)


@then("aucune lecture du niveau de la carte n'a lieu")
def no_reading(interface: Context, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
	read_list: list[str] = []
	monkeypatch.setattr(service_mixer, "level", read_list.append)
	home(interface).card_level.reread()
	quiet(qtbot, 300, reason="une lecture du niveau de la carte")
	assert read_list == []


@then(
	parsers.re(
		"sur la sortie « (?P<output>[a-z]+) », périphérique « (?P<device>[^»]+) », la carte lue est « (?P<card>[^»]*) »"
	)
)
def read_card(output: str, device: str, card: str) -> None:
	audio = Audio(output=output, device=device, preview="casque")  # type: ignore[arg-type]
	assert card_level.service_card(audio) == ((card.strip()) or (None))

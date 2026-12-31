"""Scénarios de la pré-écoute d'un sonore (https://github.com/dascritch/machincast/issues/116,
https://github.com/dascritch/machincast/issues/29).

Les étapes de la fenêtre et des fiches sont dans tests/interface_steps.py, celles du serveur de flux local dans
tests/broadcast_steps.py. La pré-écoute joue sur la sortie factice des tests, en temps réel : ses positions et son
VU-mètre avancent comme sur un vrai périphérique. Les périphériques du poste sont remplacés par ceux du scénario.
"""

import logging
import re
import shutil
import tomllib
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import psycopg
import pytest
from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QFontInfo, QIcon, QStandardItemModel
from PySide6.QtWidgets import QApplication, QSlider
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.exceptions import TimeoutError as ExceededDelay
from pytestqt.qtbot import QtBot

from machincast.interface import preview, preview_player, scrolling
from machincast.interface.playback_gstreamer import Gst, GStreamerPlayback, GStreamerPlaybacks
from machincast.interface.playback_port import Destination, Playback
from machincast.interface.preview import PreviewWindow
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.wave_gstreamer import GStreamerWaves
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.interface_steps import NAME, Context, configuration_file, window
from tests.preview_steps import preview_window
from tests.sounds import SOUND_FILES
from tests.stream import StreamServer

scenarios("preview.feature")


@pytest.fixture
def sound_ports() -> SoundPorts:
	"""La frise d'un fichier montre sa vraie forme d'onde."""
	return replace(in_memory_sound_ports(), waves=GStreamerWaves(), playback=GStreamerPlaybacks())


Connection = psycopg.Connection[tuple[object, ...]]
DELAY = 5000
"""Millisecondes laissées à GStreamer pour ce qui arrive « bientôt »."""
VOLUME_GAP = 0.001
"""Écart toléré sur le volume de la pré-écoute, de 0 à 1."""


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) », pour une copie du fichier de test « (?P<file>[^»]+) », de (?P<duration>\d+)"
		r" secondes, aux silences de (?P<start>[\d,]+) s au début et (?P<end>[\d,]+) s à la fin, retirés à l'antenne,"
		r" aux crossfades (?:de (?P<cd>[\d,]+) s au début et (?P<cf>[\d,]+) s à la fin|non paramétrés)"
	)
)
def audited_sound(
	interface: Context,
	empty_database: Connection,
	title: str,
	file: str,
	duration: str,
	start: str,
	end: str,
	cd: str | None,
	cf: str | None,
) -> None:
	"""Un fichier audité, ses silences retirés à l'antenne ; ses crossfades, ou aucun de paramétré (NULL)."""
	copies = interface.directory / file
	shutil.copyfile(SOUND_FILES / file, copies)
	crossfades = [None, None]
	if (cd is not None) and (cf is not None):
		crossfades = [timedelta(seconds=_seconds(cd)), timedelta(seconds=_seconds(cf))]
	empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, detected_start, detected_end, silence_detection,"
		" crossfade_start, crossfade_end, audited_at, audit_threshold)"
		" VALUES ('file', %s, %s, 'active', %s, %s, %s, true, %s, %s, now(), -40)",
		(
			str(copies),
			title,
			timedelta(seconds=int(duration)),
			timedelta(seconds=_seconds(start)),
			timedelta(seconds=_seconds(end)),
			*crossfades,
		),
	)


def _seconds(text: str) -> float:
	return float(text.replace(",", "."))


@given(parsers.parse("le stream « {name} » de l'entrée audio « {device} »"))
def input_stream(empty_database: Connection, name: str, device: str) -> None:
	"""Le stream du feed d'une entrée audio, d'adresse « input: » et son périphérique
	(https://github.com/dascritch/machincast/issues/732)."""
	created = empty_database.execute(
		"INSERT INTO feeds (name, url) VALUES (%s, %s) RETURNING id", (name, f"input:{device}")
	).fetchone()
	assert created is not None
	empty_database.execute("INSERT INTO sounds (type, feed_id, title) VALUES ('stream', %s, %s)", (created[0], name))


@given(parsers.parse("le crossfade de début par défaut de {duration} seconde dans la configuration"))
def default_crossfade(interface: Context, duration: str) -> None:
	path = configuration_file(interface)
	with path.open("a", encoding="utf-8") as file:
		file.write(f"\n[crossfades]\nstart = {_seconds(duration)}\n")


@given(parsers.parse("le fichier du sonore « {title} » supprimé"))
def deleted_file(empty_database: Connection, title: str) -> None:
	line = empty_database.execute("SELECT location FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line is not None
	# Une copie de test, dans le répertoire temporaire du scénario.
	Path(str(line[0])).unlink()


@given(parsers.parse("le périphérique de l'antenne « {identifier} »"))
def on_air(interface: Context, identifier: str) -> None:
	interface.audio["device"] = identifier


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("je clique sur la frise de la pré-écoute à {percentage:d} % de sa largeur"))
def put(interface: Context, qtbot: QtBot, percentage: int) -> None:
	timeline = preview_window(interface).timeline
	point = QPoint(round(timeline.width() * percentage / 100), timeline.height() // 2)
	qtbot.mouseClick(timeline, Qt.MouseButton.LeftButton, pos=point)


@when(parsers.re(r"je (?P<gesture>coche|décoche) « Écouter comme à l'antenne » dans la pré-écoute"))
def as_on_air(interface: Context, gesture: str) -> None:
	box = preview_window(interface).ui.as_on_air
	assert box.text() == "Écouter comme à l'antenne"
	box.setChecked(gesture == "coche")


@when(parsers.re(r"je clique sur « (?P<name>Début joué|Fin jouée) » dans la pré-écoute"))
def marker(interface: Context, qtbot: QtBot, name: str) -> None:
	ui = preview_window(interface).ui
	button = {"Début joué": ui.played_start, "Fin jouée": ui.played_end}[name]
	assert name in button.text(), button.text()
	qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


@when(parsers.parse("je choisis la sortie « {name} » pour la pré-écoute"))
def choose_output(interface: Context, name: str) -> None:
	choice = preview_window(interface).ui.output
	index = choice.findText(name)
	assert index >= 0, name
	choice.setCurrentIndex(index)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("il n'y a qu'une fenêtre de pré-écoute, titrée « {title} »"))
def a_only(interface: Context, title: str) -> None:
	opened_list = []
	for w in QApplication.topLevelWidgets():
		if (isinstance(w, PreviewWindow)) and (w.isVisible()):
			opened_list.append(w)
	assert len(opened_list) == 1
	assert opened_list[0].windowTitle() == title


@then(parsers.parse("la sortie de la pré-écoute est « {identifier} »"))
def output(interface: Context, identifier: str) -> None:
	opened = preview_window(interface)
	assert opened.ui.output.currentData() == identifier
	assert opened.player.device == identifier


@then("le VU-mètre de la pré-écoute est au silence")
def to_silence(interface: Context) -> None:
	assert preview_window(interface).vu_meter.levels == []


@then("la pré-écoute montre bientôt les informations :")
def information(interface: Context, qtbot: QtBot, datatable: list[list[str]]) -> None:
	ui = preview_window(interface).ui
	fields = {"Format": ui.format, "Échantillonnage": ui.sampling}
	expected_list = []
	for field_name, value in datatable[1:]:
		expected_list.append((field_name.strip(), value.strip()))

	def conforms(fetched: str, expected: str) -> bool:
		"""« contient « FLAC » » : le libellé, qui vient de GStreamer, contient ce nom ; sinon, égal."""
		content = re.fullmatch(r"contient « (.+) »", expected)
		if content is not None:
			return content.group(1) in fetched
		return fetched == expected

	def all_() -> bool:
		return all(conforms(fields[name].text(), value) for name, value in expected_list)

	try:
		qtbot.waitUntil(all_, timeout=DELAY)
	except ExceededDelay as error:
		# Les valeurs lues, pour comprendre l'écart sur un autre poste.
		fetched_list = {}
		for name, _value in expected_list:
			fetched_list[name] = fields[name].text()
		raise AssertionError(f"informations lues : {fetched_list}, attendues : {dict(expected_list)}") from error


@then("le débit de la pré-écoute est bientôt donné en kbit/s")
def bitrate(interface: Context, qtbot: QtBot) -> None:
	field = preview_window(interface).ui.bitrate
	qtbot.waitUntil(lambda: field.text().endswith(" kbit/s"), timeout=DELAY)


@given(
	parsers.parse(
		"le feed « {name} » à l'adresse du flux « {stream} » du serveur local, de {seconds:d} secondes de mémoire tampon"
	)
)
def buffered_feed(server: StreamServer, empty_database: Connection, name: str, stream: str, seconds: int) -> None:
	"""https://github.com/dascritch/machincast/issues/803"""
	empty_database.execute(
		"INSERT INTO feeds (name, url, buffer_duration) VALUES (%s, %s, %s)",
		(name, server.address(stream), timedelta(seconds=seconds)),
	)


@given(parsers.parse("le stream « {name} » à l'adresse « {address} »"))
def stream_at(empty_database: Connection, name: str, address: str) -> None:
	empty_database.execute("INSERT INTO sounds (type, stream_url, title) VALUES ('stream', %s, %s)", (address, name))


@then(parsers.parse("la position de la pré-écoute est bientôt entre {minimum} et {maximum} seconde"))
def position(interface: Context, qtbot: QtBot, minimum: str, maximum: str) -> None:
	player = preview_window(interface).player
	bottom, top = float(minimum.replace(",", ".")), float(maximum.replace(",", "."))
	qtbot.waitUntil(lambda: bottom <= ((player.position()) or (0.0)) <= top, timeout=DELAY)


@then("la pré-écoute ne joue plus rien")
def more_nothing(interface: Context) -> None:
	assert not preview_window(interface).player.active()


@then(parsers.re(r"la pré-écoute propose les sorties (?P<names>«.+)"))
def offered_outputs(interface: Context, names: str) -> None:
	choice = preview_window(interface).ui.output
	index_list = []
	for index in range(choice.count()):
		index_list.append(choice.itemText(index))
	assert index_list == NAME.findall(names)


@then(parsers.parse("le fichier de configuration a pour pré-écoute « {identifier} », avec ses commentaires"))
def written_configuration(interface: Context, identifier: str) -> None:
	path = configuration_file(interface)
	text = path.read_text(encoding="utf-8")
	assert tomllib.loads(text)["audio"]["preview"] == identifier
	initial = interface.initial_configuration.decode("utf-8")
	comments = []
	for line in initial.splitlines():
		if line.startswith("#"):
			comments.append(line)
	line_list = []
	for line in text.splitlines():
		if line.startswith("#"):
			line_list.append(line)
	assert comments == line_list


@then("le bouton « Pré-écoute… » de la fiche est inactif")
def inactive_button(interface: Context) -> None:
	card = window(interface).ui.tabs.currentWidget()
	assert not card.ui.preview.isEnabled()


@when(parsers.parse("je force la sortie « {name} » pour la pré-écoute"))
def force_output(interface: Context, name: str) -> None:
	"""Une ligne grisée ne se choisit pas à la souris : le programme la choisit, comme le ferait au pire le clavier."""
	choice = preview_window(interface).ui.output
	index = choice.findText(name)
	assert index >= 0, name
	choice.setCurrentIndex(index)


@then("la pré-écoute propose les sorties :")
def outputs_and_states(interface: Context, datatable: list[list[str]]) -> None:
	choice = preview_window(interface).ui.output
	model = choice.model()
	assert isinstance(model, QStandardItemModel)
	fetched_list = []
	for index in range(choice.count()):
		line_state = "inactive"
		if model.item(index).isEnabled():
			line_state = "active"
		fetched_list.append([choice.itemText(index), line_state])
	row_list = []
	for row in datatable[1:]:
		cell_list = []
		for cell in row:
			cell_list.append(cell.strip())
		row_list.append(cell_list)
	assert fetched_list == row_list


@then(parsers.parse("le fichier de configuration a toujours pour pré-écoute « {identifier} »"))
def intact_configuration(interface: Context, identifier: str) -> None:
	path = configuration_file(interface)
	assert tomllib.loads(path.read_text(encoding="utf-8"))["audio"]["preview"] == identifier
	assert path.read_bytes() == interface.initial_configuration


# ─── Frise (https://github.com/dascritch/machincast/issues/224) ───


@then("la pré-écoute a une frise")
def has_timeline(interface: Context) -> None:
	opened = preview_window(interface)
	assert opened.ui.timeline_area.isVisibleTo(opened)


@then("la pré-écoute n'a ni frise ni barre de position")
def without_timeline(interface: Context) -> None:
	opened = preview_window(interface)
	assert not opened.ui.timeline_area.isVisibleTo(opened)
	# Le tableau des paramètres fins a ses curseurs de durée, grisés pour un stream.
	assert [box for box in opened.findChildren(QSlider) if not opened.fine.isAncestorOf(box)] == []


@then(parsers.re(r"la frise de la pré-écoute montre les zones (?P<names>«.+)"))
def areas(interface: Context, names: str) -> None:
	plan = preview_window(interface).timeline.plan
	assert plan is not None
	area_list = []
	for area in plan.areas():
		area_list.append(area.name)
	assert area_list == NAME.findall(names)


@then(parsers.parse("la frise de la pré-écoute résume « {text} »"))
def summary(interface: Context, text: str) -> None:
	assert preview_window(interface).ui.range_.text() == text


@then(parsers.parse("l'infobulle « {name} » de la frise de la pré-écoute est « {text} »"))
def tooltip(interface: Context, name: str, text: str) -> None:
	plan = preview_window(interface).timeline.plan
	assert plan is not None
	area_list = []
	for area in plan.areas():
		if area.name == name:
			area_list.append(area.tooltip)
	assert area_list == [text]


@then("la forme d'onde de la pré-écoute est bientôt complète, silencieuse au début et sonore au milieu")
def full_shape(interface: Context, qtbot: QtBot) -> None:
	opened = preview_window(interface)

	def finished() -> bool:
		shape = opened.shape
		return (shape is not None) and (shape.finished)

	qtbot.waitUntil(finished, timeout=DELAY)
	shape = opened.shape
	assert (shape is not None) and (shape.error is None)
	assert max(shape.amplitudes(0.0, 0.45)) < 0.01
	assert min(shape.amplitudes(0.6, 1.4)) > 0.4
	# La frise dessine ce que la forme a calculé.
	assert opened.timeline.shape is shape


@then(parsers.parse("la frise de la pré-écoute dit « {text} »"))
def remark(interface: Context, qtbot: QtBot, text: str) -> None:
	timeline = preview_window(interface).timeline
	expected = text.replace("…/", f"{interface.directory}/")
	qtbot.waitUntil(lambda: timeline.remark() == expected, timeout=DELAY)


@then(parsers.re(r"le volume de la pré-écoute est (?P<soon>bientôt )?de (?P<volume>\d+) %"))
def volume(interface: Context, qtbot: QtBot, soon: str | None, volume: str) -> None:
	player = preview_window(interface).player
	expected = int(volume) / 100
	# Le même écart, un millième, pour l'attente et pour la vérification : le volume de l'enveloppe se règle à chaque
	# relève, et n'atteint pas toujours exactement 1 (https://github.com/dascritch/machincast/issues/504).
	if soon is not None:
		qtbot.waitUntil(lambda: abs(player.volume - expected) < VOLUME_GAP, timeout=DELAY)
	assert abs(player.volume - expected) < VOLUME_GAP, player.volume


@then(parsers.parse("le volume de la pré-écoute est sous {volume:d} %, au début de la montée"))
def rising_volume(interface: Context, volume: int) -> None:
	"""Juste après le lancement : la montée de 0,2 seconde commence, au plus une relève de l'affichage plus tôt."""
	player = preview_window(interface).player
	assert player.volume < volume / 100, player.volume


@then(parsers.parse("la pré-écoute s'est arrêtée avant {limit} seconde, à la fin de la partie jouée"))
def stopped_before(interface: Context, limit: str) -> None:
	player = preview_window(interface).player
	last = player.last_position
	assert last is not None
	assert 1.3 <= last <= _seconds(limit), last


@then(parsers.parse("la pré-écoute s'est arrêtée après {limit} seconde"))
def stopped_after(interface: Context, limit: str) -> None:
	last = preview_window(interface).player.last_position
	assert (last is not None) and (last >= _seconds(limit)), last


@then(
	parsers.re(
		r"la position de la pré-écoute passe d'emblée au début de la partie jouée, (?P<start>[\d,]+) seconde"
		r"(?:, .+)?$"
	)
)
def of_outset(interface: Context, qtbot: QtBot, start: str) -> None:
	"""La lecture y a sauté : sa première position connue y est déjà, sans passer par le début du fichier. Le temps
	que la lecture met à démarrer n'y fait rien, sous charge ou après la relance d'un lecteur bloqué
	(https://github.com/dascritch/machincast/issues/504)."""
	player = preview_window(interface).player
	expected = _seconds(start)
	first: list[float] = []

	def known() -> None:
		position = player.position()
		assert (position is not None) and (position > 0.0), position
		first.append(position)

	qtbot.waitUntil(known, timeout=DELAY)
	assert expected - 0.05 <= first[0] <= expected + 0.3, first[0]


@then("la pré-écoute ne calcule plus de forme d'onde")
def more_shape(interface: Context) -> None:
	assert preview_window(interface).shape is None


@then("la fenêtre de pré-écoute est une fenêtre à part, sans fenêtre parente ni premier plan imposé")
def has_share(interface: Context) -> None:
	"""https://github.com/dascritch/machincast/issues/325 : une fenêtre de premier niveau, que le bureau ne rattache pas
	à l'interface (transientParent), et que rien ne garde au-dessus des autres."""
	preview = preview_window(interface)
	assert preview.isWindow()
	assert preview.parentWidget() is None
	assert preview in QApplication.topLevelWidgets()
	flags = preview.windowFlags()
	assert flags & Qt.WindowType.WindowType_Mask == Qt.WindowType.Window
	assert not flags & Qt.WindowType.WindowStaysOnTopHint
	handle = preview.windowHandle()
	assert handle is not None
	assert handle.transientParent() is None


class SmallScreen:
	"""Un écran de cette largeur."""

	def __init__(self, width: int) -> None:
		self.width = width

	def availableSize(self) -> QSize:
		return QSize(self.width, 480)


@given(parsers.parse("un écran de {width:d} pixels de large"))
def small_screen(monkeypatch: pytest.MonkeyPatch, width: int) -> None:
	monkeypatch.setattr(scrolling, "screen_of", lambda _window: SmallScreen(width))


@when(parsers.parse("je rétrécis la fenêtre de pré-écoute à {width:d} pixels de large"))
def narrow(interface: Context, width: int) -> None:
	opened = preview_window(interface)
	opened.resize(width, opened.height())


@then(parsers.parse("la fenêtre de pré-écoute a {width:d} pixels de large"))
def window_width(interface: Context, width: int) -> None:
	assert preview_window(interface).width() == width


@then("la fenêtre de pré-écoute est fermée avec elle")
def closed_with(interface: Context) -> None:
	assert not preview_window(interface).isVisible()


# ─── Lecteur bloqué (https://github.com/dascritch/machincast/issues/504) ───

BLOCKED_PIPELINE = "audiotestsrc ! valve drop=true ! fakesink"
"""Un pipeline qui n'atteint jamais l'état PLAYING : sa sortie attend un son que la vanne ne laisse pas passer, comme
playbin3 quand decodebin3 ne crée pas de décodeur."""


@given("un délai de garde de la pré-écoute d'une demi-seconde")
def short_guard(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(preview_player, "GUARD_DELAY", 0.5)


@given(
	parsers.re(
		r"(?P<which>le premier lecteur|tous les lecteurs) de la pré-écoute (?:bloqué à son|bloqués à leur) lancement"
	)
)
def blocked_players(monkeypatch: pytest.MonkeyPatch, which: str) -> None:
	original = GStreamerPlaybacks.file
	opened: list[Path] = []

	def file(port: GStreamerPlaybacks, path: Path, destination: Destination) -> Playback:
		opened.append(path)
		if (which == "tous les lecteurs") or (len(opened) == 1):
			level = Gst.ElementFactory.make("level", None)
			assert level is not None
			return GStreamerPlayback(Gst.parse_launch(BLOCKED_PIPELINE), level)
		return original(port, path, destination)

	monkeypatch.setattr(GStreamerPlaybacks, "file", file)


@then("la pré-écoute ne signale rien")
def reports_nothing(interface: Context) -> None:
	assert preview_window(interface).ui.message.text() == ""


@then(parsers.parse("le journal de la pré-écoute note « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	messages = []
	for record in caplog.records:
		if (record.name == preview_player.__name__) and (record.levelno == logging.WARNING):
			messages.append(record.getMessage())
	assert text in messages, messages


# ─── Lecture, Arrêt, Recommencer ; police des horloges (https://github.com/dascritch/machincast/issues/732) ───


@then(parsers.parse("la pré-écoute montre « {text} »"))
def source_text(interface: Context, text: str) -> None:
	assert preview_window(interface).ui.source.text() == text


@then(parsers.parse("le temps de la pré-écoute est dans la police « {family} », en italique"))
def counter_time(interface: Context, family: str) -> None:
	font = preview_window(interface).ui.time.font()
	assert font.families()[0] == family
	assert font.italic()
	assert QFontInfo(font).family() == family


def _painted(icon: QIcon) -> list[tuple[int, int, QColor]]:
	image = icon.pixmap(preview.PLAY_ICON_SIZE, preview.PLAY_ICON_SIZE).toImage()
	found = []
	for y in range(image.height()):
		for x in range(image.width()):
			colour = image.pixelColor(x, y)
			if colour.alpha() > 128:
				found.append((x, y, colour))
	return found


@then("« Lecture » porte un triangle vert, et « Arrêt » un carré de la hauteur du triangle")
def button_icons(interface: Context) -> None:
	ui = preview_window(interface).ui
	triangle = _painted(ui.playback.icon())
	square = _painted(ui.stop.icon())
	assert (triangle != []) and (square != [])
	for _x, _y, colour in triangle:
		assert colour.green() > colour.red() + 50, colour.name()
	triangle_rows, square_rows, square_columns = set(), set(), set()
	for _x, y, _colour in triangle:
		triangle_rows.add(y)
	for x, y, _colour in square:
		square_rows.add(y)
		square_columns.add(x)
	assert (max(square_rows) - min(square_rows)) == (max(triangle_rows) - min(triangle_rows))
	assert len(square_rows) == len(square_columns)

"""Étapes de l'écran par défaut de l'interface (https://github.com/dascritch/machincast/issues/23).

L'écran s'affiche hors de l'écran du poste (QT_QPA_PLATFORM=offscreen, réglé par tests/conftest.py). La socket d'état
est un vrai serveur du binaire lecture (machincast.player.state.StateSocket), qui publie les états du scénario.
"""

import json
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtGui import QColor, QFontInfo, QGuiApplication, QImage, QPalette, QStandardItemModel
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QFrame, QGroupBox, QLabel, QMenu, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

import machincast.interface.__main__ as module_interface
import machincast.interface.application as module_application
import machincast.interface.default_screen as screen_module
import machincast.interface.error as error_module
from machincast.clock import FixedClock
from machincast.configuration import PROJECT_DIRECTORY, Audio, Metadata
from machincast.database import Role, open_connection
from machincast.interface import cartouche, dialogs, expandable, sections
from machincast.interface.airplay import WITHOUT_METADATA
from machincast.interface.application import translate
from machincast.interface.default_screen import DefaultScreen
from machincast.interface.error import UnreachableDatabaseWindow
from machincast.interface.on_air_postgres import PostgresOnAir, on_air_ports
from machincast.interface.on_air_repository import StoredPlan
from machincast.interface.plays_repository import DisplayedPlay
from machincast.interface.sound_ports import SoundPorts
from machincast.interface.stream_gstreamer import GStreamerStreams
from machincast.interface.timeline import HEIGHT, Timeline
from machincast.interface.waveform_cache import default_directory
from machincast.player.state import StateSocket
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import framed
from tests.airplay_steps import insert_play
from tests.categories import AIRPLAY_KEYS as KEYS
from tests.categories import HATCHINGS, SCENARIO
from tests.database_fixtures import CONFIGURATION_TEST, sample_database_parameters
from tests.doubles.levels import InMemoryLevels
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.interface_steps import open_in
from tests.menu_entries import find_entry, submenu_of
from tests.published import published
from tests.sounds import SOUND_FILES
from tests.stream import StreamServer
from tests.waiting import quiet, settle

scenarios("default_screen.feature")

Connection = psycopg.Connection[tuple[object, ...]]
DAY = "2026-10-16"
WAITING = 3000
"""Délai laissé à l'écran pour recevoir un état, en millisecondes."""


@dataclass
class Context:
	directory: Path
	clock: FixedClock | None = None
	audio: Audio | None = None
	"""La sortie que l'onglet Antenne écoute (https://github.com/dascritch/machincast/issues/625) ; aucune par défaut."""
	socket: StateSocket | None = None
	ongoing: dict[str, Any] | None = None
	next_: dict[str, Any] | None = None
	outgoing: dict[str, Any] | None = None
	"""Le sonore sortant d'un crossfade, encore audible (https://github.com/dascritch/machincast/issues/955)."""
	upcoming: list[dict[str, Any]] = field(default_factory=list)
	"""Les sonores à venir après le prochain (https://github.com/dascritch/machincast/issues/228)."""
	sound_ports: SoundPorts = field(
		default_factory=lambda: replace(in_memory_sound_ports(), streams=GStreamerStreams())
	)
	"""Le test d'un flux écoute vraiment le serveur de flux local."""
	screen: DefaultScreen | None = None
	connection: Connection | None = None
	plays: list[datetime] = field(default_factory=list)
	"""Instants où l'écran a lu l'airplay."""
	cards: list[tuple[str, int, str]] = field(default_factory=list)
	"""Fiches que l'écran a demandées (ouverte) : genre, identifiant et nom."""
	process: subprocess.CompletedProcess[str] | None = None
	windows: list[UnreachableDatabaseWindow] = field(default_factory=list)
	"""Fenêtres d'erreur montrées par Machin interface lancé dans le test."""
	code: int | None = None
	in_database: dict[str, tuple[int, str]] = field(default_factory=dict)
	"""Sonores en base du scénario, par titre : identifiant et emplacement
	(https://github.com/dascritch/machincast/issues/230)."""
	banks: dict[str, int] = field(default_factory=dict)
	next_shape: object = None
	"""La forme d'onde de la frise du prochain sonore, retenue pour la retrouver quand il passe à l'antenne."""
	requested_positions: list[float] = field(default_factory=list)
	fetched_plans: list[int] = field(default_factory=list)
	"""Sonores dont l'écran a lu le plan en base."""
	error_output: str = ""
	opened_list: list[str] = field(default_factory=list)
	"""Documents ouverts par le bouton de la fenêtre d'erreur."""
	display: bool | None = None
	click: str | None = None
	"""Bouton que le technicien choisit dans la fenêtre d'erreur."""
	previewed_list: list[int] = field(default_factory=list)
	interruptions: list[str] = field(default_factory=list)
	"""Les interruptions que l'écran a demandées (https://github.com/dascritch/machincast/issues/366)."""
	"""Sonores dont l'écran a demandé la pré-écoute."""

	@property
	def path(self) -> Path:
		return self.directory / "run" / "lecture.sock"


@pytest.fixture
def context(tmp_path: Path) -> Iterator[Context]:
	context = Context(tmp_path)
	yield context
	if context.screen is not None:
		context.screen.close()
	if context.socket is not None:
		context.socket.shut_down()
	if context.connection is not None:
		context.connection.close()


def hour(text: str) -> datetime:
	return datetime.fromisoformat(text).astimezone()


def hour_or_none(text: str) -> datetime | None:
	if text == "":
		return None
	return hour(text)


def a(schedule: str) -> datetime:
	return hour(f"{DAY} {schedule}")


def seconds(text: str) -> float:
	return float(text.replace(",", "."))


def screen(context: Context) -> DefaultScreen:
	assert context.screen is not None
	return context.screen


def socket(context: Context) -> StateSocket:
	assert context.socket is not None
	return context.socket


def publish(context: Context, state: str = "playing") -> None:
	assert context.clock is not None
	current, outgoing = None, None
	if state == "playing":
		current, outgoing = context.ongoing, context.outgoing
	upcoming = []
	if state == "playing":
		upcoming = context.upcoming
	message = published(
		{
			"timestamp": context.clock.now().isoformat(),
			"state": state,
			"current": current,
			"outgoing": outgoing,
			"next": context.next_,
			"upcoming": upcoming,
		}
	)
	socket(context).publish(message)


def location(title: str) -> str:
	"""Chemin d'un fichier, sans espace : un long titre donne un long chemin, que rien ne coupe."""
	return f"/srv/musique/{title.replace(' ', '_')}.flac"


def address(title: str) -> str:
	return f"https://flux.exemple/{title.replace(' ', '_')}"


def wait(qtbot: QtBot, condition: Callable[[], bool]) -> None:
	qtbot.waitUntil(condition, timeout=WAITING)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("l'horloge de l'interface au « {instant} »"))
def clock(context: Context, instant: str) -> None:
	context.clock = FixedClock(hour(instant))


@given(parsers.parse("le texte public par défaut de la configuration est « {text} »"))
def default_public_text(context: Context, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/858 : ce que les auditeurs lisent d'un passage masqué."""
	context.metadata = Metadata(hide=False, public_text=text)


@given("la socket d'état du binaire lecture ouverte")
@when("la socket d'état du binaire lecture s'ouvre ensuite")
def open_socket(context: Context) -> None:
	context.socket = StateSocket(context.path)
	context.socket.open_()


@given(
	parsers.re(
		r"le binaire lecture diffuse « (?P<title>[^»]+) » de « (?P<artist>[^»]+) » dans « (?P<event>[^»]+) »,"
		r" commencé à (?P<start>[\d:]+), de (?P<duration>[\d,]+) secondes, joué depuis (?P<position>[\d,]+) secondes"
	)
)
@when(
	parsers.re(
		r"le binaire lecture diffuse « (?P<title>[^»]+) » de « (?P<artist>[^»]+) » dans « (?P<event>[^»]+) »,"
		r" commencé à (?P<start>[\d:]+), de (?P<duration>[\d,]+) secondes, joué depuis (?P<position>[\d,]+) secondes"
	)
)
def broadcasts(context: Context, title: str, artist: str, event: str, start: str, duration: str, position: str) -> None:
	begins = a(start)
	length = seconds(duration)
	context.ongoing = {
		"sound_id": 12,
		"type": "file",
		"artist": artist,
		"title": title,
		"event": event,
		"start": begins.isoformat(),
		"duration": length,
		"estimated_end": (begins + timedelta(seconds=length)).isoformat(),
		"location": location(title),
		"position": seconds(position),
		"progress": round(min(1.0, seconds(position) / ((length) or (1.0))), 3),
	}
	publish(context)


@given(
	parsers.re(
		r"le binaire lecture fait sortir « (?P<title>[^»]+) » de « (?P<artist>[^»]+) » dans « (?P<event>[^»]+) »,"
		r" commencé à (?P<start>[\d:]+), de (?P<duration>[\d,]+) secondes, joué depuis (?P<position>[\d,]+) secondes"
	)
)
def outgoing_sound(
	context: Context, title: str, artist: str, event: str, start: str, duration: str, position: str
) -> None:
	"""Le sonore sortant, donné comme celui en cours puis mis à part : l'entrant se donne ensuite."""
	broadcasts(context, title, artist, event, start, duration, position)
	context.outgoing, context.ongoing = context.ongoing, None


@given(
	parsers.re(
		r"le binaire lecture diffuse le stream « (?P<title>[^»]+) » dans « (?P<event>[^»]+) »,"
		r" commencé à (?P<start>[\d:]+), joué depuis (?P<position>[\d,]+) secondes"
		r"(?:, jusqu'à la fin de son événement à (?P<end>[\d:]+))?"
	)
)
def broadcasts_stream(context: Context, title: str, event: str, start: str, position: str, end: str | None) -> None:
	estimated_end = None
	if end is not None:
		estimated_end = a(end).isoformat()
	context.ongoing = {
		"sound_id": 7,
		"type": "stream",
		"artist": None,
		"title": title,
		"public_text": title,
		"event": event,
		"start": a(start).isoformat(),
		"duration": None,
		"estimated_end": estimated_end,
		"location": address(title),
		"position": seconds(position),
		"progress": None,
	}
	publish(context)


@given(
	parsers.re(
		r"le prochain sonore est « (?P<title>[^»]+) » dans « (?P<event>[^»]+) », estimé de (?P<start>[\d:]+)"
		r" à (?P<end>[\d:]+), de (?P<duration>[\d,]+) secondes, sain : (?P<healthy>oui|non)"
	)
)
def next_(context: Context, title: str, event: str, start: str, end: str, duration: str, healthy: str) -> None:
	context.next_ = {
		"sound_id": 31,
		"type": "file",
		"artist": None,
		"title": title,
		"public_text": title,
		"event": event,
		"estimated_start": a(start).isoformat(),
		"duration": seconds(duration),
		"estimated_end": a(end).isoformat(),
		"location": location(title),
		"healthy": healthy == "oui",
	}
	publish(context)


@given("les sonores à venir après le prochain sont :")
def upcoming_sounds(context: Context, datatable: list[list[str]]) -> None:
	"""Chaque sonore à venir a ses identifiants : 41, 42… pour les sonores, 51… pour les événements, 61… pour les
	séquences et 71… pour les banques, selon son rang."""
	headers, *rows = datatable
	context.upcoming = []
	for rank, values in enumerate(rows, start=1):
		value_list = []
		for value in values:
			value_list.append(value.strip())
		line = dict(zip(headers, value_list, strict=True))
		sequence = None
		if line["sequence"]:
			sequence = 60 + rank
		bank = None
		if line["bank"]:
			bank = 70 + rank
		context.upcoming.append(
			{
				"sound_id": 40 + rank,
				"type": "file",
				"artist": (line["artist"]) or (None),
				"title": line["title"],
				"public_text": " – ".join(part for part in (line["artist"], line["title"]) if part),
				"event": line["event"],
				"event_id": 50 + rank,
				"sequence": (line["sequence"]) or (None),
				"sequence_id": sequence,
				"bank": (line["bank"]) or (None),
				"bank_id": bank,
				"estimated_start": a(line["start"]).isoformat(),
				"duration": seconds(line["duration"]),
				"estimated_end": a(line["end"]).isoformat(),
				"location": location(line["title"]),
				"healthy": line["healthy"] == "oui",
			}
		)
	publish(context)


@given(parsers.parse("le prochain sonore est le stream du flux « {stream} » dans « {event} »"))
def next_stream(context: Context, server: StreamServer, stream: str, event: str) -> None:
	context.next_ = {
		"sound_id": 8,
		"type": "stream",
		"artist": None,
		"title": "Direct studio",
		"event": event,
		"estimated_start": None,
		"duration": None,
		"estimated_end": None,
		"location": server.address(stream),
		"healthy": None,
	}
	publish(context)


@given(parsers.re(r"le (?P<which>sonore en cours|prochain sonore) a pour contexte :"))
def sound_context(context: Context, which: str, datatable: list[list[str]]) -> None:
	"""Les champs de contexte de la socket d'état (spec § 5.4) : identifiants en nombres, heures murales, textes."""
	if which == "sonore en cours":
		sound = context.ongoing
	else:
		sound = context.next_
	assert sound is not None
	_headers, *rows = datatable
	field_name_list = []
	for shown_name, value in rows:
		field_name_list.append((shown_name.strip(), value.strip()))
	for field_name, value in field_name_list:
		lu: object = (value) or (None)
		if (field_name.endswith("_id")) and (value != ""):
			lu = int(value)
		if (field_name in ("event_start", "event_end")) and (value != ""):
			lu = datetime.fromisoformat(value).isoformat()
		sound[field_name] = lu
	publish(context)


@given(parsers.re(r"le sonore en cours sera coupé à (?P<instant>[\d:]+) par l'événement « (?P<event>[^»]+) »"))
def cutoff(context: Context, instant: str, event: str) -> None:
	"""La coupure annoncée par la socket (https://github.com/dascritch/machincast/issues/169) : la fin estimée devient
	celle de la coupure."""
	assert context.ongoing is not None
	context.ongoing |= {"estimated_end": a(instant).isoformat(), "cut_by": event, "cut_by_id": 8}
	publish(context)


@given(parsers.parse("le prochain sonore est le stream « {title} » dans « {event} », de début inconnu"))
def next_stream_entry(context: Context, title: str, event: str) -> None:
	context.next_ = {
		"sound_id": 8,
		"type": "stream",
		"artist": None,
		"title": title,
		"event": event,
		"estimated_start": None,
		"duration": None,
		"estimated_end": None,
		"location": address(title),
		"healthy": None,
	}
	publish(context)


@given(
	parsers.parse(
		"le binaire lecture diffuse un sonore sans artiste ni titre dans « {event} », commencé à {start},"
		" de {duration:d} secondes"
	)
)
def broadcasts_without_title(context: Context, event: str, start: str, duration: int) -> None:
	begins = a(start)
	context.ongoing = {
		"sound_id": 13,
		"type": "file",
		"artist": None,
		"title": None,
		"event": event,
		"start": begins.isoformat(),
		"duration": duration,
		"estimated_end": (begins + timedelta(seconds=duration)).isoformat(),
		"location": None,
		"position": 0,
		"progress": 0,
	}
	publish(context)


@given("le binaire lecture laisse un blanc")
@when("le binaire lecture laisse un blanc")
def in_dead_air(context: Context) -> None:
	context.ongoing = None
	context.next_ = None
	publish(context, "dead_air")


# ─── Quand ─────────────────────────────────────────────────


@when("l'écran par défaut s'ouvre")
def open_(context: Context, empty_database: Connection, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
	assert context.clock is not None
	latest_plays, stored_plan = PostgresOnAir.latest_plays, PostgresOnAir.stored_plan

	def read_and_count(repository: PostgresOnAir, count: int) -> list[DisplayedPlay]:
		assert context.clock is not None
		context.plays.append(context.clock.now())
		return latest_plays(repository, count)

	def read_plan_and_count(repository: PostgresOnAir, sound: int, bank: int | None) -> StoredPlan | None:
		context.fetched_plans.append(sound)
		return stored_plan(repository, sound, bank)

	monkeypatch.setattr(PostgresOnAir, "latest_plays", read_and_count)
	monkeypatch.setattr(PostgresOnAir, "stored_plan", read_plan_and_count)
	context.connection = open_connection(*sample_database_parameters(), Role.INTERFACE)
	context.screen = DefaultScreen(
		on_air_ports(context.connection, getattr(context, "metadata", WITHOUT_METADATA)),
		context.path,
		context.clock,
		audio=context.audio,
		sound_ports=context.sound_ports,
	)
	context.screen.opened.connect(
		lambda category, number, name: context.cards.append((SCENARIO.get(category, category), number, name))
	)
	context.screen.requested_preview.connect(context.previewed_list.append)
	context.screen.requested_interruption.connect(context.interruptions.append)
	qtbot.addWidget(context.screen)
	context.screen.show()


@when(parsers.parse("l'écran par défaut s'ouvre, large de {width:d} pixels"))
def open_wide(
	context: Context, empty_database: Connection, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch, width: int
) -> None:
	open_(context, empty_database, qtbot, monkeypatch)
	screen(context).resize(width, 760)


@when(parsers.re(r"le sonore en cours est bientôt « (?P<text>[^»]+) »"))
def wait_ongoing(context: Context, qtbot: QtBot, text: str) -> None:
	wait(qtbot, lambda: screen(context).ui.ongoing_title.text() == text)


@when(parsers.parse("l'horloge de l'interface avance de {count:d} secondes"))
def advance(context: Context, count: int) -> None:
	assert context.clock is not None
	context.clock.advance(timedelta(seconds=count))


@when(parsers.re(r"l'horloge de l'interface avance de (?P<count>\d+,\d+) seconde$"))
def advance_fraction(context: Context, count: str) -> None:
	"""https://github.com/dascritch/machincast/issues/801"""
	assert context.clock is not None
	context.clock.advance(timedelta(seconds=float(count.replace(",", "."))))


@then(parsers.parse("l'heure de l'onglet Antenne est bientôt « {hour} »"))
def hour_soon(context: Context, qtbot: QtBot, hour: str) -> None:
	opened = screen(context)
	wait(qtbot, lambda: opened.ui.hour.text() == hour)


@then(
	parsers.parse(
		"l'horloge et les décomptes de l'onglet Antenne se rafraîchissent toutes les {milliseconds:d} millisecondes,"
		" sur un minuteur précis"
	)
)
def refresh_rate(context: Context, milliseconds: int) -> None:
	timer = screen(context)._clock
	assert (timer.interval(), timer.timerType(), timer.isActive()) == (
		milliseconds,
		Qt.TimerType.PreciseTimer,
		True,
	)


@when("le binaire lecture s'arrête")
def stop(context: Context) -> None:
	context.ongoing = None
	context.next_ = None
	publish(context, "stopped")
	socket(context).shut_down()
	context.socket = None


@when("l'état du binaire lecture est bientôt « En diffusion »")
def wait_broadcast(context: Context, qtbot: QtBot) -> None:
	wait(qtbot, lambda: screen(context).ui.playback_state.text() == "En diffusion")


@when("la socket d'état se ferme sans dernier état")
def abrupt_closing(context: Context) -> None:
	socket(context).shut_down()
	context.socket = None


def send_raw(context: Context, sent: bytes) -> None:
	"""Envoie ces octets tels quels aux clients : le serveur, lui, n'envoie que des messages complets."""
	server = socket(context)
	with server._condition:
		server._message = sent
		server._number += 1
		server._condition.notify_all()


def dead_air_message() -> bytes:
	return framed(contract.Publication(state=contract.State(status=contract.STATUS_DEAD_AIR)))


@when("un message illisible arrive sur la socket d'état, suivi dans le même envoi d'un état de blanc")
def unreadable(context: Context) -> None:
	send_raw(context, b"\x02\xff\xff" + dead_air_message())


@when("un état de blanc arrive sur la socket d'état en deux envois")
def in_sendings_two(context: Context, qtbot: QtBot) -> None:
	message = dead_air_message()
	half = len(message) // 2
	send_raw(context, message[:half])
	quiet(qtbot, 300, reason="le premier envoi, arrivé seul sur la socket")
	send_raw(context, message[half:])


def configuration_without_database(context: Context) -> Path:
	configuration = context.directory / "sans-base.toml"
	text = CONFIGURATION_TEST.read_text(encoding="utf-8")
	configuration.write_text(
		text.replace('socket = "/var/run/postgresql"', f'socket = "{context.directory / "aucune-socket"}"'),
		encoding="utf-8",
	)
	return configuration


@given("un affichage graphique disponible")
def available_display(context: Context, monkeypatch: pytest.MonkeyPatch, qtbot: QtBot) -> None:
	"""La fenêtre d'erreur est créée, mais pas montrée : le test lit ce qu'elle aurait montré."""

	def display(window: UnreachableDatabaseWindow) -> int:
		if window not in context.windows:
			context.windows.append(window)
		if context.click is not None:
			assert window.installation_button.text() == context.click
			window.installation_button.click()
		return 0

	monkeypatch.setattr(module_interface, "available_display", lambda: True)
	monkeypatch.setattr(UnreachableDatabaseWindow, "exec", display)
	monkeypatch.setattr(
		error_module.QDesktopServices, "openUrl", lambda url: context.opened_list.append(url.toString())
	)


@given("la traduction française de Qt chargée")
def translation(qapp: Any) -> Iterator[None]:
	assert translate(qapp)
	yield
	for translator in qapp.findChildren(module_application.QTranslator):
		qapp.removeTranslator(translator)
		translator.deleteLater()


@given("un compte qui ne peut pas endosser le rôle de l'interface")
def without_right(monkeypatch: pytest.MonkeyPatch) -> None:
	def refuse(*_: object) -> None:
		raise psycopg.errors.InsufficientPrivilege('permission denied to set role "machincast_interface"')

	monkeypatch.setattr(module_interface, "open_connection", refuse)


@when("Machin interface démarre avec une socket PostgreSQL inexistante")
def start(context: Context, capsys: pytest.CaptureFixture[str]) -> None:
	context.code = module_interface.main(["--config", str(configuration_without_database(context))])
	context.error_output = capsys.readouterr().err


@when(parsers.parse("je clique sur « {button} » dans la fenêtre d'erreur"))
def click(context: Context, button: str) -> None:
	context.click = button
	error_window(context).display()


@when(parsers.parse("l'environnement graphique est {environment}"))
def environment(context: Context, environment: str) -> None:
	variables = {}
	if environment != "vide":
		pair_list = []
		for pair in environment.split(","):
			pair_list.append(pair.strip().split("=", 1))
		variables = dict(pair_list)
	context.display = module_interface.available_display(variables)


@when("l'application Qt de l'interface est créée dans un processus neuf")
def new_application(context: Context) -> None:
	program = (
		"from PySide6.QtCore import QCoreApplication\n"
		"from machincast.interface.application import application\n"
		"application('essai')\n"
		"print(QCoreApplication.translate('QMessageBox', 'Show Details...'))\n"
	)
	context.process = subprocess.run([sys.executable, "-c", program], capture_output=True, text=True, timeout=60)


@then(parsers.parse("Qt y traduit « {english} » par « {french} »"))
def translates(context: Context, english: str, french: str) -> None:
	assert context.process is not None
	process = context.process
	assert process.stdout.strip() == french, (english, process.stdout, process.stderr)


@when("je lance Machin_interface avec une socket PostgreSQL inexistante")
def launch(context: Context) -> None:
	configuration = configuration_without_database(context)
	executable = (shutil.which("Machin_interface")) or (str(Path(sys.executable).parent / "Machin_interface"))
	context.process = subprocess.run(
		[executable, "--config", str(configuration)], capture_output=True, text=True, timeout=60
	)


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"l'écran affiche (?P<soon>bientôt )?l'heure « (?P<text>[^»]+) »"))
def displayed_hour(context: Context, qtbot: QtBot, soon: str | None, text: str) -> None:
	if soon:
		wait(qtbot, lambda: screen(context).ui.hour.text() == text)
	assert screen(context).ui.hour.text() == text


@then(parsers.re(r"l'état du binaire lecture est (?P<soon>bientôt )?« (?P<text>[^»]+) »"))
def displayed_state(context: Context, qtbot: QtBot, soon: str | None, text: str) -> None:
	if soon:
		wait(qtbot, lambda: screen(context).ui.playback_state.text() == text)
	assert screen(context).ui.playback_state.text() == text


@then(parsers.re(r"le sonore en cours est (?P<soon>bientôt )?« (?P<text>[^»]+) »"))
def ongoing_displayed(context: Context, qtbot: QtBot, soon: str | None, text: str) -> None:
	if soon:
		wait(qtbot, lambda: screen(context).ui.ongoing_title.text() == text)
	assert screen(context).ui.ongoing_title.text() == text


@when(parsers.re(r"le prochain sonore est (?P<soon>bientôt )?« (?P<text>[^»]+) »"))
@then(parsers.re(r"le prochain sonore est (?P<soon>bientôt )?« (?P<text>[^»]+) »"))
def next_displayed(context: Context, qtbot: QtBot, soon: str | None, text: str) -> None:
	if soon:
		wait(qtbot, lambda: screen(context).ui.next_title.text() == text)
	assert screen(context).ui.next_title.text() == text


@then(
	parsers.re(
		r"le (?P<which>sonore en cours|prochain sonore) a pour événement « (?P<event>.+?) »"
		r" et pour horaire « (?P<schedule>.+) »$"
	)
)
def event_and_schedule(context: Context, which: str, event: str, schedule: str) -> None:
	ui = screen(context).ui
	fields = {"sonore en cours": "ongoing", "prochain sonore": "next"}[which]
	obtained_list = (getattr(ui, f"{fields}_event").text(), getattr(ui, f"{fields}_schedule").text())
	assert obtained_list == (event, schedule)


@then(
	parsers.re(
		r"le (?P<which>sonore en cours|prochain sonore) a pour séquence « (?P<sequence>[^»]+) »"
		r" et pour banque « (?P<bank>[^»]+) »"
	)
)
def sequence_and_bank(context: Context, which: str, sequence: str, bank: str) -> None:
	ui = screen(context).ui
	fields = {"sonore en cours": "ongoing", "prochain sonore": "next"}[which]
	obtained_list = (getattr(ui, f"{fields}_sequence").text(), getattr(ui, f"{fields}_bank").text())
	assert obtained_list == (sequence, bank)


@then(parsers.parse("le sonore en cours n'a pas d'intitulé « {heading} »"))
def without_heading(context: Context, heading: str) -> None:
	texts = []
	for caption in screen(context).ui.ongoing_frame.findChildren(QLabel):
		texts.append(caption.text())
	assert heading not in texts, texts


@then(parsers.re(r"le bandeau montre (?P<soon>bientôt )?le texte public « (?P<text>.+) »$"))
def public_text(context: Context, qtbot: QtBot, soon: str | None, text: str) -> None:
	caption = screen(context).ui.public_text
	if soon:
		wait(qtbot, lambda: caption.text() == text)
	assert caption.text() == text


@then(parsers.re(r"l'événement à l'antenne est (?P<soon>bientôt )?« (?P<text>.+) »$"))
def on_air_event(context: Context, qtbot: QtBot, soon: str | None, text: str) -> None:
	caption = screen(context).ui.on_air_event
	if soon:
		wait(qtbot, lambda: caption.text() == text)
	assert caption.text() == text


@when(parsers.parse("je clique sur le bouton « {name} » de l'onglet Antenne"))
def click_button(context: Context, qtbot: QtBot, name: str) -> None:
	button = getattr(screen(context).ui, name)
	assert button.isEnabled(), name
	qtbot.mouseClick(button, Qt.MouseButton.LeftButton)


@then("l'onglet Antenne a demandé les fiches :")
def requested_cards(context: Context, datatable: list[list[str]]) -> None:
	_headers, *rows = datatable
	expected_list = []
	for category, number, name in rows:
		expected_list.append((category.strip(), int(number), name.strip()))
	assert context.cards == expected_list


@then("les boutons de fiche de l'onglet Antenne sont inactifs")
def inactive_buttons(context: Context) -> None:
	ui = screen(context).ui
	buttons = []
	for which in ("ongoing", "next"):
		for category in ("sound", "event", "sequence", "bank"):
			buttons.append(getattr(ui, f"open_{which}_{category}"))
	button_list = []
	for button in buttons:
		button_list.append(button.isEnabled())
	assert button_list == [False] * 8


@then(
	parsers.re(
		r"les boutons de séquence et de banque de l'onglet Antenne sont, pour le sonore en cours puis le prochain :"
		r" (?P<states>.+)"
	)
)
def bank_sequence_states(context: Context, states: str) -> None:
	ui = screen(context).ui
	obtained_list = []
	for which in ("ongoing", "next"):
		for category in ("sequence", "bank"):
			state = "inactif"
			if getattr(ui, f"open_{which}_{category}").isEnabled():
				state = "actif"
			obtained_list.append(state)
	assert obtained_list == states.split(", ")


@then(
	parsers.re(
		r"les boutons de fiche de l'onglet Antenne sont, dans l'ordre sonore en cours, son événement, prochain sonore,"
		r" son événement : (?P<states>.+)"
	)
)
def button_states(context: Context, states: str) -> None:
	ui = screen(context).ui
	buttons = (ui.open_ongoing_sound, ui.open_ongoing_event, ui.open_next_sound)
	obtained_list = []
	for button in (*buttons, ui.open_next_event):
		state = "inactif"
		if button.isEnabled():
			state = "actif"
		obtained_list.append(state)
	assert obtained_list == states.split(", ")


@given(parsers.parse("le sonore « {title} » est effacé de la base"))
def erase_sound(empty_database: Connection, title: str) -> None:
	empty_database.execute("DELETE FROM sounds WHERE title = %s", (title,))


@when(parsers.parse("j'ouvre dans l'airplay la cellule de la colonne « {column} »"))
def open_column(context: Context, qtbot: QtBot, column: str) -> None:
	"""Double-clic sur la première ligne de l'airplay, dans cette colonne, même vide."""
	table_airplay = screen(context).ui.sounds_table
	titles = []
	for _name, title in screen(context).AIRPLAY_COLUMNS:
		titles.append(title)
	index = table_airplay.model().index(_rows(context, AIRPLAY)[0], titles.index(column))
	table_airplay.scrollTo(index)
	position = table_airplay.visualRect(index).center()
	qtbot.mouseClick(table_airplay.viewport(), Qt.MouseButton.LeftButton, pos=position)
	qtbot.mouseDClick(table_airplay.viewport(), Qt.MouseButton.LeftButton, pos=position)


@then("l'onglet Antenne n'a demandé aucune fiche")
def no_card(context: Context) -> None:
	assert context.cards == []


@when(parsers.parse("j'ouvre dans l'airplay la cellule « {text} »"))
def open_cell(context: Context, qtbot: QtBot, text: str) -> None:
	open_in(qtbot, screen(context).ui.sounds_table, text)


@then("l'onglet Antenne a demandé les fiches de l'airplay :")
def airplay_cards(context: Context, empty_database: Connection, datatable: list[list[str]]) -> None:
	"""Chaque fiche par son identifiant en base : le sonore par son titre, les autres par leur nom interne."""
	tables = {"sonore": ("sounds", "title"), "événement": ("events", "internal_name")}
	tables |= {"séquence": ("sequences", "internal_name"), "banque": ("banks", "internal_name")}
	_headers, *rows = datatable
	expected_list = []
	category_list = []
	for category, name in rows:
		category_list.append((category.strip(), name.strip()))
	for category, name in category_list:
		table_in_database, column = tables[category]
		line = empty_database.execute(f"SELECT id FROM {table_in_database} WHERE {column} = %s", (name,)).fetchone()
		assert line is not None, name
		expected_list.append((category, int(str(line[0])), name))
	assert context.cards == expected_list


@then("le sonore en cours et le prochain sonore ont la même largeur, de part et d'autre de la colonne de l'antenne")
def halves(context: Context, qtbot: QtBot) -> None:
	"""La colonne de l'antenne est entre eux (https://github.com/dascritch/machincast/issues/24), avec une ligne
	verticale de chaque côté : ils se partagent le reste de la largeur."""
	ui = screen(context).ui
	settle(qtbot)
	left, column, right = ui.ongoing_frame.width(), ui.on_air_column.width(), ui.next_frame.width()
	assert abs(left - right) <= 1, (left, right)
	lines = ui.ongoing_line.width() + ui.next_line.width() + 4 * ui.sounds.spacing()
	available = ui.sounds.geometry().width()
	assert abs((left + column + right + lines) - available) <= 1, (left, column, right, available)
	assert ui.ongoing_frame.geometry().right() < ui.on_air_column.geometry().left()
	assert ui.on_air_column.geometry().right() < ui.next_frame.geometry().left()


@then(parsers.re(r"le (?P<which>sonore en cours|prochain sonore) a pour emplacement « (?P<text>[^»]+) »"))
def displayed_location(context: Context, which: str, text: str) -> None:
	ui = screen(context).ui
	if which == "sonore en cours":
		field = ui.ongoing_location
	else:
		field = ui.next_location
	assert field.text() == text, field.text()
	assert field.isReadOnly()
	# Un long chemin dépasse le champ : l'infobulle le donne en entier.
	expected_tooltip = text
	if text == "—":
		expected_tooltip = ""
	assert field.toolTip() == expected_tooltip, field.toolTip()
	assert field.cursorPosition() == len(text), "la fin du chemin, le nom du fichier, doit rester visible"


@then(parsers.parse("le prochain sonore est sain : « {text} »"))
def healthy(context: Context, text: str) -> None:
	assert screen(context).ui.next_healthy.text() == text


@then(
	parsers.re(
		r"l'avancement du sonore en cours est (?P<soon>bientôt )?à « (?P<text>.+?) »"
		r"(?:, à (?P<value>\d+) %)?$"
	)
)
def progress(context: Context, qtbot: QtBot, soon: str | None, text: str, value: str | None) -> None:
	"""Dans le cartouche d'un stream (https://github.com/dascritch/machincast/issues/793), ou au milieu de la frise d'un
	fichier (https://github.com/dascritch/machincast/issues/230) : le texte montré, et la part jouée."""
	opened = screen(context)

	def shows() -> str:
		if opened.ui.ongoing_cartouche_place.isVisibleTo(opened):
			return opened.ongoing_cartouche.text
		return opened.ongoing_timeline.legend

	if soon:
		wait(qtbot, lambda: shows() == text)
	assert shows() == text
	if value is not None:
		assert opened.ongoing_progress == int(value), opened.ongoing_progress


@then(parsers.re(r"le sonore en cours ne montre aucun temps qui reste(?P<zero>, à 0 %)?$"))
def no_time_left(context: Context, zero: str | None) -> None:
	"""Ni cartouche, ni frise : sans sonore, rien ne reste (https://github.com/dascritch/machincast/issues/793)."""
	opened = screen(context)
	assert not opened.ui.ongoing_cartouche_place.isVisibleTo(opened)
	assert not opened.ongoing_timeline.isVisibleTo(opened)
	if zero is not None:
		assert opened.ongoing_progress == 0


AIRPLAY = (screen_module.ON_AIR, screen_module.PLAYED)
"""Les lignes du tableau des sonores qui viennent de l'airplay : à l'antenne, puis passées."""
COMING = (screen_module.COMING,)
LINES = {screen_module.COMING: "à venir", screen_module.ON_AIR: "à l'antenne", screen_module.PLAYED: "passé"}


def _rows(context: Context, kinds: tuple[str, ...]) -> list[int]:
	"""Les lignes du tableau des sonores de ces sortes, de haut en bas."""
	model = screen(context).sounds_model
	rows = []
	for row in range(model.rowCount()):
		if model.index(row, 0).data(screen_module.KIND) in kinds:
			rows.append(row)
	return rows


def _lines(context: Context, kinds: tuple[str, ...], *, kind_column: bool = False) -> list[dict[str, str]]:
	model = screen(context).sounds_model
	columns = screen(context).AIRPLAY_COLUMNS
	lines = []
	for row in _rows(context, kinds):
		item_dict = {}
		if kind_column:
			item_dict["ligne"] = LINES[str(model.index(row, 0).data(screen_module.KIND))]
		for column, (key, _) in enumerate(columns):
			item_dict[KEYS.get(key, key)] = model.item(row, column).text()
		lines.append(item_dict)
	return lines


def table(context: Context) -> list[dict[str, str]]:
	"""Les lignes de l'airplay du tableau des sonores : à l'antenne, puis passées."""
	return _lines(context, AIRPLAY)


def upcoming_table(context: Context) -> list[dict[str, str]]:
	"""Les lignes des sonores à venir du tableau des sonores."""
	return _lines(context, COMING)


@then("la table des sonores à venir montre :")
def upcoming_expected_table(context: Context, qtbot: QtBot, datatable: list[list[str]]) -> None:
	headers, *lines = datatable
	expected_list = []
	for values in lines:
		cells = []
		for v in values:
			cells.append(v.strip())
		expected_list.append(dict(zip(headers, cells, strict=True)))
	wait(qtbot, lambda: len(upcoming_table(context)) == len(expected_list))
	assert upcoming_table(context) == expected_list, upcoming_table(context)


@then(parsers.re(r"la table des sonores à venir a bientôt (?P<count>\d+) lignes?"))
@when(parsers.re(r"la table des sonores à venir a bientôt (?P<count>\d+) lignes?"))
def upcoming_lines(context: Context, qtbot: QtBot, count: str) -> None:
	wait(qtbot, lambda: len(_rows(context, COMING)) == int(count))


@then("le tableau des sonores de l'onglet Antenne montre :")
def sounds_expected(context: Context, qtbot: QtBot, datatable: list[list[str]]) -> None:
	headers, *lines = datatable
	expected_list = []
	for values in lines:
		cells = []
		for value in values:
			cells.append(value.strip())
		expected_list.append(dict(zip(headers, cells, strict=True)))
	everything = (*COMING, *AIRPLAY)
	wait(qtbot, lambda: len(_lines(context, everything)) == len(expected_list))
	assert _lines(context, everything, kind_column=True) == expected_list, _lines(context, everything, kind_column=True)


@then("le tableau des sonores de l'onglet Antenne ne se trie pas")
def not_sorted(context: Context) -> None:
	table_view = screen(context).ui.sounds_table
	assert not table_view.isSortingEnabled()
	assert not table_view.horizontalHeader().isSortIndicatorShown()


def _red(image: QImage, x: int, y: int) -> bool:
	color = image.pixelColor(x, y)
	return (color.red() > 180) and (color.green() < 90) and (color.blue() < 90)


def _cell_colour(image: QImage, rect: QRect, ratio: float) -> QColor:
	"""Le fond d'une cellule, près de son coin en haut à droite, loin de son texte."""
	return image.pixelColor(round((rect.right() - 3) * ratio), round((rect.top() + 3) * ratio))


def _close(first: QColor, second: QColor) -> bool:
	return (
		max(abs(first.red() - second.red()), abs(first.green() - second.green()), abs(first.blue() - second.blue()))
		<= 8
	)


def _playing_rows(context: Context, qtbot: QtBot) -> dict[str, bool]:
	"""Pour chaque titre du tableau, s'il a l'allure d'un sonore en lecture : « Fin », « Durée » et « Incident » sur
	fond rouge, « Artiste » à « Banque » sur le fond du texte du tableau, « Début » sur aucun des deux
	(https://github.com/dascritch/machincast/issues/793). Une ligne à moitié ainsi lève une erreur."""
	_shown_screen(context, qtbot)
	opened = screen(context)
	table_view = opened.ui.sounds_table
	model = opened.sounds_model
	image = table_view.viewport().grab().toImage()
	ratio = image.devicePixelRatio()
	text = table_view.palette().color(QPalette.ColorRole.Text)
	red = QColor(screen_module.ON_AIR_RED)
	found = {}
	for row in range(model.rowCount()):
		looks = []
		for column, (key, _title) in enumerate(screen_module.DefaultScreen.AIRPLAY_COLUMNS):
			colour = _cell_colour(image, table_view.visualRect(model.index(row, column)), ratio)
			if key in ("start", "end", "duration", "incident"):
				looks.append(_close(colour, red))
			if key in ("artist", "title", "event", "sequence", "bank"):
				looks.append(_close(colour, text))
		assert len(set(looks)) == 1, (row, looks)
		found[str(model.index(row, 4).data())] = looks[0]
	return found


@then(
	parsers.re(
		r"(?:seule )?(?:la ligne|les lignes) (?P<titles>«.+») du tableau des sonores (?:est|sont) en lecture :"
		r" Début, Fin, Durée et Incident en blanc sur rouge, Artiste à Banque inversées$"
	)
)
def playing_rows(context: Context, qtbot: QtBot, titles: str) -> None:
	expected = set(re.findall(r"« ([^»]+) »", titles))
	found = _playing_rows(context, qtbot)
	playing = set()
	for title, looks in found.items():
		if looks:
			playing.add(title)
	assert playing == expected, found


@when(parsers.parse("j'ouvre dans les sonores à venir la cellule « {text} »"))
def open_upcoming(context: Context, qtbot: QtBot, text: str) -> None:
	open_in(qtbot, screen(context).ui.sounds_table, text)


@when(parsers.parse("je choisis « {entry} » au clic droit sur la ligne « {title} » des sonores à venir"))
def upcoming_menu(context: Context, opened_folders: list[Path], entry: str, title: str) -> None:
	opened = screen(context)
	model = opened.sounds_model
	row_list = []
	for candidate_row in range(model.rowCount()):
		found = False
		for column in range(model.columnCount()):
			if model.index(candidate_row, column).data() == title:
				found = True
				break
		if found:
			row_list.append(candidate_row)
	(row,) = row_list
	menu = opened.sounds_menu(model.index(row, 0))
	assert menu is not None
	action_list = []
	for candidate in menu.actions():
		if candidate.text() == entry:
			action_list.append(candidate)
	(action,) = action_list
	action.trigger()


@when("je double-clique sur la frise du prochain sonore")
def double_click_next_timeline(context: Context, qtbot: QtBot) -> None:
	"""https://github.com/dascritch/machincast/issues/732"""
	timeline = screen(context).next_timeline
	wait(qtbot, lambda: timeline.isVisibleTo(screen(context)))
	qtbot.mouseDClick(timeline, Qt.MouseButton.LeftButton, pos=timeline.rect().center())


@then("aucune pré-écoute n'a été demandée")
def no_preview(context: Context) -> None:
	assert context.previewed_list == []


@then(parsers.parse("l'heure de l'onglet Antenne est dans la police « {family} », en italique et en gras"))
def counter_hour(context: Context, family: str) -> None:
	"""https://github.com/dascritch/machincast/issues/732 : l'heure et les chiffres du temps restant, en gras."""
	font = screen(context).ui.hour.font()
	assert (font.families()[0], font.italic(), font.bold()) == (family, True, True)
	assert (QFontInfo(font).family(), QFontInfo(font).styleName()) == (family, "Bold Italic")
	digits = []
	for text, run in screen(context).ongoing_timeline.legend_runs():
		if text[:1].isdigit():
			digits.append((run.families()[0], run.bold()))
	for found in digits:
		assert found == (family, True), digits


# ─── Témoins et décompte (https://github.com/dascritch/machincast/issues/793) ───


@given(parsers.parse("le prochain sonore est le stream « {title} » dans « {event} », estimé à {start}"))
def next_stream_at(context: Context, title: str, event: str, start: str) -> None:
	context.next_ = {
		"sound_id": 8,
		"type": "stream",
		"artist": None,
		"title": title,
		"event": event,
		"estimated_start": a(start).isoformat(),
		"duration": None,
		"estimated_end": None,
		"location": address(title),
		"healthy": None,
	}
	publish(context)


COUNTDOWNS = {"10 secondes": 10, "0 seconde": 0, "toujours": None}


@given(parsers.parse("le décompte du prochain sonore réglé à {setting}"))
def countdown_setting(monkeypatch: pytest.MonkeyPatch, setting: str) -> None:
	monkeypatch.setattr(screen_module, "NEXT_COUNTDOWN", COUNTDOWNS[setting])


@when(parsers.parse("la fenêtre donne à l'onglet Antenne le témoin « {mark} »"))
def give_mark(context: Context, mark: str) -> None:
	screen(context).mark_on_air(mark)


@then(parsers.parse("la colonne de l'antenne s'intitule « {title} »"))
def on_air_title(context: Context, title: str) -> None:
	assert screen(context).ui.on_air_column.title() == title


@then(parsers.parse("les zones de l'onglet Antenne s'intitulent bientôt « {ongoing} », « {on_air} » et « {next_} »"))
def zone_titles(context: Context, qtbot: QtBot, ongoing: str, on_air: str, next_: str) -> None:
	ui = screen(context).ui

	def titles() -> tuple[str, str, str]:
		return (ui.ongoing_frame.title(), ui.on_air_column.title(), ui.next_frame.title())

	wait(qtbot, lambda: titles() == (ongoing, on_air, next_))


@then(
	parsers.re(
		r"le décompte du prochain sonore est (?P<soon>bientôt )?« (?P<text>[^»]*?) ?»,"
		r" (?P<where>au milieu de sa frise|dans un cartouche à part)$"
	)
)
def next_countdown(context: Context, qtbot: QtBot, soon: str | None, text: str, where: str) -> None:
	opened = screen(context)

	def shown() -> tuple[str, str, bool]:
		return (
			opened.next_timeline.legend,
			opened.next_cartouche.text,
			opened.ui.next_cartouche_place.isVisibleTo(opened),
		)

	expected = (text, "", False)
	if where == "dans un cartouche à part":
		expected = ("", text, True)
	if text == "":
		expected = ("", "", False)
	if soon:
		wait(qtbot, lambda: shown() == expected)
	assert shown() == expected, shown()


@then(
	parsers.re(
		r"les chiffres du cartouche du (?P<which>sonore en cours|prochain sonore) sont dans la police « (?P<family>[^»]+) »,"
		r" en italique et en gras$"
	)
)
def cartouche_font(context: Context, which: str, family: str) -> None:
	opened = screen(context)
	shown = opened.next_cartouche
	if which == "sonore en cours":
		shown = opened.ongoing_cartouche
	digits = []
	for text, run in cartouche.runs(shown.text, shown.font()):
		if text[:1].isdigit():
			digits.append((run.families()[0], run.italic(), run.bold()))
	assert digits != []
	for found in digits:
		assert found == (family, True, True), digits


@then(parsers.parse("la pré-écoute du sonore {sound:d} a été demandée"))
def requested_preview(context: Context, sound: int) -> None:
	assert context.previewed_list == [sound]


@then(
	parsers.re(
		r"l'onglet Antenne propose pour le prochain sonore : pré-écoute (?P<preview>active|inactive),"
		r" test du flux (?P<stream>actif|inactif|caché)"
	)
)
def next_listened(context: Context, preview: str, stream: str) -> None:
	ui = screen(context).ui
	assert ui.preview_next.isEnabled() == (preview == "active")
	assert ui.test_next_stream.isVisibleTo(screen(context)) == (stream != "caché")
	if stream != "caché":
		assert ui.test_next_stream.isEnabled() == (stream == "actif")


@when("je clique sur la frise du prochain sonore")
def click_next_timeline(context: Context, qtbot: QtBot) -> None:
	timeline = screen(context).next_timeline
	wait(qtbot, lambda: timeline.isVisibleTo(screen(context)))
	qtbot.mouseClick(timeline, Qt.MouseButton.LeftButton, pos=timeline.rect().center())


@then(parsers.parse("le test du flux du prochain sonore dit bientôt « {text} »"))
def next_tested_stream(context: Context, qtbot: QtBot, text: str) -> None:
	caption = screen(context).ui.next_stream
	qtbot.waitUntil(lambda: caption.text() != "Test du flux en cours…", timeout=15000)
	assert caption.text() == text


@given(
	parsers.re(
		r"(?P<count>\d+) passages d'une minute dans l'airplay, « (?P<name>[^»]+) 1 » à (?P<start>[\d:]+),"
		r" le dernier en cours"
	)
)
def minute_plays(empty_database: Connection, count: str, name: str, start: str) -> None:
	departure = a(start)
	for rank in range(int(count)):
		begins = departure + timedelta(minutes=rank)
		end = None
		if rank < int(count) - 1:
			end = begins + timedelta(minutes=1)
		insert_play(empty_database, begins, end, "", f"{name} {rank + 1}", "Fil de jour", "", "", "oui")


@then(parsers.parse("la table de l'airplay a {count:d} lignes, de « {first} » à « {last} »"))
def airplay_lines(context: Context, count: int, first: str, last: str) -> None:
	titles = []
	for line in table(context):
		titles.append(line["titre"])
	assert (len(titles), titles[0], titles[-1]) == (count, first, last), titles


def panel(context: Context, title: str) -> QGroupBox:
	group_list = []
	for candidate in (screen(context).ui.sounds_frame,):
		if candidate.title() == title:
			group_list.append(candidate)
	(group,) = group_list
	return group


def zones(context: Context) -> tuple[QGroupBox, QGroupBox, QGroupBox]:
	ui = screen(context).ui
	return ui.ongoing_frame, ui.on_air_column, ui.next_frame


@then("une ligne verticale sépare le sonore en cours de l'antenne, et une autre l'antenne du prochain sonore")
def vertical_lines(context: Context) -> None:
	ongoing, on_air, next_ = zones(context)
	lines = []
	for frame in screen(context).findChildren(QFrame):
		if (frame.frameShape() == QFrame.Shape.VLine) and (frame.isVisible()):
			lines.append(frame.geometry())
	first, second = sorted(lines, key=lambda line: line.x())
	assert ongoing.geometry().right() < first.left() <= first.right() < on_air.geometry().left()
	assert on_air.geometry().right() < second.left() <= second.right() < next_.geometry().left()
	assert first.height() == second.height() == ongoing.height()


@then("les titres de ces trois zones n'ont pas de trait")
def titles_without_line(context: Context) -> None:
	for zone in zones(context):
		image = zone.grab(QRect(0, 0, zone.width(), sections.title_height(zone))).toImage()
		end = image.width() - 1
		column = {image.pixel(end, row) for row in range(image.height())}
		assert column == {image.pixel(0, 0)}, zone.title()


@then(parsers.parse("l'encart des sonores de l'onglet Antenne s'intitule « {title} »"))
def sounds_title(context: Context, title: str) -> None:
	assert screen(context).ui.sounds_frame.title() == title


@then(parsers.re(r"l'encart « (?P<title>[^»]+) » de l'onglet Antenne est (?P<state>déplié|replié)"))
def home_panel(context: Context, title: str, state: str) -> None:
	assert expandable.is_collapsed(panel(context, title)) is (state == "replié")


@when(parsers.parse("je clique sur le titre de l'encart « {title} » de l'onglet Antenne"))
def click_title(context: Context, qtbot: QtBot, title: str) -> None:
	qtbot.mouseClick(panel(context, title), Qt.MouseButton.LeftButton, pos=QPoint(20, 5))


@when("l'écran par défaut se ferme, puis s'ouvre de nouveau")
def reopen_screen(context: Context, empty_database: Connection, qtbot: QtBot, monkeypatch: pytest.MonkeyPatch) -> None:
	screen(context).close()
	open_(context, empty_database, qtbot, monkeypatch)


@then("la table de l'airplay montre :")
def expected_table(context: Context, datatable: list[list[str]]) -> None:
	headers, *lines = datatable
	expected_list = []
	for values in lines:
		cells = []
		for v in values:
			cells.append(v.strip())
		expected_list.append(dict(zip(headers, cells, strict=True)))
	assert table(context) == expected_list, table(context)


@then(parsers.re(r"l'airplay a (?P<soon>bientôt )?été lu (?P<count>\d+) fois"))
def plays(context: Context, qtbot: QtBot, soon: str | None, count: str) -> None:
	if soon:
		wait(qtbot, lambda: len(context.plays) == int(count))
	else:
		# Laisse arriver les états publiés : aucun ne doit relire l'airplay.
		quiet(qtbot, 500, reason="un état publié qui relirait l'airplay")
	assert len(context.plays) == int(count), context.plays


@then(parsers.parse("la première ligne de la table de l'airplay est « {title} »"))
def first_line(context: Context, title: str) -> None:
	assert table(context)[0]["titre"] == title, table(context)


def error_window(context: Context) -> UnreachableDatabaseWindow:
	assert len(context.windows) == 1, context.windows
	return context.windows[0]


@then(parsers.parse("il s'arrête avec le code {code:d}, après une fenêtre d'erreur « {title} »"))
def code_and_window(context: Context, code: int, title: str) -> None:
	assert context.code == code
	assert error_window(context).windowTitle() == title


@then("la fenêtre d'erreur explique que l'interface n'est pas utilisable sans sa base de données")
def explanation(context: Context) -> None:
	text = error_window(context).text()
	assert "n'est pas utilisable" in text, text
	assert "base de données" in text, text


@then(
	parsers.parse(
		"la fenêtre d'erreur invite à lire la section « {section} » de {document}, dans le répertoire de MachinCast"
	)
)
def prompt(context: Context, section: str, document: str) -> None:
	text = error_window(context).informativeText()
	assert f"{PROJECT_DIRECTORY / document}, section « {section} »" in text, text
	assert f"\n## {section}\n" in (PROJECT_DIRECTORY / document).read_text(encoding="utf-8")


@then("la fenêtre d'erreur détaille l'erreur de PostgreSQL")
def details(context: Context) -> None:
	assert "aucune-socket" in error_window(context).detailedText()


@then(parsers.parse("le message « {pattern} » est aussi sur la sortie d'erreur"))
def also_on_output(context: Context, pattern: str) -> None:
	assert pattern in context.error_output, context.error_output


@then(parsers.parse("la fenêtre d'erreur a les boutons « {first} », « {second} » et « {third} »"))
def buttons(context: Context, first: str, second: str, third: str) -> None:
	button_list = []
	for button in error_window(context).buttons():
		button_list.append(button.text())
	texts = sorted(button_list)
	assert texts == sorted([first, second, third]), texts


@then(parsers.parse("le document {document} du répertoire de MachinCast est ouvert"))
def opened_installation(context: Context, document: str) -> None:
	assert context.opened_list == [f"file://{PROJECT_DIRECTORY / document}"], context.opened_list


@then(parsers.re(r"une fenêtre d'erreur (?P<verdict>peut|ne peut pas) s'ouvrir"))
def display_verdict(context: Context, verdict: str) -> None:
	assert context.display is (verdict == "peut")


@then(parsers.parse("Machin_interface s'arrête avec le code {code:d}, en signalant « {pattern} »"))
def binary_stop(context: Context, code: int, pattern: str) -> None:
	assert context.process is not None
	assert context.process.returncode == code, context.process.stderr
	assert pattern in context.process.stderr, context.process.stderr


@then(parsers.re(r"l'écran n'a aucun intitulé (?P<texts>«.+)"))
def without_heading_to_banner(context: Context, texts: str) -> None:
	"""https://github.com/dascritch/machincast/issues/191"""
	shown_list = set()
	for caption in screen(context).findChildren(QLabel):
		shown_list.add(caption.text())
	for text in re.findall(r"« ([^»]+) »", texts):
		assert text not in shown_list, text


@then(parsers.re(r"(?P<what>l'état du binaire lecture|l'événement à l'antenne) a pour infobulle « (?P<text>[^»]+) »"))
def banner_tooltip(context: Context, what: str, text: str) -> None:
	ui = screen(context).ui
	caption = {"l'état du binaire lecture": ui.playback_state, "l'événement à l'antenne": ui.on_air_event}[what]
	assert caption.toolTip() == text


@then(parsers.parse("l'heure a pour infobulle « {text} »"))
def hour_tooltip(context: Context, text: str) -> None:
	assert screen(context).ui.hour.toolTip() == text


# ─── Frises (https://github.com/dascritch/machincast/issues/230) ───


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » en base, pour une copie du fichier de test « (?P<file>[^»]+) », de"
		r" (?P<duration>\d+) secondes, aux silences de (?P<start>[\d,]+) s au début et (?P<end>[\d,]+) s à la fin,"
		r" sans détection de silence, aux crossfades de (?P<cd>[\d,]+) s au début et (?P<cf>[\d,]+) s à la fin"
	)
)
def sound_in_database(
	context: Context,
	empty_database: Connection,
	title: str,
	file: str,
	duration: str,
	start: str,
	end: str,
	cd: str,
	cf: str,
) -> None:
	copies = context.directory / file
	shutil.copyfile(SOUND_FILES / file, copies)
	line = empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, detected_start, detected_end, crossfade_start,"
		" crossfade_end, audited_at, audit_threshold) VALUES ('file', %s, %s, 'active', %s, %s, %s, %s, %s, now(), -40)"
		" RETURNING id",
		(
			str(copies),
			title,
			timedelta(seconds=int(duration)),
			timedelta(seconds=seconds(start)),
			timedelta(seconds=seconds(end)),
			timedelta(seconds=seconds(cd)),
			timedelta(seconds=seconds(cf)),
		),
	).fetchone()
	assert line is not None
	context.in_database[title] = (int(str(line[0])), str(copies))


@given(parsers.re(r"le sonore « (?P<title>[^»]+) » a un gain appliqué de (?P<gain>[\d,]+) dB"))
def sound_with_gain(context: Context, empty_database: Connection, title: str, gain: str) -> None:
	"""https://github.com/dascritch/machincast/issues/934 : le gain que range le plugin de normalisation du niveau."""
	empty_database.execute(
		"UPDATE sounds SET properties = jsonb_build_object('applied_gain', %s::float) WHERE id = %s",
		(seconds(gain), context.in_database[title][0]),
	)


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » a des crêtes de fin à (?P<peak>-?\d+) dB, un gain appliqué de (?P<gain>\d+) dB"
		r" et des positions de fondus « (?P<entry>\w+) » et « (?P<output>\w+) »"
	)
)
def peaks_gain_positions(
	context: Context, empty_database: Connection, title: str, peak: str, gain: str, entry: str, output: str
) -> None:
	"""https://github.com/dascritch/machincast/issues/937 : tout ce que la diffusion lit dans les propriétés."""
	loudness = {"start_peaks": [-40.0], "start_from": 0.5, "end_peaks": [float(peak)] * 2, "end_from": 0.2}
	empty_database.execute(
		"UPDATE sounds SET properties = jsonb_build_object('loudness', %s::jsonb, 'applied_gain', %s::float,"
		" 'fade_in_position', %s::text, 'fade_out_position', %s::text) WHERE id = %s",
		(json.dumps(loudness), float(gain), entry, output, context.in_database[title][0]),
	)


@then(
	parsers.re(
		r"la frise du (?P<which>sonore en cours|prochain sonore) montre bientôt les curseurs début (?P<start>[\d,]+),"
		r" fin (?P<end>[\d,]+), fade-in (?P<entry>[\d,]+) et fade-out (?P<output>[\d,]+)"
	)
)
def slider_positions(context: Context, qtbot: QtBot, which: str, start: str, end: str, entry: str, output: str) -> None:
	timeline = _timeline(context, which)
	expected = {"start": seconds(start), "end": seconds(end), "fade_in": seconds(entry), "fade_out": seconds(output)}
	wait(qtbot, lambda: timeline.sliders.keys() == expected.keys())
	for name, position in expected.items():
		assert abs(timeline.sliders[name] - position) < 0.001


@then("les frises du sonore en cours et du prochain sonore ne sont pas éditables")
def timelines_read_only(context: Context) -> None:
	opened = screen(context)
	assert not opened.ongoing_timeline.interactive
	assert not opened.next_timeline.interactive


@then("un curseur glissé sur la frise du sonore en cours ne bouge pas")
def slider_not_dragged(context: Context) -> None:
	"""https://github.com/dascritch/machincast/issues/934 : on n'y règle rien ; le pointeur n'y change pas non plus."""
	timeline = screen(context).ongoing_timeline
	before = dict(timeline.sliders)
	start = QPoint(round(timeline.seconds_to_x(before["start"])), timeline.height() // 2)
	QTest.mousePress(timeline, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start)
	QTest.mouseMove(timeline, start + QPoint(20, 0))
	assert timeline.cursor().shape() != Qt.CursorShape.SizeHorCursor
	QTest.mouseRelease(timeline, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, start + QPoint(20, 0))
	assert timeline.sliders == before


@then(
	parsers.re(
		r"le gain du (?P<which>sonore en cours|prochain sonore) est « (?P<text>[^»]+) », aligné à droite sous les"
		r" boutons, hors de l'horaire"
	)
)
def gain_aligned(context: Context, which: str, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/941 : un champ à part, à droite de la ligne d'horaire."""
	ui = screen(context).ui
	gain, schedule = {
		"sonore en cours": (ui.ongoing_gain, ui.ongoing_schedule),
		"prochain sonore": (ui.next_gain, ui.next_schedule),
	}[which]
	assert (gain.isHidden(), gain.text()) == (False, text)
	assert "dB" not in schedule.text()
	assert gain.alignment() & Qt.AlignmentFlag.AlignRight
	assert gain.geometry().right() >= schedule.geometry().right()


@then("le sonore en cours ne montre pas de gain")
def no_gain(context: Context) -> None:
	ui = screen(context).ui
	assert (ui.ongoing_gain.isHidden(), "dB" in ui.ongoing_schedule.text()) == (True, False)


@given(
	parsers.re(
		r"la banque « (?P<name>[^»]+) » en base, qui retire les silences et impose un crossfade de fin de"
		r" (?P<cf>[\d,]+) s, avec « (?P<title>[^»]+) »"
	)
)
def bank_in_database(context: Context, empty_database: Connection, name: str, cf: str, title: str) -> None:
	line = empty_database.execute(
		"INSERT INTO banks (internal_name, mode, silence_detection, crossfade_end_rule, crossfade_end)"
		" VALUES (%s, 'random', true, 'forced', %s) RETURNING id",
		(name, timedelta(seconds=seconds(cf))),
	).fetchone()
	assert line is not None
	context.banks[name] = int(str(line[0]))
	empty_database.execute(
		"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, 1)",
		(line[0], context.in_database[title][0]),
	)


@given(
	parsers.re(
		r"le binaire lecture diffuse « (?P<title>[^»]+) », (?:de la banque « (?P<bank>[^»]+) »|sans banque),"
		r" commencé à (?P<start>[\d:]+), joué depuis (?P<position>[\d,]+) seconde"
	)
)
@when(
	parsers.re(
		r"le binaire lecture diffuse « (?P<title>[^»]+) », (?:de la banque « (?P<bank>[^»]+) »|sans banque),"
		r" commencé à (?P<start>[\d:]+), joué depuis (?P<position>[\d,]+) seconde"
	)
)
def broadcasts_in_database(context: Context, title: str, bank: str | None, start: str, position: str) -> None:
	"""Un sonore en base ; la durée annoncée par la socket est celle de la partie jouée, sans les silences retirés."""
	identifier, path = context.in_database[title]
	begins = a(start)
	context.ongoing = {
		"sound_id": identifier,
		"type": "file",
		"artist": None,
		"title": title,
		"event": "Fil de nuit",
		"start": begins.isoformat(),
		"duration": 1.0,
		"estimated_end": (begins + timedelta(seconds=1.0)).isoformat(),
		"location": path,
		"position": seconds(position),
		"progress": round(seconds(position), 3),
		"bank": bank,
		"bank_id": context.banks.get((bank) or ("")),
	}
	publish(context)


@given(parsers.parse("le prochain sonore est « {title} » en base, sans banque"))
def next_in_database(context: Context, title: str) -> None:
	identifier, path = context.in_database[title]
	context.next_ = {
		"sound_id": identifier,
		"type": "file",
		"artist": None,
		"title": title,
		"event": "Fil de jour",
		"estimated_start": a("20:03:34").isoformat(),
		"duration": 2.0,
		"estimated_end": a("20:03:36").isoformat(),
		"location": path,
		"healthy": True,
	}
	publish(context)


def _timeline(context: Context, which: str) -> Timeline:
	opened = screen(context)
	if which == "sonore en cours":
		return opened.ongoing_timeline
	return opened.next_timeline


@then(
	parsers.re(
		r"le (?P<which>sonore en cours|prochain sonore) a une frise(?P<without_head>, sans tête de lecture)?"
		r"(?P<without_bar>, sans cartouche à part)?$"
	)
)
def has_timeline(context: Context, qtbot: QtBot, which: str, without_head: str | None, without_bar: str | None) -> None:
	opened = screen(context)
	timeline = _timeline(context, which)
	wait(qtbot, lambda: timeline.isVisibleTo(opened))
	if without_bar is not None:
		assert not opened.ui.ongoing_cartouche_place.isVisibleTo(opened)
	if without_head is not None:
		assert timeline.head is None


@then(parsers.re(r"le (?P<which>sonore en cours|prochain sonore) (?:a un cartouche, sans|n'a pas de) frise"))
def without_timeline(context: Context, which: str) -> None:
	opened = screen(context)
	assert not _timeline(context, which).isVisibleTo(opened)
	if which == "sonore en cours":
		assert opened.ui.ongoing_cartouche_place.isVisibleTo(opened)


@then(parsers.parse("la frise du sonore en cours montre bientôt les zones :"))
def ongoing_areas(context: Context, qtbot: QtBot, datatable: list[list[str]]) -> None:
	timeline = _timeline(context, "sonore en cours")
	wait(qtbot, lambda: timeline.plan is not None)
	assert timeline.plan is not None
	fetched_list = []
	for area in timeline.plan.areas():
		fetched_list.append(
			[
				area.name,
				f"{area.start:.2f}".replace(".", ","),
				f"{area.end:.2f}".replace(".", ","),
				HATCHINGS[area.hatching],
				area.tooltip,
			]
		)
	row_list = []
	for row in datatable[1:]:
		cell_list = []
		for cell in row:
			cell_list.append(cell.strip())
		row_list.append(cell_list)
	assert fetched_list == row_list


@then(
	parsers.re(r"la frise du prochain sonore montre bientôt les zones (?P<names>«.+»), ses silences joués à l'antenne")
)
def next_areas(context: Context, qtbot: QtBot, names: str) -> None:
	timeline = _timeline(context, "prochain sonore")
	wait(qtbot, lambda: timeline.plan is not None)
	assert timeline.plan is not None
	areas = timeline.plan.areas()
	area_list = []
	for area in areas:
		area_list.append(area.name)
	assert area_list == re.findall(r"« ([^»]+) »", names)
	area_set = set()
	for area in areas:
		if area.name.startswith("silence"):
			area_set.add(area.hatching)
	assert area_set == {"pale"}


@then(
	parsers.parse(
		"la tête de lecture de la frise du sonore en cours est à {position} seconde, la position jouée comptée depuis"
		" le début de la lecture"
	)
)
def head(context: Context, qtbot: QtBot, position: str) -> None:
	timeline = _timeline(context, "sonore en cours")
	wait(qtbot, lambda: (timeline.head is not None) and (abs(timeline.head - seconds(position)) < 0.001))


@when(parsers.re(r"la forme d'onde de la frise du (?P<which>sonore en cours|prochain sonore) est bientôt complète"))
@then(parsers.re(r"la forme d'onde de la frise du (?P<which>sonore en cours|prochain sonore) est bientôt complète"))
def full_shape(context: Context, qtbot: QtBot, which: str) -> None:
	timeline = _timeline(context, which)

	def finished() -> bool:
		return (timeline.shape is not None) and (timeline.shape.finished)

	wait(qtbot, finished)
	assert (timeline.shape is not None) and (timeline.shape.error is None), timeline.remark()
	assert max(timeline.shape.amplitudes(0.6, 1.4)) > 0.4
	if which == "prochain sonore":
		context.next_shape = timeline.shape


@then("la forme d'onde du prochain sonore ne commence qu'une fois celle du sonore en cours finie")
def shapes_in_turn(context: Context, qtbot: QtBot) -> None:
	"""À chaque tour de la boucle, jamais deux calculs en cours ; et le suivant ne finit qu'après le premier."""
	ongoing, following = _timeline(context, "sonore en cours"), _timeline(context, "prochain sonore")

	def in_turn() -> bool:
		first, second = ongoing.shape, following.shape
		assert (first is not None) and (second is not None)
		assert not ((second.started) and (not first.finished)), "le prochain a commencé avant la fin du sonore en cours"
		return second.finished

	wait(qtbot, lambda: (ongoing.shape is not None) and (following.shape is not None))
	assert (ongoing.shape is not None) and (following.shape is not None)
	assert ongoing.shape.started
	assert not following.shape.started, "le prochain a commencé en même temps que le sonore en cours"
	wait(qtbot, in_turn)


@then("le cache disque des formes d'onde contient une entrée")
def waveform_cache_entry(qtbot: QtBot) -> None:
	wait(qtbot, lambda: len(list(default_directory().rglob("*.npz"))) == 1)


@then("la frise du sonore en cours dessine bientôt la forme d'onde qu'avait le prochain sonore")
def same_shape(context: Context, qtbot: QtBot) -> None:
	timeline = _timeline(context, "sonore en cours")
	assert context.next_shape is not None
	wait(qtbot, lambda: timeline.shape is context.next_shape)


@when("je clique au milieu de la frise du sonore en cours")
def click_timeline(context: Context, qtbot: QtBot) -> None:
	timeline = _timeline(context, "sonore en cours")
	wait(qtbot, lambda: timeline.isVisibleTo(screen(context)))
	context.requested_positions = []
	timeline.placed.connect(context.requested_positions.append)
	before = timeline.head
	qtbot.mouseClick(timeline, Qt.MouseButton.LeftButton, pos=timeline.rect().center())
	assert timeline.head == before


@then("la frise du sonore en cours n'a demandé aucune position")
def no_position(context: Context) -> None:
	assert context.requested_positions == []


@then(parsers.parse("le plan du sonore « {title} » n'a été lu qu'une fois en base"))
def fetched_times_plan(context: Context, title: str) -> None:
	assert context.fetched_plans.count(context.in_database[title][0]) == 1, context.fetched_plans


def _top(context: Context, widget: QWidget) -> int:
	"""L'ordonnée du haut d'un élément, dans l'écran."""
	return widget.mapTo(screen(context), QPoint(0, 0)).y()


@then("les frises du sonore en cours et du prochain sonore sont au-dessus de leur titre, à la même hauteur")
def timelines_in_head(context: Context, qtbot: QtBot) -> None:
	opened = screen(context)
	ongoing, next_ = opened.ongoing_timeline, opened.next_timeline
	wait(qtbot, lambda: (ongoing.isVisible()) and (next_.isVisible()))
	assert _top(context, ongoing) == _top(context, next_)
	assert _top(context, ongoing) + ongoing.height() <= _top(context, opened.ui.ongoing_title)
	assert _top(context, next_) + next_.height() <= _top(context, opened.ui.next_title)


@then("le temps qui reste au sonore en cours est écrit au milieu de sa frise, sans autre ligne sous elle")
def remains_in_timeline(context: Context) -> None:
	opened = screen(context)
	timeline = opened.ongoing_timeline
	assert timeline.legend.startswith("reste "), timeline.legend
	assert timeline.legend_background() is not None
	assert not hasattr(opened.ui, "en_cours_reste")
	space = opened.ui.ongoing_layout.spacing()
	assert _top(context, timeline) + timeline.height() + space >= _top(context, opened.ui.ongoing_title) - 1


@when("la colonne de l'antenne est plus haute qu'il ne lui faut")
def high_column(context: Context, qtbot: QtBot) -> None:
	"""Les frises font les sonores plus hauts que la colonne de l'antenne ne le demande : il y a de la hauteur à
	prendre. Sans assez de hauteur, l'écran s'allonge, comme sur un poste où les textes sont plus grands."""
	opened = screen(context)
	column = opened.ui.on_air_column
	opened.ui.ongoing_frame.setMinimumHeight(column.sizeHint().height() + 2 * HEIGHT)
	wait(qtbot, lambda: column.height() > column.sizeHint().height() + HEIGHT)


@then("le VU-mètre de l'antenne occupe sa colonne : ses voyants gardent leur hauteur, il prend le reste")
def vu_meter_in_column(context: Context) -> None:
	ui = screen(context).ui
	for light in (ui.clipping_light, ui.dead_air_light):
		# Un texte qui passe à la ligne a la hauteur de ses lignes, à sa largeur.
		expected = light.sizeHint().height()
		if light.hasHeightForWidth():
			expected = light.heightForWidth(light.width())
		assert light.height() == expected, (light.objectName(), light.height(), expected)
	assert ui.on_air_column.height() == ui.ongoing_frame.height()


# ─── Emplacement d'un sonore (https://github.com/dascritch/machincast/issues/344) ───


@pytest.fixture
def opened_folders(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
	"""Les dossiers ouverts dans le gestionnaire de fichiers, à sa place."""
	folders: list[Path] = []
	monkeypatch.setattr(dialogs, "open_folder", folders.append)
	return folders


def _entries(text: str) -> list[str]:
	return re.findall(r"« ([^»]+) »", text)


def _texts(menu: QMenu) -> list[str]:
	texts = []
	for action in menu.actions():
		texts.append((action.text()) or ("—"))
	return texts


def _block_menu(context: Context, which: str) -> QMenu | None:
	opened = screen(context)
	if which == "sonore en cours":
		return opened.ongoing_menu()
	return opened.next_menu()


def _row(model: QStandardItemModel, title: str) -> int:
	row_list = []
	for candidate_row in range(model.rowCount()):
		found = False
		for column in range(model.columnCount()):
			if model.index(candidate_row, column).data() == title:
				found = True
				break
		if found:
			row_list.append(candidate_row)
	(row,) = row_list
	return row


def _table_menu(context: Context, table: str, title: str) -> QMenu | None:
	opened = screen(context)
	return opened.sounds_menu(opened.sounds_model.index(_row(opened.sounds_model, title), 0))


def _choose(menu: QMenu | None, entry: str) -> None:
	"""Une entrée d'un sous-menu s'écrit « sous-menu › entrée » (https://github.com/dascritch/machincast/issues/530)."""
	assert menu is not None
	find_entry(menu, entry).trigger()


@given(
	parsers.re(
		r"le passage « (?P<title>[^»]+) » de l'airplay a pour emplacement « (?P<location>[^»]+) »"
		r"(?P<deleted>, son sonore supprimé depuis)?$"
	)
)
def play_location(empty_database: Connection, title: str, location: str, deleted: str | None) -> None:
	"""L'airplay recopie l'emplacement au passage : il reste celui du passage, même le sonore effacé de la base."""
	empty_database.execute("UPDATE airplay SET location = %s WHERE title = %s", (location, title))
	if deleted:
		empty_database.execute("UPDATE airplay SET sound_id = NULL WHERE title = %s", (title,))


@when(parsers.re(r"je choisis « (?P<entry>[^»]+) » au clic droit sur le (?P<which>sonore en cours|prochain sonore)$"))
def choose_in_block(context: Context, opened_folders: list[Path], entry: str, which: str) -> None:
	_choose(_block_menu(context, which), entry)


@when(
	parsers.re(
		r"je choisis « (?P<entry>[^»]+) » au clic droit sur la ligne « (?P<title>[^»]+) » (?P<table>de l'airplay)$"
	)
)
def choose_in_line(context: Context, opened_folders: list[Path], entry: str, title: str, table: str) -> None:
	_choose(_table_menu(context, table, title), entry)


@then(parsers.re(r"le (?P<which>sonore en cours|prochain sonore) n'a pas de ligne « Emplacement »"))
def without_location(context: Context, which: str) -> None:
	ui = screen(context).ui
	prefix = "next"
	if which == "sonore en cours":
		prefix = "ongoing"
	assert getattr(ui, f"{prefix}_location").isHidden()
	assert getattr(ui, f"{prefix}_location_heading").isHidden()


@then(parsers.re(r"le clic droit sur le (?P<which>sonore en cours|prochain sonore) finit par (?P<entries>«.+»)$"))
def block_menu_ends(context: Context, which: str, entries: str) -> None:
	menu = _block_menu(context, which)
	assert menu is not None
	expected_list = _entries(entries)
	assert _texts(menu)[-len(expected_list) :] == expected_list, _texts(menu)


@then("le clic droit sur le sonore en cours n'ouvre aucun menu")
def no_block_menu(context: Context) -> None:
	assert screen(context).ongoing_menu() is None


@then("le clic droit sur le sonore en cours propose :")
def ongoing_menu_offers(context: Context, datatable: list[list[str]]) -> None:
	"""Un séparateur s'écrit « — »."""
	menu = screen(context).ongoing_menu()
	assert menu is not None
	_offers(menu, datatable)


@then(parsers.parse("le sous-menu « {title} » du clic droit sur le sonore en cours propose :"))
def ongoing_submenu_offers(context: Context, title: str, datatable: list[list[str]]) -> None:
	"""https://github.com/dascritch/machincast/issues/530"""
	menu = screen(context).ongoing_menu()
	assert menu is not None
	_offers(submenu_of(menu, title), datatable)


def _offers(menu: QMenu, datatable: list[list[str]]) -> None:
	_headers, *rows = datatable
	obtained = []
	for action in menu.actions():
		if action.isSeparator():
			obtained.append(["—", "", ""])
		else:
			state = "inactive"
			if action.isEnabled():
				state = "active"
			tooltip = action.toolTip()
			if tooltip == action.text():
				tooltip = ""
			obtained.append([action.text(), state, tooltip])
	expected = []
	for row in rows:
		cells = []
		for cell in row:
			cells.append(cell.strip())
		expected.append(cells)
	assert obtained == expected


@then(parsers.parse("l'écran par défaut a demandé l'interruption « {item} »"))
def requested_interruption(context: Context, item: str) -> None:
	assert context.interruptions == [item]


@then(
	parsers.re(
		r"le clic droit sur la ligne « (?P<title>[^»]+) » (?P<table>de l'airplay|des sonores à venir) propose "
		r"(?P<entries>«.+»)$"
	)
)
def line_menu_offers(context: Context, title: str, table: str, entries: str) -> None:
	menu = _table_menu(context, table, title)
	assert menu is not None
	assert _texts(menu) == _entries(entries), _texts(menu)


@then(parsers.parse("le presse-papiers contient « {text} »"))
def clipboard_holds(text: str) -> None:
	clipboard = QGuiApplication.clipboard()
	assert clipboard is not None
	assert clipboard.text() == text, clipboard.text()


@then(parsers.parse("le dossier « {folder} » a été ouvert"))
def folder_opened(opened_folders: list[Path], folder: str) -> None:
	assert opened_folders[-1:] == [Path(folder)], opened_folders


# ─── Mémoire tampon d'un feed (https://github.com/dascritch/machincast/issues/351) ───


@when(parsers.parse("la mémoire tampon du stream en cours contient {level} seconde sur {target:d}"))
def buffer_level(context: Context, level: str, target: int) -> None:
	assert context.ongoing is not None
	context.ongoing["buffer"] = {"level": seconds(level), "target": float(target)}
	publish(context)


@then("le sonore en cours n'a pas de mémoire tampon")
def without_buffer(context: Context) -> None:
	ui = screen(context).ui
	assert ui.ongoing_buffer.isHidden()
	assert ui.ongoing_buffer_heading.isHidden()


@then(parsers.parse("la mémoire tampon du sonore en cours montre bientôt « {text} », remplie à {percent:d} %"))
def buffer_shown(context: Context, qtbot: QtBot, text: str, percent: int) -> None:
	bar = screen(context).ui.ongoing_buffer

	def shown() -> None:
		assert not bar.isHidden()
		assert bar.text() == text, bar.text()
		assert round(100 * bar.value() / bar.maximum()) == percent

	qtbot.waitUntil(shown, timeout=3000)


# ─── L'entrée audio du sonore en cours ou du prochain (https://github.com/dascritch/machincast/issues/625) ───


@given(parsers.parse("l'onglet Antenne écoute la sortie « {output} », le poste voyant les entrées « {devices} »"))
def listened_output(context: Context, output: str, devices: str) -> None:
	context.audio = Audio(output=output, device=None, preview="preecoute-factice")  # type: ignore[arg-type]
	context.sound_ports = replace(context.sound_ports, levels=InMemoryLevels(re.findall(r"[^ ,]+", devices)))


@given(
	parsers.re(
		r"le binaire lecture diffuse l'entrée « (?P<title>[^»]+) » sur « (?P<device>[^»]+) » dans « (?P<event>[^»]+) »,"
		r" commencé à (?P<start>[\d:]+)"
	)
)
def broadcasts_input(context: Context, title: str, device: str, event: str, start: str) -> None:
	context.ongoing = {
		"sound_id": 7,
		"type": "stream",
		"artist": None,
		"title": title,
		"event": event,
		"start": a(start).isoformat(),
		"duration": None,
		"estimated_end": None,
		"location": f"input:{device}",
		"position": 30.0,
		"progress": None,
	}
	publish(context)


@given(parsers.parse("le prochain sonore est l'entrée « {title} » sur « {device} » dans « {event} »"))
def next_input(context: Context, title: str, device: str, event: str) -> None:
	context.next_ = {
		"sound_id": 8,
		"type": "stream",
		"artist": None,
		"title": title,
		"event": event,
		"estimated_start": None,
		"duration": None,
		"estimated_end": None,
		"location": f"input:{device}",
		"healthy": None,
	}
	publish(context)


@then(
	parsers.re(
		r"le VU-mètre de l'entrée du (?P<which>sonore en cours|prochain sonore) montre bientôt sa modulation"
		r"(?:, avec l'infobulle « (?P<tip>[^»]+) »)?$"
	)
)
def input_modulation(context: Context, qtbot: QtBot, which: str, tip: str | None) -> None:
	level = screen(context).input_levels[_which(which)]
	qtbot.waitUntil(lambda: level.meter.levels != [], timeout=WAITING)
	assert level.isVisibleTo(screen(context))
	assert not level.unavailable.isVisibleTo(level)
	if tip is not None:
		assert level.toolTip() == tip


@then(parsers.re(r"le (?P<which>sonore en cours|prochain sonore) n'a pas de VU-mètre d'entrée"))
def without_input_level(context: Context, which: str) -> None:
	level = screen(context).input_levels[_which(which)]
	assert level.isHidden()
	assert not level.monitor.active()


@then(parsers.parse("à la place du VU-mètre de l'entrée du prochain sonore, l'onglet dit « {text} »"))
def input_not_found(context: Context, qtbot: QtBot, text: str) -> None:
	level = screen(context).input_levels["next"]
	qtbot.waitUntil(lambda: level.unavailable.text() == text, timeout=WAITING)
	assert not level.meter.isVisibleTo(level)


@then("le flux du prochain sonore ne se teste pas")
def no_stream_trial(context: Context) -> None:
	assert screen(context).ui.test_next_stream.isHidden()


def _which(text: str) -> str:
	if text == "sonore en cours":
		return "ongoing"
	return "next"


# ─── Liseré, relecture (https://github.com/dascritch/machincast/issues/674) ───


@given(parsers.parse("Machin player lancé à {hour}"))
def launched(empty_database: Connection, hour: str) -> None:
	"""Sa ligne « start » du log, comme machincast.runs la note."""
	empty_database.execute(
		"INSERT INTO log (logged_at, level, kind, message) VALUES (%s, 'info', 'start', 'Machin_player 0.9.1, pid 42')",
		(datetime.fromisoformat(f"2026-10-16T{hour}").astimezone(),),
	)


@when(parsers.parse("le passage « {title} » finit à {hour}"))
def play_ends(empty_database: Connection, title: str, hour: str) -> None:
	end = datetime.fromisoformat(f"2026-10-16T{hour}").astimezone()
	empty_database.execute(
		"UPDATE airplay SET ended_at = %s, played_duration = %s - started_at, without_incident = true"
		" WHERE title = %s AND ended_at IS NULL",
		(end, end, title),
	)


def _shown_screen(context: Context, qtbot: QtBot) -> None:
	opened = screen(context)
	opened.resize(1400, 900)
	opened.show()
	settle(qtbot)


def _white_on_left(context: Context, qtbot: QtBot, row: int) -> bool:
	"""Du blanc sur fond rouge contre le bord gauche de la première colonne : l'ancien onglet « LIVE ». Les 3 premiers
	pixels seuls : le texte de l'heure, blanc sur rouge depuis https://github.com/dascritch/machincast/issues/858, ne
	commence qu'après la marge de la cellule."""
	table_view = screen(context).ui.sounds_table
	image = table_view.viewport().grab().toImage()
	ratio = image.devicePixelRatio()
	cell = table_view.visualRect(screen(context).sounds_model.index(row, 0))
	red = 0
	white = 0
	for x in range(round((cell.left() + 1) * ratio), round((cell.left() + 3) * ratio)):
		for y in range(round((cell.top() + 3) * ratio), round((cell.bottom() - 2) * ratio)):
			color = image.pixelColor(x, y)
			if _red(image, x, y):
				red += 1
			if min(color.red(), color.green(), color.blue()) > 200:
				white += 1
	return (red > 0) and (white > 0)


@then("aucune ligne du tableau des sonores ne porte d'étiquette « LIVE »")
def no_live_label(context: Context, qtbot: QtBot) -> None:
	_shown_screen(context, qtbot)
	found = []
	for row in range(screen(context).sounds_model.rowCount()):
		found.append(_white_on_left(context, qtbot, row))
	assert not any(found), found


@given("l'airplay de l'onglet Antenne relu toutes les 0,1 seconde")
def quick_recheck(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(screen_module, "AIRPLAY_RECHECK", 100)


@then(parsers.parse("la ligne « {title} » du tableau des sonores n'est bientôt plus en lecture"))
def no_longer_playing(context: Context, qtbot: QtBot, title: str) -> None:
	wait(qtbot, lambda: not _playing_rows(context, qtbot)[title])


@then(parsers.re(r"les titres du tableau des sonores sont (?P<titles>«.+»)"))
def sound_titles(context: Context, titles: str) -> None:
	model = screen(context).sounds_model
	found = []
	for row in range(model.rowCount()):
		found.append(model.index(row, 4).data())
	assert found == re.findall(r"« ([^»]+) »", titles)


@then(parsers.parse("la frise du prochain sonore a sa tête de lecture à {position} secondes"))
def next_head(context: Context, qtbot: QtBot, position: str) -> None:
	timeline = _timeline(context, "prochain sonore")
	wait(qtbot, lambda: (timeline.head is not None) and (abs(timeline.head - seconds(position)) < 0.5))


@then("la tête de lecture de la frise du prochain sonore est mise en évidence, pas celle du sonore en cours")
def emphasized_next_head(context: Context) -> None:
	assert screen(context).next_timeline.head_emphasis
	assert not screen(context).ongoing_timeline.head_emphasis

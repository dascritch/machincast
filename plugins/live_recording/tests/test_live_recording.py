"""Scénarios de l'enregistrement du direct (https://github.com/dascritch/machincast/issues/733).

Le flux vient d'un serveur du poste (tests.stream), l'entrée audio est la factice de la configuration de test ; GStreamer
décode, encode et écrit vraiment, dans le répertoire du scénario. Le dépôt est une doublure en mémoire.
"""

import base64
import os
import re
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest
from machincast_live_recording import recorder as recording
from machincast_live_recording.live_source import LiveSource
from machincast_live_recording.recorder import Recorder, unwritable
from machincast_live_recording.recordings import Settings, file_name, settings_from
from machincast_live_recording.window import RecordingSettings
from PySide6.QtCore import Qt
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from recording_doubles import InMemoryRecordings
from tests.database_fixtures import configuration_test
from tests.stream import StreamServer

from machincast.devices import INPUT_ADDRESS
from machincast.player.mixdown_gstreamer import GStreamerSounds
from machincast.plugins.cast import Sound
from machincast.shared.cast_orders import NotDone
from machincast.shared.feed_access import BASIC, Authentication
from machincast.shared.montage import Segment
from machincast.sound_writer import EncodingFailed, SoundWriter

PLUGIN = Path(__file__).resolve().parents[1]
scenarios(str(PLUGIN / "tests" / "features" / "live_recording.feature"))

DELAY = 15_000
"""Millisecondes laissées à ce qui doit arriver."""
QUOTED = re.compile(r"« ([^»]*) »")


class Writers(SoundWriter):
	"""Ceux que les enregistrements ont ouverts, pour savoir ce qui est écrit."""

	opened: list[SoundWriter] = []  # vidée à chaque scénario

	def __init__(self, *given: Any) -> None:
		super().__init__(*given)
		self.opened.append(self)


@dataclass
class Bench:
	directory: Path
	server: StreamServer
	repository: InMemoryRecordings
	recorder: Recorder
	feeds: dict[str, int] = field(default_factory=dict)
	addresses: dict[str, str] = field(default_factory=dict)
	on_air: str | None = ""
	now: datetime = datetime(2026, 10, 20, 20).astimezone()
	attempts: int = 0
	written: int = 0
	"""Les fichiers déjà commencés à l'étape d'avant."""
	orders: list[Mapping[str, Any]] = field(default_factory=list)
	answer: str | None = ""
	"""Ce que Machin cast répond du répertoire ; None, arrêté."""
	sessions: list[recording.Session] = field(default_factory=list)

	def change(self, **changed: Any) -> None:
		self.repository.write_settings(replace(self.repository.settings(), **changed))

	def check(self, feed: int) -> None:
		self.change(feeds=(*self.repository.settings().feeds, feed))

	def ask(self, order: Mapping[str, Any]) -> dict[str, Any]:
		self.orders.append(order)
		if self.answer is None:
			raise NotDone("Machin cast est arrêté")
		return {"problem": self.answer}

	def start(self, title: str, feed: int | None, address: str) -> None:
		self.on_air = address
		sound = Sound(self.repository.add_sound(feed), "Radio Exemple", "", title, self.now, None)
		self.recorder.sound_start({"sound": sound, "instant": self.now})
		if self.recorder.session is not None:
			self.sessions.append(self.recorder.session)

	def finish(self) -> None:
		for session in self.sessions:
			session.join(DELAY / 1000)
			assert not session.is_alive()

	def files(self) -> list[str]:
		return sorted(path.name for path in self.directory.iterdir())


@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Bench]:
	monkeypatch.setattr(recording, "RETRY", 0.1)
	monkeypatch.setattr(recording, "PATIENCE", 5)
	monkeypatch.setattr(recording, "SoundWriter", Writers)
	Writers.opened.clear()
	directory, server, repository = tmp_path / "enregistrements", StreamServer(), InMemoryRecordings()
	directory.mkdir()

	def open_source(address: str, authentication: Authentication | None) -> LiveSource:
		made.attempts += 1
		return LiveSource(address, configuration_test().audio, authentication)

	made = Bench(
		directory,
		server,
		repository,
		Recorder(repository.opened, lambda: made.on_air, open_source, lambda: made.now),
	)
	yield made
	made.recorder.air_stop({})
	server.shut_down()


@pytest.fixture
def opened(bench: Bench, qtbot: QtBot) -> Callable[[], RecordingSettings]:
	"""Ouvre la fenêtre du plugin, la première fois, puis la rend."""
	windows: list[RecordingSettings] = []

	def window() -> RecordingSettings:
		if windows == []:
			windows.append(RecordingSettings(bench.repository.opened, bench.ask))
			qtbot.addWidget(windows[0])
			windows[0].show()
		return windows[0]

	return window


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("l'enregistrement du direct réglé sur un répertoire vide, en « {extension} »"))
def adjusted(bench: Bench, extension: str) -> None:
	bench.change(directory=str(bench.directory), extension=extension)


@given(parsers.parse("l'enregistrement se fait en « {extension} »"))
def other_format(bench: Bench, extension: str) -> None:
	bench.change(extension=extension)


@given(parsers.re("le feed « (?P<name>[^»]+) », en ligne(?P<checked>, coché)?"))
def online_feed(bench: Bench, name: str, checked: str | None) -> None:
	bench.server.in_line[name] = True
	bench.feeds[name], bench.addresses[name] = bench.repository.add_feed(name), bench.server.address(name)
	if checked is not None:
		bench.check(bench.feeds[name])


@given(parsers.parse("le serveur de « {name} » demande le compte « {user} » et le mot de passe « {password} »"))
def protected(bench: Bench, name: str, user: str, password: str) -> None:
	account = base64.b64encode(f"{user}:{password}".encode()).decode()
	bench.server.required[name] = ("Authorization", f"Basic {account}")


@given(parsers.parse("le feed « {name} » a le compte « {user} » et le mot de passe « {password} »"))
def account(bench: Bench, name: str, user: str, password: str) -> None:
	bench.repository.protect(bench.feeds[name], Authentication(BASIC, user, secret=password))


@given(parsers.parse("le feed « {name} » a aucun mot de passe"))
def no_account(name: str) -> None: ...


@given(parsers.parse("l'entrée audio « {name} », cochée"))
def audio_input(bench: Bench, name: str) -> None:
	bench.feeds[name], bench.addresses[name] = bench.repository.add_feed(name), f"{INPUT_ADDRESS}table"
	bench.check(bench.feeds[name])


@given(parsers.parse("il est « {instant} »"))
@when(parsers.parse("il est « {instant} »"))
def time_is(bench: Bench, instant: str) -> None:
	bench.now = datetime.fromisoformat(instant).astimezone()


@given(parsers.parse("le flux de « {name} » est hors ligne"))
def offline(bench: Bench, name: str) -> None:
	bench.server.in_line[name] = False


@given(parsers.parse("le flux de « {name} » est gelé"))
def frozen(bench: Bench, name: str) -> None:
	bench.server.frozen_list.add(name)


@given("le répertoire des enregistrements n'existe plus")
def removed_directory(bench: Bench) -> None:
	bench.directory.rmdir()


@given("l'encodeur échoue")
def broken_encoder(monkeypatch: pytest.MonkeyPatch) -> None:
	class Broken(Writers):
		def write(self, _sound: Any) -> None:
			self.error = "panne de l'encodeur"
			raise EncodingFailed(self.error)

	monkeypatch.setattr(recording, "SoundWriter", Broken)


@given("la base du plugin est injoignable")
def unreachable(bench: Bench) -> None:
	bench.repository.reachable = False


@given("Machin cast est arrêté")
def no_cast(bench: Bench) -> None:
	bench.answer = None


@given("rien de plus")
def nothing_more() -> None: ...


@given(parsers.parse("une banque au répertoire « {directory} »"))
def bank(bench: Bench, directory: str) -> None:
	bench.repository.add_bank(directory)


@given(parsers.parse("Machin cast répond « {answer} »"))
def cast_answers(bench: Bench, answer: str) -> None:
	bench.answer = answer


@given(parsers.parse("un répertoire {state}"), target_fixture="place")
def place(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, state: str) -> str:
	if state == "absent":
		return str(tmp_path / "absent")
	# Le compte des tests peut écrire partout : seule la réponse du système change.
	monkeypatch.setattr(os, "access", lambda _path, _mode: state == "où il peut écrire")
	return str(tmp_path)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("« {title} », qui suit « {feed} », prend l'antenne"))
def stream_starts(bench: Bench, title: str, feed: str) -> None:
	bench.start(title, bench.feeds[feed], bench.addresses[feed])


@when(parsers.parse("« {title} », un stream sans feed, prend l'antenne"))
def lone_stream_starts(bench: Bench, title: str) -> None:
	bench.start(title, None, bench.server.address("Studio"))


@when("un fichier prend l'antenne")
def file_starts(bench: Bench) -> None:
	bench.start("Café à minuit", None, "")
	bench.finish()


@when("un blanc suit le direct")
def dead_air(bench: Bench) -> None:
	bench.on_air = ""


@when("Machin player ne donne plus de nouvelles")
def no_news(bench: Bench) -> None:
	bench.on_air = None


@when("1 seconde de plus s'enregistre dans le même fichier")
def recorded_further(qtbot: QtBot) -> None:
	(writer,) = Writers.opened
	until = writer.frames + writer.sampling
	qtbot.waitUntil(lambda: writer.frames >= until, timeout=DELAY)


@when("l'antenne finit")
def antenna_ends(bench: Bench) -> None:
	bench.recorder.air_stop({})


@when(parsers.re(r"(?P<seconds>\d+) secondes? de son s'enregistren?t?"))
def recorded(bench: Bench, qtbot: QtBot, seconds: str) -> None:
	def enough() -> bool:
		if len(Writers.opened) == bench.written:
			return False
		writer = Writers.opened[-1]
		return writer.frames >= int(seconds) * writer.sampling

	qtbot.waitUntil(enough, timeout=DELAY)
	bench.written = len(Writers.opened)


@when(parsers.parse("le flux de « {name} » tombe, à « {instant} »"))
def falls(bench: Bench, qtbot: QtBot, name: str, instant: str) -> None:
	bench.now = datetime.fromisoformat(instant).astimezone()
	bench.server.in_line[name] = False
	qtbot.waitUntil(lambda: bench.repository.incidents != [], timeout=DELAY)


@when(parsers.parse("le flux de « {name} » revient"))
def comes_back(bench: Bench, name: str) -> None:
	bench.server.in_line[name] = True


@when(parsers.parse("l'enregistrement essaie {count:d} fois"))
def attempts(bench: Bench, qtbot: QtBot, count: int) -> None:
	# Un essai de plus : le dernier compté est fini.
	qtbot.waitUntil(lambda: bench.attempts > count, timeout=DELAY)


@when("la fenêtre du plugin s'ouvre")
def opens(opened: Callable[[], RecordingSettings]) -> None:
	opened()


@when(parsers.parse("je choisis le format « {format_} » et la qualité « {quality} »"))
def choose_format(opened: Callable[[], RecordingSettings], format_: str, quality: str) -> None:
	opened().format.setCurrentText(format_)
	opened().rate.setCurrentText(quality)


def item(window: RecordingSettings, name: str) -> Any:
	(found,) = window.sources.findItems(name, Qt.MatchFlag.MatchExactly)
	return found


@when(parsers.parse("je coche « {checked} », et je décoche « {unchecked} »"))
def check(opened: Callable[[], RecordingSettings], checked: str, unchecked: str) -> None:
	item(opened(), checked).setCheckState(Qt.CheckState.Checked)
	item(opened(), unchecked).setCheckState(Qt.CheckState.Unchecked)


@when(parsers.re("je tape le répertoire « (?P<directory>[^»]*) »"))
def type_directory(opened: Callable[[], RecordingSettings], directory: str) -> None:
	opened().directory.setText(directory)


@when("j'enregistre les réglages du plugin")
def save(opened: Callable[[], RecordingSettings]) -> None:
	opened().save_button.click()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re("le répertoire contient(?P<now> aussitôt)? (?P<names>.+)"))
def contains(bench: Bench, qtbot: QtBot, now: str | None, names: str) -> None:
	expected = QUOTED.findall(names)
	if now is None:
		qtbot.waitUntil(lambda: bench.files() == expected, timeout=DELAY)
	assert bench.files() == expected


@then("le répertoire est vide")
def empty(bench: Bench) -> None:
	assert bench.files() == []


@then(parsers.parse("chaque enregistrement donne du son, au moins {seconds:d} secondes"))
def sounds(bench: Bench, seconds: int) -> None:
	for path in bench.directory.iterdir():
		decoded = GStreamerSounds().open(Segment(0, seconds, str(path), None, ((0, 1),)))
		heard = decoded.read(seconds * 44100)
		decoded.close()
		assert len(heard) == seconds * 44100
		assert abs(heard).max() > 0.01


@then("rien ne s'enregistre")
def nothing(bench: Bench) -> None:
	assert (bench.recorder.session, bench.attempts, bench.files()) == (None, 0, [])


@then("plus rien ne s'enregistre")
def nothing_more_recorded(bench: Bench) -> None:
	bench.finish()
	assert bench.attempts == 1


@then("aucun incident n'est noté")
def no_incident(bench: Bench) -> None:
	assert bench.repository.incidents == []


@then(parsers.parse("un incident dit que « {title} » ne s'enregistre pas"))
def incident(bench: Bench, title: str) -> None:
	assert bench.repository.incidents == [f"« {title} » ne s'enregistre pas : la source s'est arrêtée"]


@then(parsers.parse("un seul incident dit « {text} »"))
def one_incident(bench: Bench, text: str) -> None:
	(found,) = bench.repository.incidents
	assert text in found


@then(parsers.parse("aucun incident ne dit « {text} »"))
def never_says(bench: Bench, caplog: pytest.LogCaptureFixture, text: str) -> None:
	"""Ni le journal."""
	assert text not in "".join(bench.repository.incidents) + caplog.text


@then(parsers.parse("le journal dit « {text} »"))
def logged(caplog: pytest.LogCaptureFixture, text: str) -> None:
	assert text in caplog.text


@then(parsers.re("l'enregistrement de « (?P<title>.*?) » s'appelle « (?P<name>.+) »"))
def named(bench: Bench, title: str, name: str) -> None:
	assert file_name(title, bench.now, ".flac") == name


@then(
	parsers.parse("des réglages au format « {extension} », à {rate:d} kb/s, donnent « {found} » et {given_rate:d} kb/s")
)
def unknown_settings(extension: str, rate: int, found: str, given_rate: int) -> None:
	assert settings_from({"extension": extension, "rate": rate}) == Settings(extension=found, rate=given_rate)


@then(parsers.parse("Machin cast répond {answer}"))
def answers(place: str, answer: str) -> None:
	expected = QUOTED.findall(answer)
	if expected == []:
		assert unwritable(place) == ""
	else:
		assert unwritable(place).startswith(expected[0])


@then(parsers.re("les sources sont (?P<sources>.+)"))
def shown_sources(opened: Callable[[], RecordingSettings], sources: str) -> None:
	states = []
	window = opened()
	for row in range(window.sources.count()):
		shown = window.sources.item(row)
		state = {Qt.CheckState.Checked: "coché", Qt.CheckState.Unchecked: "décoché"}[shown.checkState()]
		states.append(f"« {shown.text()} » {state}")
	assert ", ".join(states) == sources


@then(parsers.parse("la taille estimée commence par « {text} »"))
def estimated(opened: Callable[[], RecordingSettings], text: str) -> None:
	assert opened().estimate.text().startswith(text), opened().estimate.text()


@then("la qualité est grisée")
def no_quality(opened: Callable[[], RecordingSettings]) -> None:
	assert not opened().rate.isEnabled()


@then(parsers.re("« Enregistrer » (?P<negation>n')?est (?:pas )?grisé"))
def save_state(opened: Callable[[], RecordingSettings], negation: str | None) -> None:
	assert opened().save_button.isEnabled() == (negation is not None)


@then(parsers.parse("« {name} » s'enregistre en « {extension} » à {rate:d} kb/s"))
def kept(bench: Bench, name: str, extension: str, rate: int) -> None:
	expected = Settings((bench.feeds[name],), str(bench.directory), extension, rate)
	assert bench.repository.settings() == expected


@then("Machin cast a vérifié le répertoire")
def verified(bench: Bench) -> None:
	assert bench.orders == [{"directory": str(bench.directory)}]


@then("la fenêtre du plugin est fermée")
def closed(opened: Callable[[], RecordingSettings]) -> None:
	assert opened().isHidden()


@then(parsers.parse("la fenêtre du plugin dit « {text} »"))
def says(opened: Callable[[], RecordingSettings], text: str) -> None:
	assert text in opened().message.text()
	assert opened().isVisible()


@then("les réglages n'ont pas changé")
def unchanged(bench: Bench) -> None:
	assert bench.repository.settings() == Settings((bench.feeds["Studio"],), str(bench.directory))

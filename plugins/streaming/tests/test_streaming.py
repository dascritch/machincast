"""Scénarios de la diffusion en stream (https://github.com/dascritch/machincast/issues/386), et de ses règles
(https://github.com/dascritch/machincast/issues/920).

Ceux des règles (streaming_rules.feature) se jouent sur des destinations en mémoire, sans PostgreSQL ; pour les autres,
elles sont en base de test, jamais en base de production, et le plugin s'enregistre comme dans MachinCast. Le relais
Icecast est imité sur 127.0.0.1 (tests/relay.py). La station joue sur la sortie factice de la configuration de test, dont
le port de monitoring est un signal de test : aucun son ne part du poste.
"""

import itertools
import json
import os
import re
import threading
import time
from collections.abc import Callable, Iterator, Mapping
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime, timedelta
from functools import partial
from pathlib import Path
from typing import Any

import machincast_streaming
import psycopg
import pytest
from machincast_streaming import broadcast_test, icecast, states, streamer
from machincast_streaming.card import DestinationCard
from machincast_streaming.destinations import SCOPE, Destination
from machincast_streaming.encoding import Encoding, Gst
from machincast_streaming.orders import Orders
from machincast_streaming.streamer import FAILED, Shared, Station
from machincast_streaming.streams_postgres import PostgresStreams
from machincast_streaming.streams_repository import StreamsRepository
from machincast_streaming.window import (
	ADDRESS_COLUMN,
	BITRATE_COLUMN,
	FORMAT_COLUMN,
	LIVE_COLUMN,
	NAME_COLUMN,
	StreamingWindow,
)
from PySide6.QtWidgets import QApplication, QLineEdit, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from relay import Relay
from streams_doubles import InMemoryStreams
from tests.database_fixtures import configuration_test
from tests.waiting import quiet

from conftest import PLUGIN
from machincast import plugins, service
from machincast.configuration import Audio, Parameters
from machincast.interface import dialogs
from machincast.plugins.cast import Sound
from machincast.plugins.manifest import read
from machincast.plugins.points import Points
from machincast.plugins.repository import Opener
from machincast.shared.cast_orders import NotDone
from machincast.shared.protocol import player_pb2 as contract

scenarios(
	str(PLUGIN / "tests" / "features" / "streaming.feature"),
	str(PLUGIN / "tests" / "features" / "streaming_rules.feature"),
)

Connection = psycopg.Connection[Any]
KEY = "clé de test des secrets"
TESTS_POLKIT = True
"""Les scénarios de l'œil du mot de passe éprouvent polkit (tests/conftest.py, administrator_allows)."""
FORMATS = {"MP3": "mp3", "Ogg Vorbis": "ogg", "AAC": "aac"}
WAITING = 10.0
"""Secondes laissées au flux pour arriver."""


@dataclass
class Context:
	memory: InMemoryStreams = field(default_factory=InMemoryStreams)
	base: Connection | None = None
	"""La base de test, pour les scénarios dans MachinCast ; sans elle, le scénario se joue en mémoire."""
	points: Points = field(default_factory=Points)
	"""Les points où s'abonne le plugin, tel que le charge un binaire."""
	relay: Relay | None = None
	password: str = ""
	station: Station | None = None
	audio: Audio | None = None
	retry: float | None = 5.0
	reload: float = 30.0
	parent: QWidget | None = None
	window: StreamingWindow | None = None
	lines: list[Any] = field(default_factory=list)
	card: DestinationCard | None = None
	questions: list[str] = field(default_factory=list)
	"""Ce que la fenêtre et la fiche ont demandé (https://github.com/dascritch/machincast/issues/797)."""
	pkcheck: Path | None = None
	pkcheck_arguments: Path | None = None
	answers: dict[str, bool] = field(default_factory=dict)
	"""Les réponses du scénario aux questions : « test », « action », « deletion »."""
	busy: threading.Event | None = None
	"""Arrête les fils qui occupent Python, comme un autre envoi chargé."""
	counted: int = 0
	"""Ce que le relais avait reçu au début de la mesure du débit."""
	encoding: Encoding | None = None
	cancel_labels: list[str | None] = field(default_factory=list)
	"""Les boutons qui ne font pas l'action, dans les questions de la fiche (https://github.com/dascritch/machincast/issues/822)."""
	copied: list[str] = field(default_factory=list)
	opened: list[str] = field(default_factory=list)
	state: states.State | None = None
	live: plugins.Live = field(default_factory=plugins.Live)
	present: bool = True
	"""Machin player est à l'antenne."""
	cast_running: bool = True
	orders: list[str] = field(default_factory=list)
	"""Les ordres de la fiche à Machin cast, tels qu'ils voyagent (https://github.com/dascritch/machincast/issues/1157)."""

	@property
	def streams(self) -> StreamsRepository:
		"""Le dépôt où le scénario prépare et relit ; en base, il ne voit que ce qui est validé."""
		if self.base is None:
			return self.memory
		return PostgresStreams(self.base)

	def opener(self, executable: str) -> Opener[StreamsRepository]:
		"""De quoi ouvrir le dépôt, au rôle de ce binaire en base."""
		if self.base is None:
			return self.memory.opened
		return _plugin(self, executable).repository(PostgresStreams)


def _plugin(context: Context, executable: str) -> plugins.Plugin:
	"""Le plugin, tel que ce binaire le charge, sur la base de test à la place de celle de production."""
	configuration = configuration_test()
	database = replace(configuration.database, production=configuration.database.test)
	configuration = replace(configuration, database=database, parameters=Parameters(key=KEY))
	binary = plugins.Context("0.9", executable, configuration, {}, {}, context.live)
	return plugins.Plugin(read(PLUGIN), PLUGIN, binary, context.points)


@pytest.fixture
def context(qtbot: QtBot) -> Iterator[Context]:
	found = Context()
	yield found
	if found.busy is not None:
		found.busy.set()
	if found.encoding is not None:
		found.encoding.stop()
	if found.station is not None:
		found.station.stop()
	found.points.notify("cast.air_stop")
	found.points.close()
	if found.card is not None:
		found.card.close()
	if found.window is not None:
		found.window.close()
	if found.relay is not None:
		found.relay.close()


def _relay(context: Context) -> Relay:
	assert context.relay is not None
	return context.relay


def _soon(test: Callable[[], bool], delay: float = WAITING) -> bool:
	end = time.monotonic() + delay
	while time.monotonic() < end:
		if test():
			return True
		time.sleep(0.05)
	return test()


def _destination(context: Context, name: str) -> Destination:
	(found,) = [each for each in context.streams.destinations(KEY) if each.name == name]
	return found


# ─── Étant donné ───────────────────────────────────────────


@given("la base de test")
def database(empty_database: Connection, context: Context) -> None:
	context.base = empty_database


@given("une base injoignable")
@when("la base devient injoignable")
def unreachable(context: Context) -> None:
	context.memory.reachable = False


@when("la base répond de nouveau")
def reachable(context: Context) -> None:
	context.memory.reachable = True


@given(parsers.parse("un relais Icecast imité, au mot de passe « {password} »"))
def relay_given(context: Context, password: str) -> None:
	context.relay = Relay()
	context.password = password


@given(
	parsers.re(
		r"la destination « (?P<name>[^»]+) », (?P<format_>MP3|Ogg Vorbis|AAC),"
		r" (?:en (?P<mode>CBR) à (?P<bitrate>\d+) kb/s|en (?P<vbr>VBR) jusqu'à (?P<maximum>\d+) kb/s|(?P<inactive>inactive)),"
		r" vers (?:le point « (?P<mount>[^»]+) » du relais|« (?P<address>[^»]+) »)(?P<latin1>, ses titres en ISO-8859-1)?$"
	)
)
def destination_given(
	context: Context,
	name: str,
	format_: str,
	mode: str | None,
	bitrate: str | None,
	vbr: str | None,
	maximum: str | None,
	inactive: str | None,
	mount: str | None,
	address: str | None,
	latin1: str | None,
) -> None:
	if address is None:
		address = f"http://127.0.0.1:{_relay(context).port}{mount}"
	chosen_mode = "cbr"
	rate = 128
	if bitrate is not None:
		rate = int(bitrate)
	if (vbr is not None) and (maximum is not None):
		chosen_mode = "vbr"
		rate = int(maximum)
	destination = Destination(
		name,
		address,
		"source",
		context.password,
		FORMATS[format_],
		chosen_mode,
		rate,
		active=inactive is None,
		latin1_titles=latin1 is not None,
	)
	context.streams.save(destination, KEY)


@given(parsers.parse("le relais refuse les sources, « {answer} »"))
def refusing(context: Context, answer: str) -> None:
	_relay(context).refusal = answer


@given("un nouvel essai de la destination toutes les 0,2 seconde")
def quick_retry(context: Context) -> None:
	context.retry = 0.2


@given("les délais de la destination")
def own_delays(context: Context) -> None:
	context.retry = None


@when(parsers.parse("le relais refuse désormais les sources, « {answer} »"))
def refusing_otherwise(context: Context, answer: str) -> None:
	relay = _relay(context)
	with relay.lock:
		relay.refusal = answer
		relay.refused = 0


@given("un flux sans aucun son est en échec après une demi-seconde")
def quick_silence(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(streamer, "WITHOUT_SOUND", 0.5)


@when("la capture du son se bloque, sans erreur")
def stuck_capture(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	"""L'encodage en cours ne donne plus rien ; celui qui le remplace marche."""
	assert context.station is not None
	pull = Encoding.pull
	stuck = [found.encoding for found in context.station.streamers.values()]

	def pull_or_nothing(encoding: Encoding, timeout: float) -> bytes:
		if encoding in stuck:
			time.sleep(0.05)
			return b""
		return pull(encoding, timeout)

	monkeypatch.setattr(Encoding, "pull", pull_or_nothing)


@given("le débit de la capture se mesure sur une seconde")
def quick_window(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(streamer, "WINDOW", 1.0)


@when(parsers.re("(?P<which>la capture en cours|chaque capture) perd la moitié du son"), target_fixture="captures")
def lossy_capture(monkeypatch: pytest.MonkeyPatch, which: str) -> list[Encoding]:
	"""Les captures ouvertes, dans l'ordre ; un morceau sur deux de celles qui perdent du son n'arrive jamais."""
	pull = Encoding.pull
	captures: list[Encoding] = []
	pulls = itertools.count()

	def pull_half(encoding: Encoding, timeout: float) -> bytes:
		if encoding not in captures:
			captures.append(encoding)
		data = pull(encoding, timeout)
		lossy = (which == "chaque capture") or (encoding is captures[0])
		if (lossy) and (next(pulls) % 2 == 0):
			return b""
		return data

	monkeypatch.setattr(Encoding, "pull", pull_half)
	return captures


@then("une autre capture prend bientôt sa place, et une seule")
def replaced_once(captures: list[Encoding]) -> None:
	assert _soon(lambda: len(captures) == 2), captures
	quiet(None, 2500, reason="la capture est rouverte encore")
	assert len(captures) == 2


@then(parsers.parse("la capture a été rouverte {times:d} fois"))
def reopened(captures: list[Encoding], times: int) -> None:
	assert len(captures) == times + 1


@given("une relecture des destinations toutes les 0,2 seconde")
def quick_reload(context: Context) -> None:
	context.reload = 0.2


def _burn(stopping: threading.Event) -> None:
	while not stopping.is_set():
		total = 0
		for number in range(20000):
			total += number * number


@given(parsers.parse("{count:d} fils Python qui occupent le processeur, comme un autre envoi chargé"))
def busy_python(context: Context, count: int) -> None:
	"""Ils se disputent le verrou global de Python avec la diffusion en stream."""
	context.busy = threading.Event()
	for _rank in range(count):
		threading.Thread(target=_burn, args=(context.busy,), daemon=True).start()


@given("l'antenne sur la sortie ALSA")
def alsa(context: Context) -> None:
	context.audio = Audio("alsa", "hw:0", "casque")


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("le plugin de diffusion en stream s'enregistre dans « {executable} »"))
def register(context: Context, executable: str) -> None:
	machincast_streaming.register(_plugin(context, executable))


@when("Machin cast dit au plugin que l'antenne commence")
def told_to_start(context: Context) -> None:
	context.live.set(contract.State(status=contract.STATUS_PLAYING))
	context.points.notify("cast.air_start", {"instant": datetime.now().astimezone()})


@when("Machin cast dit au plugin que l'antenne est finie")
def told_to_stop(context: Context) -> None:
	context.points.notify("cast.air_stop")


def _build_station(context: Context) -> Station:
	configuration = configuration_test()
	audio = (context.audio) or (configuration.audio)

	open_streams = context.opener("Machin_cast")

	def incident(message: str, instant: datetime) -> None:
		with open_streams() as repository:
			repository.note_incident(FAILED, message, instant)

	def publish(state: states.State) -> None:
		with open_streams() as repository:
			repository.write_state(state)

	shared = Shared(
		lambda: audio,
		"Radio de test",
		incident,
		lambda: datetime.now().astimezone(),
		publish=publish,
		on_air=lambda: context.present,
	)
	if context.retry is not None:
		shared.retry = shared.outage = lambda _destination: context.retry
	context.station = Station(
		lambda: machincast_streaming.read_usable(open_streams, KEY),
		shared,
		lambda: context.reload,
	)
	return context.station


@when("la diffusion démarre")
def broadcast_starts(context: Context) -> None:
	_build_station(context).start({"instant": datetime.now().astimezone()})


@when("la diffusion démarre, et la base devient injoignable dès les destinations lues")
def broadcast_starts_then_loses_the_base(context: Context) -> None:
	station = _build_station(context)
	read = station.read

	def read_then_lose() -> list[Destination]:
		station.read = read
		found = read()
		context.memory.reachable = False
		return found

	station.read = read_then_lose
	station.start({"instant": datetime.now().astimezone()})


@when("la diffusion s'arrête")
def broadcast_stops(context: Context) -> None:
	assert context.station is not None
	context.station.stop()


@when(parsers.parse("le relais reçoit un flux sur « {mount} », dont je compte les octets pendant {seconds:d} secondes"))
def counting(context: Context, mount: str, seconds: int) -> None:
	relay = _relay(context)
	assert _soon(lambda: len(relay.received(mount)) > 0), f"rien sur {mount}"
	context.counted = len(relay.received(mount))
	time.sleep(seconds)
	context.counted = len(relay.received(mount)) - context.counted


@when(parsers.parse("l'encodage de la destination « {name} » démarre"))
def encoding_starts(context: Context, name: str) -> None:
	context.encoding = Encoding(_destination(context, name), configuration_test().audio)


def _following(element: Gst.Element) -> Gst.Element | None:
	"""L'élément qui suit, à travers les bins : leurs ghost pads ne sont que des passages."""
	pad = element.get_static_pad("src")
	if pad is None:
		return None
	peer = pad.get_peer()
	while peer is not None:
		owner = peer.get_parent()
		if isinstance(owner, Gst.GhostPad):
			# Le pad interne d'une ghost pad de sortie : la ghost pad mène à l'élément suivant.
			peer = owner.get_peer()
			continue
		if isinstance(peer, Gst.GhostPad):
			# La ghost pad d'entrée d'un bin : sa cible est le premier élément du bin.
			peer = peer.get_target()
			continue
		if isinstance(owner, Gst.Element):
			return owner
		return None
	return None


def _chain_from(pipeline: Gst.Pipeline, first: str) -> list[str]:
	"""Les fabriques des éléments, depuis le premier de cette fabrique, dans l'ordre où le son les traverse."""
	found = None
	elements = pipeline.iterate_recurse()
	result, element = elements.next()
	while result == Gst.IteratorResult.OK:
		factory = element.get_factory()
		if (factory is not None) and (factory.get_name() == first):
			found = element
		result, element = elements.next()
	assert found is not None, first
	chain = []
	while found is not None:
		factory = found.get_factory()
		if factory is not None:
			chain.append(factory.get_name())
		found = _following(found)
	return chain


@then(parsers.re(r"la capture passe par (?P<names>«.+»), sans encodeur$"))
def capture_chain(context: Context, names: str) -> None:
	assert context.encoding is not None
	chain = _chain_from(context.encoding.pipeline, "audioconvert")
	assert chain == re.findall(r"« ([^»]+) »", names), chain


@then(parsers.re(r"l'encodage, à part, passe par (?P<names>«.+»), jusqu'à « (?P<last>[^»]+) »$"))
def encoding_chain(context: Context, names: str, last: str) -> None:
	assert context.encoding is not None
	chain = _chain_from(context.encoding.encoding, "proxysrc")
	expected = re.findall(r"« ([^»]+) »", names)
	assert (chain[: len(expected)], chain[-1]) == (expected, last), chain


@when(parsers.parse("un sonore commence, au texte public « {text} »"))
def sound_starts(context: Context, text: str) -> None:
	assert context.station is not None
	sound = Sound(12, text, "Ada", "Café à minuit", datetime.now(UTC), timedelta(seconds=200))
	context.station.sound_start({"sound": sound})


@when("Machin player s'absente")
def player_gone(context: Context) -> None:
	context.present = False


@then("le relais reçoit de nouveau du son, sur la même connexion")
@then("le relais reçoit de nouveau du son en moins de 2 secondes, sur la même connexion")
def sound_again(context: Context) -> None:
	(source,) = _relay(context).sources
	received = len(source.data)
	assert _soon(lambda: len(source.data) > received + 8000, 2.0)
	assert [source.open for source in _relay(context).sources] == [True]


@then(parsers.re("le flux capte bientôt (?P<what>un blanc|l'antenne)"))
def captured(context: Context, what: str) -> None:
	assert context.station is not None
	(found,) = context.station.streamers.values()

	def expected() -> bool:
		encoding = found.encoding
		return (encoding is not None) and ((encoding.audio is None) == (what == "un blanc"))

	assert _soon(expected)


@when("Machin player revient")
@when("Machin player revient aussitôt")
def player_back(context: Context) -> None:
	assert context.station is not None
	context.present = True
	context.station.resume({"instant": datetime.now().astimezone()})


@then(parsers.parse("le flux « {name} » garde sa connexion au relais"))
def kept(context: Context, name: str) -> None:
	quiet(None, 500, reason="une autre source s'ouvre")
	assert [source.open for source in _relay(context).sources] == [True]
	assert context.streams.states()[name].state == states.LIVE


@when("le relais accepte de nouveau les sources")
def accepting(context: Context) -> None:
	_relay(context).refusal = None


@when(parsers.parse("la destination « {name} » passe au point « {mount} »"))
def new_mount(context: Context, name: str, mount: str) -> None:
	_change(context, name, address=_url(context, mount), password="")


@when(parsers.parse("la destination « {name} » passe au point « {mount} », et la base devient injoignable"))
def moved_unreachable(context: Context, name: str, mount: str) -> None:
	context.memory.reachable = False
	new_mount(context, name, mount)


@then(parsers.parse("le relais reçoit toujours sur « {mount} » après une demi-seconde"))
def still_flowing(context: Context, mount: str) -> None:
	time.sleep(0.5)
	before = len(_relay(context).received(mount))
	assert _soon(lambda: len(_relay(context).received(mount)) > before)
	assert len(_relay(context).sources) == 1


def _ordered(context: Context, order: Mapping[str, Any]) -> dict[str, Any]:
	"""Machin cast, dans le même processus : l'ordre et sa réponse passent en JSON, comme par sa socket."""
	if not context.cast_running:
		raise NotDone("Machin cast ne tourne pas")
	given_order = json.dumps(order, ensure_ascii=False)
	context.orders.append(given_order)
	answer = Orders(context.opener("Machin_cast"), KEY, "Radio de test").follow({"content": given_order})
	found: dict[str, Any] = json.loads(json.dumps(answer))
	return found


@given("Machin cast ne tourne pas")
def no_cast(context: Context) -> None:
	context.cast_running = False


@when(parsers.parse("je tape le mot de passe « {password} » dans la fiche"))
def type_password(context: Context, password: str) -> None:
	card = _card(context)
	card.password.setText(password)
	card.password.textEdited.emit(password)


@then(parsers.parse("le mot de passe « {password} » n'est dans aucun ordre de la fiche"))
def not_in_orders(context: Context, password: str) -> None:
	assert context.orders != []
	assert [order for order in context.orders if password in order] == []


@when("la fenêtre de la diffusion en stream s'ouvre")
def open_window(context: Context, qtbot: QtBot) -> None:
	if context.window is not None:
		context.window.close()
	context.window = StreamingWindow(
		context.opener("Machin_interface"), KEY, partial(_ordered, context), None, "Radio de test"
	)
	qtbot.addWidget(context.window)
	context.window.show()


def _window(context: Context) -> StreamingWindow:
	assert context.window is not None
	return context.window


@when("l'interface est lancée")
def interface_launched(context: Context, qtbot: QtBot) -> None:
	"""https://github.com/dascritch/machincast/issues/372"""
	context.parent = QWidget()
	qtbot.addWidget(context.parent)
	context.points.collect("interface.launched", {"parent": context.parent})


@given(parsers.parse("une autre clé que celle de « machincast.toml » chiffre le mot de passe de « {name} »"))
def other_key(context: Context, name: str) -> None:
	"""Lire ce mot de passe avec la clé du fichier lèverait WrongSecretKey."""
	stored = _destination(context, name)
	context.streams.remove(name)
	context.streams.save(replace(stored, password="hackme"), "une-autre-cle-de-chiffrement-de-32-caracteres")


@then("aucun point d'extension n'est en échec")
def no_point_failed(caplog: pytest.LogCaptureFixture) -> None:
	assert [record.getMessage() for record in caplog.records if record.levelname in ("WARNING", "ERROR")] == []


def _visible_cards(context: Context) -> list[DestinationCard]:
	"""Les fiches ouvertes par ce lancement, et non celles d'un scénario précédent."""
	found = [card for card in QApplication.topLevelWidgets() if isinstance(card, DestinationCard)]
	return [card for card in found if (card.isVisible()) and (card.parentWidget() is context.parent)]


@then("la fiche d'une nouvelle destination est ouverte")
def new_card_open(context: Context) -> None:
	assert len(_visible_cards(context)) == 1


@then("aucune fiche de destination n'est ouverte")
def no_card_open(context: Context) -> None:
	assert _visible_cards(context) == []


@when("le plugin de diffusion en stream répond aux sorties de l'antenne")
def outputs(context: Context) -> None:
	context.lines = machincast_streaming.on_air_outputs(context.opener("Machin_interface"))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"il s'abonne seulement à ?(?P<points>.*)$"))
def subscribed(context: Context, points: str) -> None:
	found = {point for point in context.points.declared() if context.points.subscribers(point) != []}
	assert found == set(re.findall(r"« ([^»]*) »", points))


@then(
	parsers.parse(
		"le relais reçoit sur « {mount} » un flux « {content_type} », au compte « {user} », mot de passe « {password} »"
	)
)
def receives(context: Context, mount: str, content_type: str, user: str, password: str) -> None:
	relay = _relay(context)

	def flowing() -> bool:
		return any(len(source.data) > 0 for source in relay.open_sources(mount))

	assert _soon(flowing), f"rien sur {mount}"
	source = relay.open_sources(mount)[-1]
	assert (source.content_type, source.credentials) == (content_type, (user, password))


@then(parsers.re(r"le flux reçu commence par (?P<start>une trame MP3|un en-tête Ogg Vorbis|une trame AAC ADTS)$"))
def stream_start(context: Context, start: str) -> None:
	relay = _relay(context)
	source = relay.sources[-1]
	assert _soon(lambda: len(source.data) >= 64)
	data = bytes(source.data)
	if start == "une trame MP3":
		# Synchronisation, MPEG-1, couche III.
		assert (data[0], data[1] & 0xFE) == (0xFF, 0xFA), data[:4]
	if start == "une trame AAC ADTS":
		assert (data[0], data[1] & 0xF6) == (0xFF, 0xF0), data[:4]
	if start == "un en-tête Ogg Vorbis":
		assert data.startswith(b"OggS")
		assert b"\x01vorbis" in data[:64]


@then(parsers.parse("il en a compté au moins {share:d} % de {seconds:d} secondes à {bitrate:d} kb/s"))
def kept_bitrate(context: Context, share: int, seconds: int, bitrate: int) -> None:
	expected = bitrate * 1000 // 8 * seconds
	assert context.counted * 100 >= expected * share, f"{context.counted} octets sur {expected} attendus"


@then("le relais n'a plus de source")
def no_source(context: Context) -> None:
	relay = _relay(context)

	def closed() -> bool:
		with relay.lock:
			for source in relay.sources:
				if source.open:
					return False
		return True

	assert _soon(closed)


@then(parsers.parse("le relais n'a plus de source sur « {mount} »"))
def no_source_on(context: Context, mount: str) -> None:
	assert _soon(lambda: _relay(context).open_sources(mount) == [])


@then(parsers.parse("le relais ne reçoit rien sur « {mount} »"))
def nothing(context: Context, mount: str) -> None:
	time.sleep(1.5)
	assert _relay(context).received(mount) == b""
	assert _relay(context).open_sources(mount) == []


@then(
	parsers.parse(
		"le relais reçoit pour « {mount} » le titre « {song} », au compte « {user} », mot de passe « {password} »"
	)
)
def title_received(context: Context, mount: str, song: str, user: str, password: str) -> None:
	relay = _relay(context)

	def titled() -> bool:
		with relay.lock:
			for title in relay.titles:
				if (title.mount, title.song, title.credentials) == (mount, song, (user, password)):
					return True
		return False

	assert _soon(titled), relay.titles


@then(parsers.parse("le flux reçu sur « {mount} » a bientôt un nouveau flux Ogg Vorbis au titre « {song} »"))
def chained(context: Context, mount: str, song: str) -> None:
	relay = _relay(context)
	marker = b"TITLE=" + song.encode()

	def found() -> bool:
		data = relay.received(mount)
		return (marker in data) and (data.count(b"\x01vorbis") >= 2)

	assert _soon(found)


@then("le relais n'a reçu aucune demande d'administration")
def no_admin(context: Context) -> None:
	assert _relay(context).titles == []


def _incidents(context: Context, kind: str) -> list[str]:
	found = context.memory.incidents
	if context.base is not None:
		found = context.base.execute("SELECT kind, message FROM log WHERE level = 'incident' ORDER BY id").fetchall()
	return [message for found_kind, message in found if found_kind == kind]


@then(parsers.re(r"le log a bientôt l'incident « (?P<kind>[^»]+) » : « (?P<message>.+) »$"))
def incident(context: Context, kind: str, message: str) -> None:
	message = _expand(context, message)
	assert _soon(lambda: message in _incidents(context, kind)), _incidents(context, kind)


@then(parsers.parse("le log n'a aucun incident « {kind} »"))
def no_incident(context: Context, kind: str) -> None:
	assert _incidents(context, kind) == []


@then(parsers.parse("le log n'a qu'un incident « {kind} »"))
def single_incident(context: Context, kind: str) -> None:
	assert len(_incidents(context, kind)) == 1, _incidents(context, kind)


@then(parsers.parse("la destination « {name} » est enregistrée : {public}"))
def stored(context: Context, name: str, public: str) -> None:
	assert _destination(context, name).public() == json.loads(public)


@then("son mot de passe est gardé")
def kept_password(context: Context) -> None:
	assert [destination.password for destination in context.streams.destinations(KEY)] == ["hackme"]


@then("son mot de passe est chiffré en base")
def encrypted(empty_database: Connection, context: Context) -> None:
	found = empty_database.execute("SELECT secret FROM parameters WHERE scope = %s", (SCOPE,)).fetchone()
	assert (found is not None) and (found[0] is not None)
	assert b"hackme" not in bytes(found[0])
	kept_password(context)


@then(parsers.parse("il répond la ligne « {caption} » : « {text} »"))
def answered(context: Context, caption: str, text: str) -> None:
	shown = []
	for line in context.lines:
		shown.append((line.caption, line.text))
	assert shown == [(caption, text)]


# ─── La fiche d'une destination (https://github.com/dascritch/machincast/issues/797) ───


POLKIT = {"qui autorise l'action": 0, "qui refuse l'action": 1}
ANSWERS = {"sans tester la connexion": False, "en testant d'abord la connexion": True}


@pytest.fixture(autouse=True)
def questions(context: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Les questions de la fenêtre et de la fiche : notées, la réponse donnée par le scénario."""
	context.answers.update({"action": True, "deletion": True})

	def confirm_action(
		_parent: QWidget, title: str, text: str, _button: str | None = None, cancel: str | None = None
	) -> bool:
		context.questions.append(text)
		context.cancel_labels.append(cancel)
		if title == "Tester la connexion":
			return context.answers.get("test", False)
		return context.answers["action"]

	def confirm_deletion(_parent: QWidget, _title: str, text: str) -> bool:
		context.questions.append(text)
		return context.answers["deletion"]

	monkeypatch.setattr(dialogs, "confirm_action", confirm_action)
	monkeypatch.setattr(dialogs, "confirm_deletion", confirm_deletion)


@given("le service de diffusion n'est pas installé")
def service_missing(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(service, "read_state", lambda: service.ABSENT)


@given("le service de diffusion est installé")
def service_installed(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(service, "read_state", lambda: service.ServiceState(installed=True, active="active"))


@given(parsers.re(r"polkit, (?P<answer>qui autorise l'action|qui refuse l'action)"))
def polkit(context: Context, tmp_path: Path, answer: str) -> None:
	context.pkcheck_arguments = tmp_path / "pkcheck-arguments"
	script = tmp_path / "pkcheck"
	script.write_text(
		f'#!/bin/sh\nfor given in "$@"; do echo "$given"; done > "{context.pkcheck_arguments}.en-cours"\n'
		f'mv "{context.pkcheck_arguments}.en-cours" "{context.pkcheck_arguments}"\n'
		f"exit {POLKIT[answer]}\n",
		encoding="utf-8",
	)
	script.chmod(0o755)
	context.pkcheck = script


def _card(context: Context) -> DestinationCard:
	assert context.card is not None
	return context.card


def _opened(context: Context, card: DestinationCard) -> None:
	context.card = card
	if context.pkcheck is not None:
		card.administrator.program = str(context.pkcheck)


@when("j'ajoute une destination")
def add_card(context: Context) -> None:
	_opened(context, _window(context).add())


@when(parsers.parse("j'ouvre la fiche de « {name} »"))
def open_card(context: Context, qtbot: QtBot, name: str) -> None:
	window = _window(context)
	for line in range(window.table.rowCount()):
		if window.table.item(line, NAME_COLUMN).text() == name:
			window._double_clicked(line, NAME_COLUMN)
	assert window.card is not None
	_opened(context, window.card)


@when(
	parsers.re(
		r"je règle la fiche : « (?P<name>[^»]+) », vers (?:le point « (?P<mount>[^»]+) » du relais|« (?P<address>[^»]+) »),"
		r" compte « (?P<user>[^»]+) », mot de passe « (?P<password>[^»]+) », (?P<format_>MP3|Ogg Vorbis|AAC),"
		r" (?P<bitrate>\d+) kb/s$"
	)
)
def fill_card(
	context: Context,
	name: str,
	mount: str | None,
	address: str | None,
	user: str,
	password: str,
	format_: str,
	bitrate: str,
) -> None:
	card = _card(context)
	if address is None:
		address = f"http://127.0.0.1:{_relay(context).port}{mount}"
	for field_, text in (
		(card.name, name),
		(card.address, address),
		(card.user, user),
		(card.password, password),
	):
		field_.setText(text)
		field_.textEdited.emit(text)
	card.format.setCurrentIndex(card.format.findData(FORMATS[format_]))
	card.bitrate.setCurrentIndex(card.bitrate.findData(int(bitrate)))


@when(parsers.re(r"le titre « (?P<title>.+) » est translittéré en ISO-8859-1$"), target_fixture="transliterated")
def transliterate(title: str) -> str:
	"""https://github.com/dascritch/machincast/issues/813"""
	return icecast.latin1(title)


@then(parsers.re(r"il devient « (?P<result>.+) »$"))
def transliterated_as(transliterated: str, result: str) -> None:
	assert transliterated == result


@then(parsers.re(r"la case « Titres » de la fiche est (?P<state>visible|cachée)$"))
def titles_box(context: Context, state: str) -> None:
	card = _card(context)
	assert card.latin1_titles.isVisibleTo(card) == (state == "visible")


@when("je coche la case « Titres » de la fiche")
def tick_titles(context: Context) -> None:
	_card(context).latin1_titles.setChecked(True)


@then(parsers.re(r"la destination « (?P<name>[^»]+) » envoie ses titres en ISO-8859-1 : (?P<answer>oui|non)$"))
def stored_latin1(context: Context, name: str, answer: str) -> None:
	assert _destination(context, name).latin1_titles == (answer == "oui")


@when(parsers.parse("je renomme la fiche « {name} »"))
def rename_card(context: Context, name: str) -> None:
	card = _card(context)
	card.name.setText(name)
	card.name.textEdited.emit(name)


@when(parsers.re(r"j'enregistre la fiche, (?P<answer>sans tester la connexion|en testant d'abord la connexion)$"))
def save_card(context: Context, answer: str) -> None:
	context.answers["test"] = ANSWERS[answer]
	_card(context).save()


@when("je teste la connexion de la fiche")
def try_card(context: Context) -> None:
	_card(context).test()


@when(parsers.parse("je retire la destination « {name} », en confirmant"))
def remove(context: Context, name: str) -> None:
	window = _window(context)
	for line in range(window.table.rowCount()):
		if window.table.item(line, NAME_COLUMN).text() == name:
			window.table.selectRow(line)
	assert window.remove()


@when("je clique sur l'œil du mot de passe")
def reveal(context: Context) -> None:
	_card(context).reveal.click()


@then(parsers.parse("la fiche propose le compte « {user} »"))
def proposed_user(context: Context, user: str) -> None:
	card = _card(context)
	assert card.user.text() == user
	assert card.user.placeholderText() == user


@then(parsers.parse("l'adresse de la fiche attend « {example} »"))
def address_example(context: Context, example: str) -> None:
	assert _card(context).address.placeholderText() == example


def _items(box: Any) -> list[str]:
	found = []
	for index in range(box.count()):
		found.append(box.itemText(index))
	return found


@then(parsers.re(r"la fiche propose les formats (?P<formats>.+)$"))
def proposed_formats(context: Context, formats: str) -> None:
	assert _items(_card(context).format) == re.findall(r"« ([^»]*) »", formats)


@then(parsers.re(r"la fiche propose les débits (?P<rates>.+), « (?P<chosen>[^»]+) » choisi$"))
def proposed_rates(context: Context, rates: str, chosen: str) -> None:
	card = _card(context)
	assert _items(card.bitrate) == re.findall(r"« ([^»]*) »", rates)
	assert card.bitrate.currentText() == chosen


@then(parsers.parse("la fiche propose le débit « {rate} », choisi"))
def proposed_rate(context: Context, rate: str) -> None:
	card = _card(context)
	assert rate in _items(card.bitrate)
	assert card.bitrate.currentText() == rate


@then(parsers.parse("le nom public de la fiche attend « {text} »"))
def stream_name_example(context: Context, text: str) -> None:
	assert _card(context).stream_name.placeholderText() == text


@then("la case « Active » de la fiche est cochée")
def active_checked(context: Context) -> None:
	assert _card(context).active.isChecked()


@then("le mot de passe de la fiche est masqué")
def masked(context: Context) -> None:
	card = _card(context)
	assert card.password.echoMode() == QLineEdit.EchoMode.Password
	assert not card.reveal.isChecked()


@then(parsers.parse("le mot de passe de la fiche est vide, marqué « {mark} »"))
def empty_password(context: Context, mark: str) -> None:
	card = _card(context)
	assert card.password.text() == ""
	assert card.password.placeholderText() == mark


@then(parsers.re(r"le mot de passe de la fiche montre (?:bientôt )?« (?P<password>[^»]+) »$"))
def revealed(context: Context, qtbot: QtBot, password: str) -> None:
	card = _card(context)

	def shown() -> bool:
		return (card.password.text() == password) and (card.password.echoMode() == QLineEdit.EchoMode.Normal)

	qtbot.waitUntil(shown, timeout=5000)


@then("la fiche a proposé de tester la connexion")
def offered_test(context: Context) -> None:
	assert _test_questions(context) != []


@then("la fiche n'a pas proposé de tester la connexion")
def not_offered_test(context: Context) -> None:
	assert _test_questions(context) == []


@then("la fiche n'a proposé qu'une fois de tester la connexion")
def offered_test_once(context: Context) -> None:
	assert len(_test_questions(context)) == 1


def _test_questions(context: Context) -> list[str]:
	found = []
	for question in context.questions:
		if question.startswith("La connexion au relais n'a pas été testée"):
			found.append(question)
	return found


@then("la fiche n'a rien demandé")
def nothing_asked(context: Context) -> None:
	assert context.questions == []


@then(parsers.parse("la fiche a expliqué « {text} »"))
def explained(context: Context, text: str) -> None:
	assert context.questions == [text]


@then(parsers.parse("la fenêtre a demandé « {text} »"))
def asked(context: Context, text: str) -> None:
	assert context.questions == [text]


@then(parsers.re(r"polkit a vérifié l'action « (?P<action>[^»]+) » pour l'interface, en demandant l'authentification"))
def checked(context: Context, qtbot: QtBot, action: str) -> None:
	arguments = context.pkcheck_arguments
	assert arguments is not None
	qtbot.waitUntil(arguments.exists, timeout=5000)
	given = arguments.read_text(encoding="utf-8").split()
	assert given == ["--action-id", action, "--process", str(os.getpid()), "--allow-user-interaction"]


@then(parsers.parse("la fiche refuse : « {reason} »"))
def card_refused(context: Context, reason: str) -> None:
	assert _card(context).message.text() == reason


@then(parsers.re(r"la fiche dit bientôt « (?P<text>.+) »$"))
def card_says(context: Context, qtbot: QtBot, text: str) -> None:
	expected = text.replace("\\n", "\n")
	card = _card(context)
	expected = _expand(context, expected)
	qtbot.waitUntil(lambda: card.message.text() == expected, timeout=int(WAITING * 1000))


@then(parsers.parse("la fiche dit bientôt un message qui commence par « {start} »"))
def card_says_start(context: Context, qtbot: QtBot, start: str) -> None:
	card = _card(context)
	qtbot.waitUntil(lambda: card.message.text().startswith(start), timeout=int(WAITING * 1000))


@then(
	parsers.parse(
		"le relais a reçu sur « {mount} » une source « {content_type} », au compte « {user} », mot de passe"
		" « {password} », sans son"
	)
)
def tried(context: Context, mount: str, content_type: str, user: str, password: str) -> None:
	relay = _relay(context)
	with relay.lock:
		found = []
		for source in relay.sources:
			if source.mount == mount:
				found.append((source.content_type, source.credentials, bytes(source.data)))
	assert found == [(content_type, (user, password), b"")]


@then(parsers.parse("la fenêtre montre la destination « {name} », vers « {address} », en « {format_} », « {bitrate} »"))
def listed(context: Context, name: str, address: str, format_: str, bitrate: str) -> None:
	window = _window(context)
	assert window.table.item(0, NAME_COLUMN).text() == name
	assert window.table.item(0, ADDRESS_COLUMN).text() == address
	assert window.table.item(0, FORMAT_COLUMN).text() == format_
	assert window.table.item(0, BITRATE_COLUMN).text() == bitrate
	assert window.table.alternatingRowColors()


@then(parsers.parse("la destination « {name} » n'est pas enregistrée"))
def absent(context: Context, name: str) -> None:
	assert name not in [destination.name for destination in context.streams.destinations(KEY)]


@then(parsers.re(r"la destination « (?P<name>[^»]+) » est enregistrée$"))
def present(context: Context, name: str) -> None:
	assert _destination(context, name).name == name


@then(parsers.parse("la destination « {name} » est enregistrée, en « {mode} » à {bitrate:d} kb/s"))
def stored_mode(context: Context, name: str, mode: str, bitrate: int) -> None:
	destination = _destination(context, name)
	assert (destination.mode, destination.bitrate) == (mode, bitrate)


@then(parsers.parse("les destinations enregistrées sont « {name} », au mot de passe « {password} »"))
def renamed(context: Context, name: str, password: str) -> None:
	found = [(destination.name, destination.password) for destination in context.streams.destinations(KEY)]
	assert found == [(name, password)]


# ─── La reprise, les états, le bandeau (https://github.com/dascritch/machincast/issues/822) ───


def _expand(context: Context, text: str) -> str:
	"""« {port} » : le port du relais imité."""
	return text.replace("{port}", str(_relay(context).port))


def _change(context: Context, name: str, **changes: Any) -> None:
	context.streams.save(replace(_destination(context, name), **changes), KEY)


@given(parsers.parse("la destination « {name} » se reconnecte jusqu'à {count:d} fois"))
def attempts_given(context: Context, name: str, count: int) -> None:
	_change(context, name, max_attempts=count)


@given(parsers.parse("l'URL de sortie de « {name} » est celle du point « {mount} » du relais"))
def output_url_given(context: Context, name: str, mount: str) -> None:
	_change(context, name, output_url=_url(context, mount))


@given(parsers.parse("une autre source occupe le point « {mount} » du relais"))
def occupied_mount(context: Context, mount: str) -> None:
	_relay(context).occupied.add(mount)


@given("la destination est active")
def active_given(context: Context) -> None:
	for destination in context.streams.destinations(KEY):
		_change(context, destination.name, active=True)


@given("la destination est inactive")
def inactive_given(context: Context) -> None:
	for destination in context.streams.destinations(KEY):
		_change(context, destination.name, active=False)


@given(
	parsers.re(
		r"l'état du flux « (?P<name>[^»]+) » est « (?P<state>[a-z]+) », tentative (?P<attempt>\d+) sur (?P<maximum>\d+),"
		r" raison « (?P<reason>[^»]*) », reconnexion dans (?P<delay>\d+) secondes, (?P<alert>alertant|sans alerter)"
		r"(?:, écrit il y a (?P<age>\d+) minutes)?$"
	)
)
@when(
	parsers.re(
		r"l'état du flux « (?P<name>[^»]+) » est « (?P<state>[a-z]+) », tentative (?P<attempt>\d+) sur (?P<maximum>\d+),"
		r" raison « (?P<reason>[^»]*) », reconnexion dans (?P<delay>\d+) secondes, (?P<alert>alertant|sans alerter)"
		r"(?:, écrit il y a (?P<age>\d+) minutes)?$"
	)
)
def state_written(
	context: Context,
	name: str,
	state: str,
	attempt: str,
	maximum: str,
	reason: str,
	delay: str,
	alert: str,
	age: str | None,
) -> None:
	"""L'état d'un flux, comme Machin cast l'écrit."""
	now = datetime.now().astimezone()
	written = now
	if age is not None:
		written = now - timedelta(minutes=int(age))
	context.state = states.State(
		name,
		state,
		int(attempt),
		int(maximum),
		reason,
		now + timedelta(seconds=int(delay)),
		alert == "alertant",
		written,
	)
	context.streams.write_state(context.state)


@then(
	parsers.re(
		r"l'état du flux « (?P<name>[^»]+) » est bientôt « (?P<state>[a-z]+) », à la tentative (?P<attempt>\d+) sur (?P<maximum>\d+)$"
	)
)
def state_soon(context: Context, name: str, state: str, attempt: str, maximum: str) -> None:
	wanted = (state, int(attempt), int(maximum))

	def reached() -> bool:
		found = context.streams.states().get(name)
		return (found is not None) and ((found.state, found.attempt, found.maximum) == wanted)

	assert _soon(reached), context.streams.states()


@then(parsers.parse("le relais a refusé {count:d} sources"))
def refused_count(context: Context, count: int) -> None:
	relay = _relay(context)
	assert _soon(lambda: relay.refused >= count), relay.refused
	assert relay.refused == count


@then(parsers.parse("le relais refuse encore au moins {count:d} sources"))
def still_refusing(context: Context, count: int) -> None:
	relay = _relay(context)
	before = relay.refused
	assert _soon(lambda: relay.refused >= before + count), relay.refused - before


@then(parsers.parse("le relais refuse encore {count:d} sources, puis plus aucune"))
def refused_then_none(context: Context, count: int) -> None:
	refused_count(context, count)
	no_more_refusal(context)


@when(parsers.parse("le relais coupe le flux « {name} », en cours depuis {seconds:d} secondes"))
def cut_stream(context: Context, name: str, seconds: int) -> None:
	assert context.station is not None
	context.station.streamers[name].opened = time.monotonic() - seconds
	_relay(context).cut()


@then(parsers.parse("le relais reçoit bientôt une {rank:d}e source sur « {mount} »"))
def another_source(context: Context, rank: int, mount: str) -> None:
	relay = _relay(context)
	assert _soon(lambda: len([source for source in relay.sources if source.mount == mount]) == rank), relay.sources


@then(parsers.parse("le flux « {name} » attend bientôt {seconds:d} secondes avant l'essai suivant"))
def waits(context: Context, name: str, seconds: int) -> None:
	def waiting() -> bool:
		found = context.streams.states().get(name)
		return (found is not None) and (found.state == states.RETRY)

	assert _soon(waiting), context.streams.states()
	found = context.streams.states()[name]
	assert (found.until is not None) and (found.at is not None)
	assert round((found.until - found.at).total_seconds()) == seconds


@then("le relais n'a pas refusé de source de plus après une demi-seconde")
def no_more_refusal(context: Context) -> None:
	relay = _relay(context)
	before = relay.refused
	time.sleep(0.5)
	assert relay.refused == before


@then(parsers.re(r"le message du bandeau est (?:« (?P<text>.+) »|(?P<none>aucun))$"))
def banner_message(context: Context, text: str | None, none: str | None) -> None:
	assert context.state is not None
	said = states.message(context.state, datetime.now().astimezone())
	if none is not None:
		assert said is None, said
		return
	assert said == text


@then("le plugin répond au bandeau : aucun message")
def banner_empty(context: Context) -> None:
	assert machincast_streaming.stream_banners(context.opener("Machin_interface")) == []


@then(parsers.re(r"le plugin répond au bandeau : (?P<names>«.+»)$"))
def banner_names(context: Context, names: str) -> None:
	lines = machincast_streaming.stream_banners(context.opener("Machin_interface"))
	assert [line.split(" pour ")[1].split(" : ")[0] for line in lines] == re.findall(r"« ([^»]+) »", names), lines


@then("il ne répond aucune ligne aux sorties de l'antenne")
def no_output(context: Context) -> None:
	assert machincast_streaming.on_air_outputs(context.opener("Machin_interface")) == []


@then(parsers.parse("la fenêtre dit « {text} »"))
def window_says(context: Context, text: str) -> None:
	assert _window(context).message.text() == text


@then(parsers.re(r"la colonne « live » de « (?P<name>[^»]+) » montre (?:« (?P<mark>[^»]+) »|rien)$"))
def live_column(context: Context, name: str, mark: str | None) -> None:
	window = _window(context)
	for line in range(window.table.rowCount()):
		if window.table.item(line, NAME_COLUMN).text() == name:
			assert window.table.item(line, LIVE_COLUMN).text() == ((mark) or (""))
			return
	raise AssertionError(name)


def _line_actions(context: Context, name: str) -> list[Any]:
	window = _window(context)
	for line in range(window.table.rowCount()):
		if window.table.item(line, NAME_COLUMN).text() == name:
			return window.line_actions(line)
	raise AssertionError(name)


@then(
	parsers.re(
		r"le menu de la ligne « (?P<name>[^»]+) » propose « (?P<first>[^»]+) » et « (?P<second>[^»]+) », (?P<state>actifs|grisés)$"
	)
)
def line_menu(context: Context, name: str, first: str, second: str, state: str) -> None:
	actions = _line_actions(context, name)
	assert [action.text() for action in actions] == [first, second]
	assert [action.isEnabled() for action in actions] == [state == "actifs"] * 2


@when(parsers.parse("je choisis « {entry} » dans le menu de la ligne « {name} »"))
def choose_in_menu(context: Context, entry: str, name: str) -> None:
	window = _window(context)
	window.copy_text = context.copied.append
	window.open_url = lambda url: context.opened.append(url) or True
	for action in _line_actions(context, name):
		if action.text() == entry:
			action.trigger()
			return
	raise AssertionError(entry)


def _url(context: Context, mount: str) -> str:
	return f"http://127.0.0.1:{_relay(context).port}{mount}"


@then(parsers.parse("le presse-papiers contient l'URL de sortie du point « {mount} » du relais"))
def clipboard(context: Context, mount: str) -> None:
	assert context.copied == [_url(context, mount)]


@then(parsers.parse("l'application de l'environnement a ouvert l'URL de sortie du point « {mount} » du relais"))
def opened(context: Context, mount: str) -> None:
	assert context.opened == [_url(context, mount)]


@then(parsers.parse("l'application de l'environnement a bientôt ouvert l'URL de sortie du point « {mount} » du relais"))
def opened_soon(context: Context, qtbot: QtBot, mount: str) -> None:
	qtbot.waitUntil(lambda: context.opened == [_url(context, mount)], timeout=int(WAITING * 1000))


@when(parsers.parse("j'écris l'adresse « {address} » dans la fiche"))
def write_address(context: Context, address: str) -> None:
	card = _card(context)
	card.address.setText(address)
	card.address.textEdited.emit(address)


@when(parsers.re(r"j'écris l'URL de sortie « (?P<url>[^»]*) » dans la fiche$"))
def write_output_url(context: Context, url: str) -> None:
	card = _card(context)
	url = _expand(context, url)
	card.output_url.setText(url)
	card.output_url.textEdited.emit(url)


@when(parsers.parse("j'écris l'URL de sortie du point « {mount} » du relais dans la fiche"))
def write_output_mount(context: Context, mount: str) -> None:
	write_output_url(context, _url(context, mount))


@then(parsers.parse("l'URL de sortie de la fiche est « {url} »"))
def output_url_is(context: Context, url: str) -> None:
	assert _card(context).output_url.text() == url


@then(parsers.re(r"« Tester la diffusion » est (?P<state>grisé|actif)$"))
def broadcast_button(context: Context, state: str) -> None:
	assert _card(context).broadcast_button.isEnabled() == (state == "actif")


@when(parsers.re(r"je teste la diffusion de la fiche(?:, en n'attendant que (?P<seconds>\d+) secondes?)?$"))
def try_broadcast(context: Context, monkeypatch: pytest.MonkeyPatch, seconds: str | None) -> None:
	card = _card(context)
	card.open_url = lambda url: context.opened.append(url) or True
	if seconds is not None:
		monkeypatch.setattr(broadcast_test, "WAIT", float(seconds))
		monkeypatch.setattr(broadcast_test, "run", partial(broadcast_test.run, wait=float(seconds)))
	card.test_broadcast()


@then("le relais n'a reçu aucune source")
def relay_without_source(context: Context) -> None:
	assert _relay(context).sources == []


@then(parsers.re(r"l'administration du relais a reçu pour « (?P<mount>\S+) » le titre « (?P<title>.*) »$"))
def relay_title(context: Context, title: str, mount: str) -> None:
	"""Vide : aucun, en Ogg, dont le titre est dans le flux."""
	assert _relay(context).song.get(mount, "") == title


@given(parsers.parse("le relais garde le titre « {title} » pour « {mount} »"))
def own_title(context: Context, title: str, mount: str) -> None:
	_relay(context).kept[mount] = title


@then(parsers.parse("la fiche a proposé de tester la connexion, avec le bouton « {label} »"))
def offered_with_button(context: Context, label: str) -> None:
	assert _test_questions(context) != []
	assert context.cancel_labels[-1] == label

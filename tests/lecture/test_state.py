"""Étapes de la socket d'état du binaire lecture (https://github.com/dascritch/machincast/issues/20).

Les étapes de la diffusion viennent de tests/broadcast_steps.py. La socket est créée dans le répertoire temporaire
du scénario.
"""

import logging
import socket
import stat
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from google.protobuf.timestamp_pb2 import Timestamp
from psycopg.rows import TupleRow
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import service
from machincast.player import queries
from machincast.player.broadcast import Broadcast
from machincast.player.rundown import Event
from machincast.player.schedule_postgres import PostgresRepository
from machincast.player.state import BusyStateSocket, StateSocket
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames
from machincast.shared.protocol.reading import LONGEST_PUBLICATION, last_state, local, reference, word
from machincast.shared.protocol.reading import given as value_of
from tests.broadcast_steps import Bench, Connection, broadcast, create_sound, event, hour, plays, quoted_names, sound

scenarios("state.feature")

DELAY = 3.0


@dataclass
class Client:
	message: contract.State | None = None
	received_list: list[contract.State] = field(default_factory=list)
	feed: threading.Thread | None = None


@pytest.fixture
def client() -> Client:
	return Client()


def bench_socket(bench: Bench) -> StateSocket:
	assert bench.state is not None
	return bench.state


def open_connection(bench: Bench) -> socket.socket:
	connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
	connection.settimeout(DELAY)
	connection.connect(str(bench_socket(bench).path))
	return connection


def message(client: Client) -> contract.State:
	assert client.message is not None
	return client.message


def ongoing(client: Client) -> contract.PlayingSound:
	assert message(client).HasField("current"), message(client)
	return message(client).current


def next_(client: Client) -> contract.PlannedSound:
	assert message(client).HasField("next"), message(client)
	return message(client).next


def at(instant: Timestamp, expected: str) -> bool:
	"""Cet instant du contrat est l'heure que dit le scénario."""
	return local(instant) == hour(expected)


# ─── Étant donné ───────────────────────────────────────────


@given("la socket d'état dans un répertoire temporaire")
def temporary_socket(bench: Bench, tmp_path: Path) -> None:
	bench.state = StateSocket(tmp_path / "run" / "machincast" / "lecture.sock")


@given(parsers.parse("la dernière lecture du sonore « {name} » a fini en incident"))
def last_playback_in_incident(empty_database: Connection, name: str) -> None:
	empty_database.execute(
		"INSERT INTO airplay (play_id, started_at, ended_at, sound_id, played_duration, without_incident)"
		" VALUES (%s, '2026-10-13 12:00', '2026-10-13 12:00:01', %s, '1 s', false)",
		(uuid.uuid4(), sound(empty_database, name)),
	)


# ─── Quand ─────────────────────────────────────────────────


@when("un client lit la socket d'état")
def read(bench: Bench, client: Client) -> None:
	client.message = last_state(bench_socket(bench).path, DELAY)


@then("le message ne dit aucune relecture de la grille")
def never_reread(client: Client) -> None:
	assert value_of(message(client), "grid_reread_at") is None


@then("le message dit que la grille vient d'être relue")
def just_reread(client: Client) -> None:
	read_ = message(client)
	reread = local(value_of(read_, "grid_reread_at"))
	published = local(read_.published_at)
	assert (reread is not None) and (published is not None)
	assert timedelta(0) <= published - reread <= timedelta(seconds=1)


@when("je compte les lectures de la grille et des banques", target_fixture="reads")
def count_reads(monkeypatch: pytest.MonkeyPatch) -> list[str]:
	"""Une décision de Machin player lit la grille par son port, puis les sonores de la banque qui joue
	(https://github.com/dascritch/machincast/issues/780)."""
	reads: list[str] = []
	original_grid, original_bank = PostgresRepository.grid, queries.bank_candidates

	def grid(repository: PostgresRepository) -> list[Event]:
		reads.append("grille")
		return original_grid(repository)

	def bank_candidates(connection: Connection, bank: int) -> list[TupleRow]:
		reads.append("banque")
		return original_bank(connection, bank)

	monkeypatch.setattr(PostgresRepository, "grid", grid)
	monkeypatch.setattr(queries, "bank_candidates", bank_candidates)
	return reads


@then(parsers.parse("la grille a été lue {grid:d} fois, et les banques {banks:d} fois"))
def were_read(reads: list[str], grid: int, banks: int) -> None:
	assert (reads.count("grille"), reads.count("banque")) == (grid, banks)


@when("un client reste connecté à la socket d'état")
def remain_connected(bench: Bench, client: Client) -> None:
	connection = open_connection(bench)
	connection.settimeout(None)

	def receive() -> None:
		frames = Frames(LONGEST_PUBLICATION)
		with connection:
			while (received := connection.recv(65536)) != b"":
				for frame in frames.feed(received):
					client.received_list.append(contract.Publication.FromString(frame).state)

	client.feed = threading.Thread(target=receive, daemon=True)
	client.feed.start()


@when("un client se connecte puis se déconnecte aussitôt")
def short_connection(bench: Bench) -> None:
	open_connection(bench).close()


@when(parsers.parse("le sonore « {name} » est désactivé"))
def disable(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE sounds SET state = 'disabled' WHERE id = %s", (sound(empty_database, name),))


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le message est à l'état « {state} »"))
def said_state(client: Client, state: str) -> None:
	assert word(contract.Status, message(client).status) == state, message(client)


@then(
	parsers.re(
		r"le sonore en cours est « (?P<title>[^»]+) », un (?P<type>fichier|stream)"
		r" de l'événement « (?P<event>[^»]+) »"
	)
)
def ongoing_sound(client: Client, title: str, type: str, event: str) -> None:
	current = ongoing(client)
	kind = {"fichier": contract.SOUND_TYPE_FILE, "stream": contract.SOUND_TYPE_STREAM}[type]
	assert (current.sound.title, current.sound.type, current.sound.event.name) == (title, kind, event), current


@then(parsers.parse("il a commencé au « {start} », dure {duration:d} seconde et finira au « {end} »"))
def ongoing_time(client: Client, start: str, duration: int, end: str) -> None:
	current = ongoing(client)
	assert at(current.start, start), current
	assert (current.sound.duration_seconds == duration) and (at(current.estimated_end, end)), current


@then(parsers.re(r"l'emplacement du (?P<which>sonore en cours|prochain sonore) est le fichier de « (?P<name>[^»]+) »"))
def file_location(client: Client, bench: Bench, which: str, name: str) -> None:
	if which == "sonore en cours":
		announced_sound = ongoing(client).sound
	else:
		announced_sound = next_(client).sound
	assert announced_sound.location == str(bench.files[name]), announced_sound


@then(parsers.parse("l'emplacement du sonore en cours est l'adresse du flux « {stream} »"))
def stream_location(client: Client, server: Any, stream: str) -> None:
	assert ongoing(client).sound.location == server.address(stream), ongoing(client)


@then("sa progression est entre 0 et 1")
def progress(client: Client) -> None:
	assert 0 < ongoing(client).progress < 1, ongoing(client)


@then(parsers.parse("sa durée et sa progression sont inconnues, et il finira au « {end} », avec son événement"))
def unknown_duration(client: Client, end: str) -> None:
	current = ongoing(client)
	assert not current.sound.HasField("duration_seconds"), current
	assert not current.HasField("progress"), current
	assert at(current.estimated_end, end), current
	assert current.position_seconds > 0, current


@then("il n'y a ni sonore en cours ni prochain sonore")
def nothing(client: Client) -> None:
	assert not message(client).HasField("current"), message(client)
	assert not message(client).HasField("next"), message(client)


@then(parsers.re(r"le prochain sonore est « (?P<title>[^»]+) », (?P<healthy>sain|pas sain|à l'état sain inconnu)$"))
def next_sound(client: Client, title: str, healthy: str) -> None:
	following = next_(client)
	expected = {"sain": True, "pas sain": False, "à l'état sain inconnu": None}[healthy]
	assert (following.sound.title, value_of(following, "healthy")) == (title, expected), following


@then("il n'y a pas de sonore sortant")
def without_outgoing(client: Client) -> None:
	assert not message(client).HasField("outgoing"), message(client)


@then(parsers.parse("le sonore sortant est « {title} », avec sa position"))
def outgoing_sound(client: Client, title: str) -> None:
	assert message(client).HasField("outgoing"), message(client)
	outgoing = message(client).outgoing
	assert (outgoing.sound.title == title) and (outgoing.position_seconds > 0), outgoing


@then(parsers.parse("il commencera au « {start} », dure {duration:d} seconde et finira au « {end} »"))
def next_time(client: Client, start: str, duration: int, end: str) -> None:
	following = next_(client)
	assert at(following.estimated_start, start), following
	assert (following.sound.duration_seconds == duration) and (at(following.estimated_end, end)), following


@then(parsers.parse("le prochain sonore commencera au « {start} » et finira au « {end} »"))
def start_and_next_end(client: Client, start: str, end: str) -> None:
	following = next_(client)
	assert at(following.estimated_start, start), following
	assert at(following.estimated_end, end), following


@then(parsers.parse("le prochain sonore commencera au « {start} »"))
def next_start(client: Client, start: str) -> None:
	following = next_(client)
	assert at(following.estimated_start, start), following


@then("le deuxième passage est le prochain sonore annoncé")
def held_reservation(empty_database: Connection, client: Client) -> None:
	names = []
	for p in plays(empty_database):
		names.append(p[0])
	assert (len(names) == 2) and (names[1] == next_(client).sound.title), (names, next_(client))


def wait_end(client: Client) -> None:
	assert client.feed is not None
	client.feed.join(DELAY)
	assert not client.feed.is_alive(), "le client attend toujours la fin de la socket"


@then(parsers.re(r"le client a vu passer en cours (?P<list_>.+)"))
def seen_list(client: Client, list_: str) -> None:
	wait_end(client)
	titles: list[str] = []
	for received in client.received_list:
		title = received.current.sound.title
		if (received.HasField("current")) and ((not titles) or (titles[-1] != title)):
			titles.append(title)
	expected_names = quoted_names(list_)
	assert titles == expected_names, titles


@then(parsers.parse("son dernier message est à l'état « {state} »"))
def last(client: Client, state: str) -> None:
	wait_end(client)
	assert client.received_list != []
	assert word(contract.Status, client.received_list[-1].status) == state, client.received_list[-1]


@then("la socket d'état n'existe plus")
def erased_socket(bench: Bench) -> None:
	assert not bench_socket(bench).path.exists()


@then("le répertoire de la socket d'état n'est accessible qu'à son propriétaire")
def private_directory(bench: Bench) -> None:
	assert stat.S_IMODE(bench_socket(bench).path.parent.stat().st_mode) == 0o700


@then("la socket d'état n'est lisible et modifiable que par son propriétaire")
def private_socket(bench: Bench) -> None:
	assert stat.S_IMODE(bench_socket(bench).path.stat().st_mode) == 0o600


@given("la socket de l'intranet dans le répertoire que le service lui réserve, imité")
def reserved_directory(bench: Bench, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	"""Le répertoire de tmpfiles.d, imité : il existe déjà, au mode qu'il lui donne (2750)."""
	reserved = tmp_path / "run" / "machincast-webserver"
	reserved.mkdir(parents=True)
	reserved.chmod(0o2750)
	monkeypatch.setenv(service.INTRANET_RUNTIME_ENVIRONMENT, str(reserved))
	bench.state = StateSocket(tmp_path / "run" / "machincast" / "lecture.sock", reserved / "intranet.sock")


def _intranet(bench: Bench) -> Path:
	path = bench_socket(bench).intranet
	assert path is not None
	return path


def _first_state(path: Path) -> contract.State:
	found = last_state(path, DELAY)
	assert found is not None
	found.ClearField("published_at")
	return found


@then("la socket de l'intranet donne le même état que la socket d'état")
def same_state(bench: Bench) -> None:
	assert _first_state(_intranet(bench)) == _first_state(bench_socket(bench).path)


@then("la socket de l'intranet n'est lisible et modifiable que par son propriétaire")
def private_intranet(bench: Bench) -> None:
	assert stat.S_IMODE(_intranet(bench).stat().st_mode) == 0o600


@then("la socket de l'intranet est lisible et modifiable par son groupe")
def shared_intranet(bench: Bench) -> None:
	assert stat.S_IMODE(_intranet(bench).stat().st_mode) == 0o660


@then("le répertoire que le service réserve au serveur intranet garde ses droits")
def reserved_kept(bench: Bench) -> None:
	assert stat.S_IMODE(_intranet(bench).parent.stat().st_mode) == 0o2750


@then("la socket de l'intranet n'existe plus")
def intranet_gone(bench: Bench) -> None:
	assert not _intranet(bench).exists()


@then("une seconde diffusion sur la même socket d'état est refusée, car un autre Machin player diffuse déjà")
def broadcast_second(bench: Bench) -> None:
	with pytest.raises(BusyStateSocket, match="un autre Machin player diffuse déjà"):
		StateSocket(bench_socket(bench).path).open_()
	assert bench_socket(bench).path.exists()


# ─── Playlist immédiate (https://github.com/dascritch/machincast/issues/228) ─────


def upcoming(client: Client) -> list[contract.PlannedSound]:
	return list(message(client).upcoming)


@then(parsers.re(r"la socket annonce les sonores à venir (?P<list_>.+), sains"))
def upcoming_sounds(client: Client, list_: str) -> None:
	sounds = upcoming(client)
	titles = []
	for upcoming_sound in sounds:
		titles.append(upcoming_sound.sound.title)
	expected_names = quoted_names(list_)
	assert titles == expected_names, sounds
	assert all(upcoming_sound.healthy for upcoming_sound in sounds), sounds


@then(
	parsers.re(
		r"le (?P<which>premier|dernier) sonore à venir commencera au « (?P<start>[^»]+) »"
		r" et finira au « (?P<end>[^»]+) »"
	)
)
def upcoming_hours(client: Client, which: str, start: str, end: str) -> None:
	rank = -1
	if which == "premier":
		rank = 0
	fetched_sound = upcoming(client)[rank]
	assert at(fetched_sound.estimated_start, start), fetched_sound
	assert at(fetched_sound.estimated_end, end), fetched_sound


@then(parsers.parse("le premier sonore à venir vient de l'événement « {event} », permanent"))
def upcoming_event(client: Client, event: str) -> None:
	found = upcoming(client)[0].sound.event
	assert (found.name, value_of(found, "wall_start"), value_of(found, "wall_end")) == (event, None, None), found


@then("il n'y a aucun sonore à venir")
def no_upcoming(client: Client) -> None:
	assert upcoming(client) == []


@then(parsers.parse("le sonore en cours est joué par un événement de priorité « {priority} »"))
def ongoing_priority(client: Client, priority: str) -> None:
	assert word(contract.Priority, ongoing(client).sound.event.priority) == priority


# ─── Contexte du sonore (https://github.com/dascritch/machincast/issues/144) ─────


def identifier_of(database: Connection, table: str, name: str | None) -> int | None:
	if name is None:
		return None
	line = database.execute(f"SELECT id FROM {table} WHERE internal_name = %s", (name,)).fetchone()
	assert line is not None, name
	return int(str(line[0]))


@then(
	parsers.re(
		r"le (?P<which>sonore en cours|prochain sonore) vient de (?:la banque « (?P<bank>[^»]+) »|la séquence"
		r" « (?P<sequence>[^»]+) »), sans (?:séquence|banque), de l'événement « (?P<event>[^»]+) », permanent"
	)
)
def sound_context(
	client: Client,
	empty_database: Connection,
	which: str,
	bank: str | None,
	sequence: str | None,
	event: str,
) -> None:
	fetched_sound = next_(client).sound
	if which == "sonore en cours":
		fetched_sound = ongoing(client).sound
	assert reference(fetched_sound, "bank") == (identifier_of(empty_database, "banks", bank), bank), fetched_sound
	assert reference(fetched_sound, "sequence") == (
		identifier_of(empty_database, "sequences", sequence),
		sequence,
	), fetched_sound
	found = fetched_sound.event
	assert (found.id, found.name) == (identifier_of(empty_database, "events", event), event), found
	assert (value_of(found, "wall_start"), value_of(found, "wall_end")) == (None, None), found


@then(parsers.parse("l'événement du sonore en cours va du « {start} » au « {end} »"))
def event_bounds(client: Client, start: str, end: str) -> None:
	found = ongoing(client).sound.event
	assert (found.wall_start, found.wall_end) == (
		hour(start).replace(tzinfo=None).isoformat(),
		hour(end).replace(tzinfo=None).isoformat(),
	), found


@then(parsers.parse("le texte public du sonore en cours est « {text} »"))
def public_text(client: Client, text: str) -> None:
	assert ongoing(client).sound.public_text == text


@then(parsers.parse("le texte public du prochain sonore est « {text} »"))
def next_public_text(client: Client, text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/858 : ce qui sera annoncé aux auditeurs, au nom de l'événement qui
	prêtera le sien, masquage appliqué."""
	assert next_(client).sound.public_text == text


# ─── Coupure par un événement à venir (https://github.com/dascritch/machincast/issues/169) ─────


@given(parsers.parse("la banque « {name} » est marquée « ne pas répéter »"))
def no_repeat(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE banks SET no_repeat = true WHERE internal_name = %s", (name,))


@given(
	parsers.re(
		r"l'émission « (?P<name>[^»]+) » de (?P<start>[\d:]+) à (?P<end>[\d:]+),"
		r" qui joue la banque « (?P<bank>[^»]+) », puis le sonore « (?P<sound_name>[^»]+) »"
	)
)
def bank_show_then_sound(
	bench: Bench,
	empty_database: Connection,
	tmp_path: Path,
	name: str,
	start: str,
	end: str,
	bank: str,
	sound_name: str,
) -> None:
	event(bench, empty_database, tmp_path, name, "show", hour(f"2026-10-14 {start}"), hour(f"2026-10-14 {end}"), [])
	empty_database.execute(
		"INSERT INTO event_items (event_id, position, bank_id)"
		" SELECT e.id, 1, b.id FROM events e CROSS JOIN banks b WHERE e.internal_name = %s AND b.internal_name = %s",
		(name, bank),
	)
	empty_database.execute(
		"INSERT INTO event_items (event_id, position, sound_id) SELECT id, 2, %s FROM events WHERE internal_name = %s",
		(create_sound(bench, empty_database, tmp_path, sound_name), name),
	)


@then(
	parsers.re(
		r"le sonore en cours finira au « (?P<end>[^»]+) »,"
		r" (?:coupé par l'événement « (?P<event>[^»]+) »|sans être coupé)"
	)
)
def ongoing_sound_end(client: Client, empty_database: Connection, end: str, event: str | None) -> None:
	current = ongoing(client)
	assert at(current.estimated_end, end), current
	expected = None
	if event is not None:
		expected = identifier_of(empty_database, "events", event)
	assert reference(current, "cut_by") == (expected, event), current


@then(parsers.parse("le prochain sonore est joué par l'événement « {event} »"))
def next_event(client: Client, event: str) -> None:
	assert next_(client).sound.event.name == event, next_(client)


@given(
	parsers.re(
		r"l'émission « (?P<name>[^»]+) » de (?P<start>[\d:]+) à (?P<end>[\d:]+), avec la banque aléatoire"
		r" « (?P<bank>[^»]+) » des sonores (?P<list_>.+)"
	)
)
def random_bank_show(
	bench: Bench, empty_database: Connection, tmp_path: Path, name: str, start: str, end: str, bank: str, list_: str
) -> None:
	event(bench, empty_database, tmp_path, name, "show", hour(f"2026-10-14 {start}"), hour(f"2026-10-14 {end}"), [])
	created = empty_database.execute(
		"INSERT INTO banks (internal_name, mode) VALUES (%s, 'random') RETURNING id", (bank,)
	).fetchone()
	assert created is not None
	sound_names = quoted_names(list_)
	for position, sound_name in enumerate(sound_names, start=1):
		empty_database.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)",
			(created[0], create_sound(bench, empty_database, tmp_path, sound_name), position),
		)
	empty_database.execute(
		"INSERT INTO event_items (event_id, position, bank_id) SELECT id, 1, %s FROM events WHERE internal_name = %s",
		(created[0], name),
	)


@then("le sonore en cours n'a pas de fin estimée, sans être coupé")
def nor_end_nor_cutoff(client: Client) -> None:
	current = ongoing(client)
	assert not current.HasField("estimated_end"), current
	assert not current.HasField("cut_by"), current


@then(
	parsers.re(
		r"(?P<which>le sonore en cours|le prochain sonore), de l'événement « (?P<event>[^»]+) », est au nom de"
		r" « (?P<lender>[^»]+) »"
	)
)
def lent_sound(empty_database: Connection, client: Client, which: str, event: str, lender: str) -> None:
	"""https://github.com/dascritch/machincast/issues/399"""
	if which == "le sonore en cours":
		fetched_sound = ongoing(client).sound
	else:
		fetched_sound = next_(client).sound
	identifier = empty_database.execute("SELECT id FROM events WHERE internal_name = %s", (lender,)).fetchone()
	assert identifier is not None
	assert fetched_sound.event.name == event, fetched_sound
	assert reference(fetched_sound, "lender") == (identifier[0], lender), fetched_sound


@given("la progression publiée au plus une fois par seconde")
def publication_per_second(bench: Bench) -> None:
	bench.minimal_publication = 1.0


@then(parsers.parse("le client a reçu au plus {count:d} messages avec « {title} » en cours"))
def received_with(client: Client, count: int, title: str) -> None:
	"""https://github.com/dascritch/machincast/issues/562"""
	wait_end(client)
	received = [message for message in client.received_list if message.current.sound.title == title]
	assert 0 < len(received) <= count, received


# ─── Un état impossible à publier (https://github.com/dascritch/machincast/issues/1090) ─────


@given("un état de la diffusion que le contrat ne sait pas dire")
def unknown_field(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
	told = Broadcast._state

	def with_mood(broadcast: Broadcast, instant: datetime, *, stop: bool) -> dict[str, Any]:
		return {**told(broadcast, instant, stop=stop), "mood": "calme"}

	monkeypatch.setattr(Broadcast, "_state", with_mood)
	caplog.set_level(logging.ERROR, logger="machincast")


@then(parsers.parse("le sonore « {name} » est toujours à l'antenne"))
def still_on_air(bench: Bench, empty_database: Connection, name: str) -> None:
	current = broadcast(bench).current
	assert current is not None
	assert current.choice.sound == sound(empty_database, name)


@then("le journal de Machin player dit une seule fois que l'état n'est pas publié")
def unpublished_once(caplog: pytest.LogCaptureFixture) -> None:
	said = [record.getMessage() for record in caplog.records if "mood" in record.getMessage()]
	assert len(said) == 1, said

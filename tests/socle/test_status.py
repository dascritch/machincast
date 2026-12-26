"""Scénarios de Machin status (https://github.com/dascritch/machincast/issues/518).

Comme la purge (test_purge.py), la commande lit la base de test, désignée comme base de production d'une
configuration du scénario. Son horloge est fixée, en heure de Paris, et la sortie standard est relevée à chaque appel.
"""

import dataclasses
import time
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import psycopg
import pytest
from google.protobuf import json_format
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import programs, service, status
from machincast.cli import create_analyser
from machincast.clock import FixedClock
from machincast.configuration import Configuration
from machincast.player.state import StateSocket
from machincast.shared.protocol import player_pb2 as contract
from tests.database_fixtures import configuration_test
from tests.published import published

scenarios("status.feature")

PARIS = ZoneInfo("Europe/Paris")
Connection = psycopg.Connection[tuple[object, ...]]


@dataclasses.dataclass
class Answer:
	code: int = -1
	text: str = ""


@pytest.fixture
def answer() -> Answer:
	return Answer()


@given("une configuration dont la base de production est la base de test", target_fixture="configuration")
def configuration(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, empty_database: Connection) -> Configuration:
	monkeypatch.setenv("TZ", "Europe/Paris")
	time.tzset()
	fetched = configuration_test()
	database = dataclasses.replace(fetched.database, production=fetched.database.test)
	player = dataclasses.replace(fetched.player, state_socket=tmp_path / "run" / "etat.sock")
	return dataclasses.replace(fetched, database=database, player=player, path=tmp_path / "machincast.toml")


@given("une configuration dont la base de production est injoignable", target_fixture="configuration")
def unreachable_configuration(configuration: Configuration, tmp_path: Path) -> Configuration:
	database = dataclasses.replace(configuration.database, socket=tmp_path / "sans-postgresql")
	return dataclasses.replace(configuration, database=database)


@given(parsers.parse("l'horloge de l'état à « {instant} »"))
def clock(monkeypatch: pytest.MonkeyPatch, instant: str) -> None:
	monkeypatch.setattr(status, "CLOCK", FixedClock(datetime.fromisoformat(instant).replace(tzinfo=PARIS)))


@given("le service de diffusion est installé")
def service_installed(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(service, "read_state", lambda: service.ServiceState(installed=True, active="active"))


@given("le service de diffusion n'est pas installé")
def service_missing(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(service, "read_state", lambda: service.ABSENT)


@given(parsers.parse("le nom de la radio est « {name} »"), target_fixture="configuration")
def radio_name(configuration: Configuration, name: str) -> Configuration:
	return dataclasses.replace(configuration, metadata=dataclasses.replace(configuration.metadata, public_text=name))


def _moment(text: str) -> datetime | None:
	if text == "":
		return None
	return datetime.fromisoformat(text).replace(tzinfo=PARIS)


def _program(name: str, arguments: tuple[str, ...]) -> programs.Program:
	return programs.Program(
		pid=4242, account="radio", name=name, arguments=arguments, service=False, directory="/home/radio/machincast"
	)


@given("Machin player qui diffuse")
def player_broadcasting(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(programs, "ongoing", lambda: [_program("player", ())])


@given("Machin player en simulation")
def player_simulating(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(programs, "ongoing", lambda: [_program("player", ("--simulation", "09:00", "10:00"))])


@given("aucun Machin player ne tourne")
def no_player(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(programs, "ongoing", lambda: [_program("indexer", ())])


@given("les événements en base :")
def events(empty_database: Connection, datatable: list[list[str]]) -> None:
	_header, *lines = datatable
	for name, priority, start, end in lines:
		empty_database.execute(
			"INSERT INTO events (internal_name, priority, starts_at, ends_at) VALUES (%s, %s, %s, %s)",
			(name, priority, _moment(start), _moment(end)),
		)


@given(parsers.parse("l'événement « {name} » est supprimé"))
def event_deleted(empty_database: Connection, name: str) -> None:
	empty_database.execute("UPDATE events SET deleted_at = clock_timestamp() WHERE internal_name = %s", (name,))


@when(parsers.parse("je lance « {command} »"))
def launch(configuration: Configuration, answer: Answer, capsys: pytest.CaptureFixture[str], command: str) -> None:
	_machin, _binary, *arguments = command.split()
	capsys.readouterr()
	analyser = create_analyser(status.EXECUTABLE, status.DESCRIPTION)
	status.add_options(analyser)
	try:
		options = analyser.parse_args(arguments)
	except SystemExit as refusal:
		answer.code = int(str(refusal.code))
		return
	answer.code = status.run(configuration, options)
	answer.text = capsys.readouterr().out


@then(parsers.parse("l'état répond « {text} » avec le code {code:d}"))
def answers(answer: Answer, text: str, code: int) -> None:
	assert (answer.text, answer.code) == (f"{text}\n", code)


@then(parsers.parse("l'état n'écrit rien et se termine avec le code {code:d}"))
def writes_nothing(answer: Answer, code: int) -> None:
	assert (answer.text, answer.code) == ("", code)


@then(parsers.parse("l'état est refusé avec le code {code:d}"))
def refused(answer: Answer, code: int) -> None:
	assert answer.code == code


@then("l'état écrit les lignes :")
def writes_lines(answer: Answer, datatable: list[list[str]]) -> None:
	_header, *rows = datatable
	expected = []
	for key, value in rows:
		expected.append(f"{key}\t{value}")
	assert answer.text.splitlines() == expected, answer.text
	assert answer.code == 0


# ─── Ce que publie Machin player (https://github.com/dascritch/machincast/issues/1093) ───


@dataclasses.dataclass
class Antenna:
	socket: StateSocket
	state: contract.State


@given(parsers.parse("Machin player, qui publie « {title} » à l'antenne"), target_fixture="antenna")
def publishing(configuration: Configuration, title: str) -> Iterator[Antenna]:
	state = published(
		{
			"timestamp": "2026-11-20T10:30:00+01:00",
			"state": "playing",
			"current": {"sound_id": 12, "title": title, "position": 30.0},
			"next": {"sound_id": 13, "title": "Jingle", "healthy": False},
		}
	)
	opened = StateSocket(configuration.player.state_socket)
	opened.open_()
	opened.publish(state)
	yield Antenna(opened, state)
	opened.shut_down()


@given("la socket d'état de la configuration n'existe pas")
def no_socket(configuration: Configuration) -> None:
	assert not configuration.player.state_socket.exists()


@then("l'état donne en JSON tout ce que Machin player a publié, accents compris")
def readable_state(answer: Answer, antenna: Antenna) -> None:
	assert answer.code == 0
	assert json_format.Parse(answer.text, contract.State()) == antenna.state
	assert antenna.state.current.sound.title in answer.text


@then("Machin player n'a reçu aucune demande")
def nothing_asked(antenna: Antenna) -> None:
	assert antenna.socket.requests() == []


@then("le journal dit qu'aucun état ne se lit, et le chemin de la socket")
def nothing_read(caplog: pytest.LogCaptureFixture, configuration: Configuration) -> None:
	(said,) = [record.getMessage() for record in caplog.records]
	assert str(configuration.player.state_socket) in said

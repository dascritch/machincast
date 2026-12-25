"""Étapes des scénarios du socle de test (https://github.com/dascritch/machincast/issues/5)."""

import ast
import logging
import os
import random
import re
import stat
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import psycopg
import pytest
from _pytest.capture import CaptureResult
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import log
from machincast.audio import Plugin, UnavailableAudioOutput, create_output, play_test_sound
from machincast.clock import FixedClock, SystemClock
from machincast.configuration import AudioOutput, InvalidConfiguration, load
from machincast.log import configure as configure_log
from machincast.randomness import create_randomness
from tests.database_fixtures import CONFIGURATION_TEST, configuration_test, purge_database, sample_configuration_path
from tests.timestamp import without_timestamp

ROOT = Path(__file__).resolve().parents[2]

scenarios("base.feature")


@dataclass
class Context:
	connection: psycopg.Connection[tuple[object, ...]] | None = None
	path: Path | None = None
	error: Exception | None = None
	clock: FixedClock | None = None
	random_draws: list[random.Random] = field(default_factory=list)
	item: object = None
	screenshot: "CaptureResult[str] | None" = None


@pytest.fixture
def context() -> Context:
	return Context()


# ─── Configuration et base de test ─────────────────────────


@then(parsers.parse('la configuration de test désigne la base "{name}"'))
def designated_database(name: str) -> None:
	# La configuration du dépôt, même quand MACHINCAST_CONFIG_TEST en désigne une autre.
	assert load(CONFIGURATION_TEST).database.test == name


@then(parsers.parse('la sortie audio des tests est "{output}"'))
def sample_outputs(output: str) -> None:
	assert load(CONFIGURATION_TEST).audio.output == output


@then("la base de production de la configuration de test n'est pas celle du modèle de configuration")
def production_outside_tests() -> None:
	# Un binaire lancé avec la configuration de test ne doit pas pouvoir atteindre la vraie base de production
	# (https://github.com/dascritch/machincast/issues/7).
	model = load(ROOT / "machincast.exemple.toml")
	assert configuration_test().database.production != model.database.production


@given("une configuration de test dont la base de test porte le nom de la base de production")
def dangerous_configuration(context: Context, tmp_path: Path) -> None:
	database = configuration_test().database
	text = (
		sample_configuration_path()
		.read_text(encoding="utf-8")
		.replace(f'test = "{database.test}"', f'test = "{database.production}"')
	)
	context.path = tmp_path / "configuration-dangereuse.toml"
	context.path.write_text(text, encoding="utf-8")


@when("je charge cette configuration")
def load_configuration(context: Context) -> None:
	try:
		load(context.path)
	except InvalidConfiguration as error:
		context.error = error


@then(parsers.parse('le chargement échoue avec un message qui mentionne "{text}"'))
def failure(context: Context, text: str) -> None:
	assert context.error is not None, "le chargement aurait dû échouer"
	assert text in str(context.error)


@given("une base de test vide")
def database(context: Context, empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	context.connection = empty_database


def save_bank(context: Context, name: str) -> int:
	assert context.connection is not None
	line = context.connection.execute(
		"INSERT INTO banks (internal_name, mode) VALUES (%s, 'random') RETURNING id", (name,)
	).fetchone()
	assert line is not None
	return int(str(line[0]))


@when("j'enregistre deux banques")
def bank_two(context: Context) -> None:
	save_bank(context, "Jingles")
	save_bank(context, "Habillages")


@when("la base de test est purgée")
def purge(context: Context) -> None:
	assert context.connection is not None
	purge_database(context.connection)


@then("la base ne contient plus aucune banque")
def more_bank(context: Context) -> None:
	assert context.connection is not None
	assert context.connection.execute("SELECT count(*) FROM banks").fetchone() == (0,)


@then(parsers.parse("la prochaine banque enregistrée reçoit l'identifiant {identifier:d}"))
def put_back_identifier(context: Context, identifier: int) -> None:
	assert save_bank(context, "Nouvelle") == identifier


# ─── Horloge ───────────────────────────────────────────────


@given(parsers.parse('une horloge fixée au "{instant}"'))
def fixed_clock(context: Context, instant: str) -> None:
	context.clock = FixedClock(datetime.fromisoformat(instant))


@when(parsers.parse("l'horloge avance de {seconds:d} secondes"))
def advance(context: Context, seconds: int) -> None:
	assert context.clock is not None
	context.clock.advance(timedelta(seconds=seconds))


@then(parsers.parse('l\'horloge indique "{instant}"'))
def indicates(context: Context, instant: str) -> None:
	assert context.clock is not None
	assert context.clock.now() == datetime.fromisoformat(instant)


@then(parsers.parse('une horloge fixée au "{instant}" est refusée'))
def without_zone(instant: str) -> None:
	with pytest.raises(ValueError, match="fuseau"):
		FixedClock(datetime.fromisoformat(instant))


@then("l'horloge système donne une heure avec fuseau, proche de l'heure réelle")
def system_clock() -> None:
	instant = SystemClock().now()
	assert instant.tzinfo is not None
	assert abs(instant - datetime.now().astimezone()) < timedelta(seconds=5)


# ─── Hasard ────────────────────────────────────────────────


@given(parsers.parse("deux générateurs de hasard créés avec la graine {seed:d}"))
def generators_two(context: Context, seed: int) -> None:
	context.random_draws = [create_randomness(seed), create_randomness(seed)]


@given(parsers.parse("un générateur créé avec la graine {first:d} et un autre avec la graine {second:d}"))
def different_generators(context: Context, first: int, second: int) -> None:
	context.random_draws = [create_randomness(first), create_randomness(second)]


def draws(randomness: random.Random, count: int, among: int) -> list[int]:
	draws = []
	for _ in range(count):
		draws.append(randomness.choice(range(among)))
	return draws


@then(parsers.parse("ils tirent les mêmes {count:d} sonores parmi {among:d}"))
def same_draws(context: Context, count: int, among: int) -> None:
	first, second = context.random_draws
	assert draws(first, count, among) == draws(second, count, among)


@then(parsers.parse("leurs {count:d} tirages parmi {among:d} diffèrent"))
def different_draws(context: Context, count: int, among: int) -> None:
	first, second = context.random_draws
	assert draws(first, count, among) != draws(second, count, among)


# ─── Sortie audio ──────────────────────────────────────────


@when(parsers.parse('je crée la sortie audio "{output}" sur le périphérique "{device}"'))
def create_with_device(context: Context, output: str, device: str) -> None:
	context.item = create_output(output, device)  # type: ignore[arg-type]


@when(parsers.parse('je crée la sortie audio "{output}" sans périphérique'))
def create_without_device(context: Context, output: str) -> None:
	context.item = create_output(output, None)  # type: ignore[arg-type]


@then(parsers.parse('l\'élément GStreamer est un "{factory}"'))
def created_item(context: Context, factory: str) -> None:
	assert context.item.get_factory().get_name() == factory  # type: ignore[attr-defined]


@then(parsers.parse('son périphérique est "{device}"'))
def rule_device(context: Context, device: str) -> None:
	item = context.item
	name = "device"
	if item.get_factory().get_name() == "pipewiresink":
		name = "target-object"
	assert item.get_property(name) == device  # type: ignore[attr-defined]


@when("je joue un son de test d'une demi-seconde sur la sortie factice", target_fixture="result")
def play() -> bool:
	return play_test_sound(create_output("dummy", None), duration=timedelta(milliseconds=500))


@then("la lecture se termine sans erreur")
def finished_playback(result: bool) -> None:
	assert result is True


@when(parsers.parse("je crée une sortie dont le greffon GStreamer « {factory} » n'est pas installé"))
def missing_plugin(context: Context, factory: str) -> None:
	plugins: dict[AudioOutput, Plugin] = {
		"dummy": Plugin(factory=factory, property_=None, package="gstreamer1.0-inexistant")
	}
	try:
		create_output("dummy", None, plugins)
	except UnavailableAudioOutput as error:
		context.error = error


@then("la création échoue en nommant le paquet à installer")
def named_package(context: Context) -> None:
	assert context.error is not None, "la création aurait dû échouer"
	assert "gstreamer1.0-inexistant" in str(context.error)


# ─── Messages des exécutables ───────────────────────────────


@given("le répertoire des logs créé")
def created_log_directory(log_directory: Path) -> None:
	"""https://github.com/dascritch/machincast/issues/381 : celui du scénario (conftest.log_directory)."""
	log_directory.mkdir()


def _without_writing(monkeypatch: pytest.MonkeyPatch, forbidden: Path) -> None:
	"""Le répertoire des logs, que l'exécutable ne peut pas écrire : comme le compte du serveur intranet. Les tests
	tournent parfois en root, que os.access ne refuse jamais."""
	access = os.access

	def refused(path: Any, mode: int, **options: Any) -> bool:
		if (Path(path) == forbidden) and (mode & os.W_OK):
			return False
		return access(path, mode, **options)

	monkeypatch.setattr(log.os, "access", refused)


@given("le répertoire des logs créé, que l'exécutable ne peut pas écrire")
def read_only_log_directory(log_directory: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	log_directory.mkdir()
	_without_writing(monkeypatch, log_directory)


@given(
	parsers.parse(
		"le répertoire des logs créé, que l'exécutable ne peut pas écrire, avec « {name} », qu'il peut écrire"
	)
)
def prepared_log_file(log_directory: Path, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
	log_directory.mkdir()
	(log_directory / name).touch()
	_without_writing(monkeypatch, log_directory)


@then("le répertoire des logs est vide")
def empty_log_directory(log_directory: Path) -> None:
	assert list(log_directory.iterdir()) == []


@then(parsers.re(r"le fichier « (?P<name>[^»]+) » du répertoire des logs contient (?P<lines>«.+»)$"))
def log_file_lines(log_directory: Path, name: str, lines: str) -> None:
	expected = []
	for text in re.findall(r"« ((?:[^«»]|«[^»]*»)*) »", lines):
		expected.append(text)
	for handler in logging.getLogger("machincast").handlers:
		handler.flush()
	content = (log_directory / name).read_text(encoding="utf-8")
	assert without_timestamp(content).splitlines() == expected, content


@then(parsers.parse("le fichier « {name} » du répertoire des logs se lit et s'écrit par le groupe, pas par les autres"))
def log_file_mode(log_directory: Path, name: str) -> None:
	assert stat.S_IMODE((log_directory / name).stat().st_mode) == 0o660


@then("le répertoire des logs n'existe pas")
def no_log_directory(log_directory: Path) -> None:
	assert not log_directory.exists()


@given(parsers.parse('les messages configurés pour l\'exécutable "{executable}"'))
def configured_messages(executable: str, capsys: pytest.CaptureFixture[str]) -> None:
	# capsys est demandé dès ici : sa capture doit commencer avant l'émission des messages.
	capsys.readouterr()
	configure_log(executable)


@when(parsers.parse("le code émet une information « {information} » et une anomalie « {anomaly} »"))
def emit(information: str, anomaly: str) -> None:
	log = logging.getLogger("machincast.trial")
	log.info(information)
	log.warning(anomaly)


@when(parsers.parse("le code journalise l'erreur « {text} » d'une division par zéro"))
def logged_exception(text: str) -> None:
	"""https://github.com/dascritch/machincast/issues/574"""
	try:
		_ = 1 / 0
	except ZeroDivisionError:
		logging.getLogger("machincast.trial").exception(text)


def _with_traceback(content: str, first: str) -> None:
	"""La ligne horodatée, puis le traceback de l'exception, jusqu'à sa dernière ligne."""
	lines = without_timestamp(content.splitlines()[0] + "\n").splitlines() + content.splitlines()[1:]
	assert lines[0] == first, content
	assert lines[1] == "Traceback (most recent call last):", content
	assert "_ = 1 / 0" in content, content
	assert lines[-1] == "ZeroDivisionError: division by zero", content


@then(parsers.parse("la sortie d'erreur commence par « {first} », puis donne le traceback de la division par zéro"))
def error_with_traceback(capsys: pytest.CaptureFixture[str], first: str) -> None:
	_with_traceback(capsys.readouterr().err, first)


@then(
	parsers.parse(
		"le fichier « {name} » du répertoire des logs commence par « {first} », puis donne le traceback de la division"
		" par zéro"
	)
)
def file_with_traceback(log_directory: Path, name: str, first: str) -> None:
	for handler in logging.getLogger("machincast").handlers:
		handler.flush()
	_with_traceback((log_directory / name).read_text(encoding="utf-8"), first)


@then(parsers.parse("la sortie standard contient seulement « {text} »"))
def standard_output(capsys: pytest.CaptureFixture[str], context: Context, text: str) -> None:
	screenshot = capsys.readouterr()
	context.screenshot = screenshot
	assert without_timestamp(screenshot.out) == text + "\n", screenshot.out


@given(parsers.re(r"la verbosité demandée par l'environnement : (?P<level>aucune|« [^»]+ »)"))
def requested_level(monkeypatch: pytest.MonkeyPatch, level: str) -> None:
	"""https://github.com/dascritch/machincast/issues/1000"""
	monkeypatch.delenv(log.LEVEL_ENVIRONMENT, raising=False)
	if level != "aucune":
		monkeypatch.setenv(log.LEVEL_ENVIRONMENT, level.strip("« »"))


@when(parsers.parse("le code émet un message de débogage « {detail} » et une information « {information} »"))
def emit_detail(detail: str, information: str) -> None:
	trial = logging.getLogger("machincast.trial")
	trial.debug(detail)
	trial.info(information)


@then(parsers.re(r"la sortie standard contient, ligne par ligne, (?P<lines>«.+»)$"))
def standard_output_lines(capsys: pytest.CaptureFixture[str], lines: str) -> None:
	output = capsys.readouterr().out
	assert without_timestamp(output).splitlines() == re.findall(r"« ([^»]+) »", lines), output


@then(parsers.parse("la sortie d'erreur contient seulement « {text} »"))
def error_output(context: Context, text: str) -> None:
	assert context.screenshot is not None
	assert without_timestamp(context.screenshot.err) == text + "\n", context.screenshot.err


# ─── État de session de l'interface ─────────────────────────


@then("chaque variable globale d'un module de l'interface est remise après chaque scénario par tests/conftest.py")
def interface_session_state() -> None:
	"""https://github.com/dascritch/machincast/issues/346 : une variable qu'un module de l'interface déclare `global`
	pour la changer est un état de la session ; tests.conftest.SESSION_STATE la nomme, pour la remettre."""
	from tests.conftest import SESSION_STATE

	found = set()
	for path in sorted((ROOT / "src" / "machincast" / "interface").rglob("*.py")):
		module = ".".join(path.relative_to(ROOT / "src").with_suffix("").parts)
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			if isinstance(node, ast.Global):
				for name in node.names:
					found.add((module, name))
	assert found == set(SESSION_STATE), sorted(found ^ set(SESSION_STATE))

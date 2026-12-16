"""Scénarios de Machin prepare (https://github.com/dascritch/machincast/issues/372)."""

import argparse
import dataclasses
import re
import shutil
import tomllib
from pathlib import Path

import psycopg
import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot
from tests.database_fixtures import configuration_test

from machincast import access, plugins, service
from machincast.configuration import Configuration, load
from machincast.i18n import _
from machincast.prepare import __main__ as prepare_main
from machincast.prepare import choices as prepare_choices
from machincast.prepare import recovery
from machincast.prepare.scenarios import SCENARIOS
from machincast.prepare.wizard import (
	PAGE_GAPS,
	PAGE_RECAP,
	PAGE_RESUME,
	PAGE_SOUNDS,
	PluginInfo,
	PrepareWizard,
	Setup,
)

scenarios("prepare.feature")

NAMES = re.compile(r"« ([^»]*) »")
PLUGINS = Path(__file__).resolve().parents[2] / "plugins"


@dataclasses.dataclass
class State:
	wizard: PrepareWizard | None = None
	file: Path | None = None
	before: str = ""
	enabled: tuple[str, ...] = ()
	exit_code: int | None = None
	reachable: bool = False
	personal: Path | None = None
	welcome: Path | None = None
	setup: Setup = dataclasses.field(default_factory=Setup)
	fake: "FakeResumption | None" = None
	real: recovery.Recovery | None = None
	directory: Path | None = None


@pytest.fixture
def state(tmp_path: Path) -> State:
	return State(file=tmp_path / "machincast.toml")


def _scenario(name: str) -> object:
	return next(scenario for scenario in SCENARIOS if name in (scenario.name, scenario.key))


@then(parsers.re(r"Machin prepare propose les scénarios (?P<names>.+)"))
def proposes(names: str) -> None:
	assert [scenario.name for scenario in SCENARIOS] == NAMES.findall(names)


@then("chaque scénario a une description et des plugins qui existent")
def described() -> None:
	for scenario in SCENARIOS:
		assert scenario.description != ""
		assert [name for name in scenario.plugins if not (PLUGINS / name / "manifest.json").is_file()] == []


@then(parsers.parse("le scénario « {name} » présélectionne « {plugin} »"))
def preselects(name: str, plugin: str) -> None:
	assert plugin in _scenario(name).plugins  # type: ignore[attr-defined]


@given(parsers.re(r"un fichier machincast.toml dont les plugins activés sont (?P<names>.+)"))
def file_with_plugins(state: State, names: str) -> None:
	assert state.file is not None
	shutil.copyfile(configuration_test().path, state.file)
	state.enabled = tuple(NAMES.findall(names))
	prepare_choices.write(
		state.file,
		prepare_choices.Choices("fr", "Avant", _scenario("skip")),
		state.enabled,  # type: ignore[arg-type]
	)
	state.before = state.file.read_text(encoding="utf-8")


@when(
	parsers.re(
		r"l'installateur choisit la langue « (?P<language>[^»]*) », nomme la radio « (?P<name>[^»]*) »"
		r" et prend le scénario « (?P<scenario>[^»]*) »"
	)
)
def chooses(state: State, qtbot: QtBot, language: str, name: str, scenario: str) -> None:
	wizard = PrepareWizard("system", "", state.setup)
	qtbot.addWidget(wizard)
	wizard.language_page.language.setCurrentIndex(wizard.language_page.language.findData(language))
	wizard.name_page.name.setText(name.strip())
	wizard.scenario_page.scenarios.setCurrentRow(SCENARIOS.index(_scenario(scenario)))  # type: ignore[arg-type]
	state.wizard = wizard


@then(parsers.parse("l'assistant rend la langue « {language} », le nom « {name} » et le scénario « {key} »"))
def returned(state: State, language: str, name: str, key: str) -> None:
	assert state.wizard is not None
	chosen = state.wizard.choices()
	assert (chosen.language, chosen.radio_name, chosen.scenario.key) == (language, name, key)


@then("la page du nom de la radio n'est pas complète")
def incomplete(state: State) -> None:
	assert state.wizard is not None
	assert not state.wizard.name_page.isComplete()


@when("ses choix sont écrits")
def written(state: State) -> None:
	assert (state.wizard is not None) and (state.file is not None)
	prepare_choices.write(state.file, state.wizard.choices(), state.enabled)


@then(parsers.parse("le fichier machincast.toml a la langue « {language} » et le nom de radio « {name} »"))
def file_has(state: State, language: str, name: str) -> None:
	assert state.file is not None
	loaded = load(state.file)
	assert (loaded.service.language, loaded.metadata.public_text) == (language, name)


@then(parsers.re(r"le fichier machincast.toml active (?P<names>.+)"))
def file_enables(state: State, names: str) -> None:
	assert state.file is not None
	assert list(load(state.file).plugins.enabled) == NAMES.findall(names)


@when("Machin prepare s'achève")
def finishes(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	"""L'assistant, accepté, sans fenêtre à montrer : ses choix vont au fichier, sauf ceux de « sauter »."""
	assert (state.wizard is not None) and (state.file is not None)
	wizard = state.wizard
	monkeypatch.setattr(prepare_main, "available_display", lambda: True)
	monkeypatch.setattr(prepare_main, "PrepareWizard", lambda *_args: wizard, raising=False)
	monkeypatch.setattr(wizard, "exec", lambda: True)
	monkeypatch.setattr("machincast.prepare.wizard.PrepareWizard", lambda *_args: wizard)
	configuration: Configuration = dataclasses.replace(load(state.file), path=state.file)
	state.exit_code = prepare_main.run(configuration, argparse.Namespace(reset=False))


@then("le fichier machincast.toml est resté tel quel")
def unchanged(state: State) -> None:
	assert state.file is not None
	assert state.file.read_text(encoding="utf-8") == state.before


@when("Machin prepare se lance sans affichage graphique")
def without_display(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(prepare_main, "available_display", lambda: False)
	state.exit_code = prepare_main.run(configuration_test(), argparse.Namespace(reset=False))


@then(parsers.parse("son code de sortie est {code:d}"))
def exit_code(state: State, code: int) -> None:
	assert state.exit_code == code


@when(parsers.parse("l'installateur prend le scénario « {scenario} »"))
def takes(state: State, scenario: str) -> None:
	assert state.wizard is not None
	state.wizard.scenario_page.scenarios.setCurrentRow(SCENARIOS.index(_scenario(scenario)))  # type: ignore[arg-type]


@then(parsers.re(r"l'assistant passe de la page du scénario à celle des répertoires, avec (?P<rows>\d+) lignes?"))
def goes_to_directories(state: State, rows: str) -> None:
	assert state.wizard is not None
	_at_scenario_page(state.wizard)
	assert state.wizard.nextId() == state.wizard.pageIds()[5]
	_at_directories_page(state.wizard)
	assert len(state.wizard.directory_page.fields) == int(rows)


@then("l'assistant n'a pas de page après celle du scénario")
def ends_at_scenario(state: State) -> None:
	assert state.wizard is not None
	_at_scenario_page(state.wizard)
	assert state.wizard.nextId() == -1


def _at_scenario_page(wizard: PrepareWizard) -> None:
	wizard.setStartId(wizard.pageIds()[2])
	wizard.restart()
	assert wizard.currentPage() is wizard.scenario_page


def _at_directories_page(wizard: PrepareWizard) -> None:
	wizard.setStartId(wizard.pageIds()[5])
	wizard.restart()
	assert wizard.currentPage() is wizard.directory_page


@when(parsers.parse("il saisit le répertoire « {directory} » pour chaque banque"))
def types_directory(state: State, directory: str) -> None:
	assert state.wizard is not None
	_at_directories_page(state.wizard)
	for field in state.wizard.directory_page.fields:
		field.setText(directory)


@when("il saisit un répertoire qui existe pour chaque banque")
def types_existing_directory(state: State, tmp_path: Path) -> None:
	assert state.wizard is not None
	_at_directories_page(state.wizard)
	for number, field in enumerate(state.wizard.directory_page.fields):
		directory = tmp_path / f"sons{number}"
		directory.mkdir()
		field.setText(str(directory))


@then("la page des répertoires n'est pas complète")
def directories_incomplete(state: State) -> None:
	assert state.wizard is not None
	assert not state.wizard.directory_page.isComplete()


@then("la page des répertoires est complète")
def directories_complete(state: State) -> None:
	assert state.wizard is not None
	assert state.wizard.directory_page.isComplete()


@given("une base vide et un fichier machincast.toml")
def empty_base_and_file(state: State, empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	"""Machin prepare atteint la base de production : la configuration du scénario la fait désigner la base de test."""
	assert state.file is not None
	shutil.copyfile(configuration_test().path, state.file)
	state.reachable = True


@when("la base est injoignable")
def unreachable(state: State) -> None:
	state.reachable = False


@when("Machin prepare applique ses choix")
def applies(state: State) -> None:
	assert (state.wizard is not None) and (state.file is not None)
	configuration = dataclasses.replace(load(state.file), path=state.file)
	if state.reachable:
		database = dataclasses.replace(configuration.database, production=configuration.database.test)
		configuration = dataclasses.replace(configuration, database=database)
	state.exit_code = prepare_main.apply(configuration, state.wizard.choices())


@then(parsers.parse("le code de sortie de Machin prepare est {code:d}"))
def apply_code(state: State, code: int) -> None:
	assert state.exit_code == code


BANKS = (
	"SELECT b.internal_name, b.mode, b.no_repeat, array_agg(d.directory) FROM banks b"
	" JOIN bank_directories d ON d.bank_id = b.id GROUP BY b.id"
)


@then(parsers.re(r"la base a le fil musical « (?P<thread>[^»]*) » qui enchaîne les banques (?P<banks>.+)"))
def base_has(state: State, empty_database: psycopg.Connection[tuple[object, ...]], thread: str, banks: str) -> None:
	# Les noms suivent la langue de la session, que le chargement d'un machincast.toml en français a pu changer.
	found = empty_database.execute(
		"SELECT b.internal_name FROM events e JOIN event_items i ON i.event_id = e.id JOIN banks b ON b.id = i.bank_id"
		" WHERE e.priority = 'background_programming' AND e.internal_name = %s ORDER BY i.position",
		(_(thread),),
	).fetchall()
	assert [name for (name,) in found] == [_(name) for name in NAMES.findall(banks)]


@then(parsers.parse("la banque « {bank} » est sans répétition et les deux autres peuvent se répéter"))
def banks_are_random(state: State, empty_database: psycopg.Connection[tuple[object, ...]], bank: str) -> None:
	assert state.wizard is not None
	directories = dict(
		zip((_(b.name) for b in state.wizard.choices().scenario.banks), state.wizard.choices().directories, strict=True)
	)
	found = {name: (mode, no_repeat, directory) for name, mode, no_repeat, [directory] in empty_database.execute(BANKS)}
	assert found == {name: ("random", name == _(bank), directory) for name, directory in directories.items()}


@when(parsers.parse("l'assistant s'ouvre avec le nom de radio « {name} »"))
def opens_with_name(state: State, qtbot: QtBot, name: str) -> None:
	state.wizard = PrepareWizard("system", name)
	qtbot.addWidget(state.wizard)


@then("la page du nom de la radio est complète")
def name_complete(state: State) -> None:
	assert state.wizard is not None
	assert state.wizard.name_page.isComplete()


@given("un répertoire personnel et un répertoire d'accueil des sonores")
def personal_home(state: State, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
	state.personal = tmp_path / "personnel"
	state.welcome = tmp_path / "accueil"
	state.personal.mkdir()
	monkeypatch.setenv(access.PERSONAL_ENVIRONMENT, str(state.personal))
	monkeypatch.setenv(access.WELCOME_ENVIRONMENT, str(state.welcome))


@then("la page des répertoires ne signale rien")
def warns_nothing(state: State) -> None:
	assert state.wizard is not None
	assert state.wizard.directory_page.warning.text() == ""


@when(parsers.parse("il saisit un répertoire du répertoire personnel pour la banque « {bank} »"))
def types_personal_directory(state: State, bank: str) -> None:
	assert (state.wizard is not None) and (state.personal is not None)
	page = state.wizard.directory_page
	directory = state.personal / "sons"
	directory.mkdir()
	page.fields[page.names.index(_(bank))].setText(str(directory))


@then(
	parsers.parse(
		"la page des répertoires signale « {bank} » seule, et propose de déplacer son répertoire dans le répertoire"
		" d'accueil des sonores"
	)
)
def warns_about(state: State, bank: str) -> None:
	assert (state.wizard is not None) and (state.welcome is not None)
	warning = state.wizard.directory_page.warning.text()
	assert _(bank) in warning
	assert [name for name in state.wizard.directory_page.names if name in warning] == [_(bank)]
	assert str(state.welcome) in warning
	assert "install.sh --service" in warning


def _at_options_page(wizard: PrepareWizard) -> None:
	wizard.setStartId(wizard.pageIds()[3])
	wizard.restart()
	assert wizard.currentPage() is wizard.options_page


@then(parsers.re(r"l'assistant passe de la page du scénario à celle des options (?P<keys>.+)"))
def goes_to_options(state: State, keys: str) -> None:
	assert state.wizard is not None
	_at_scenario_page(state.wizard)
	assert state.wizard.nextId() == state.wizard.pageIds()[3]
	_at_options_page(state.wizard)
	assert state.wizard.options_page.shown == tuple(NAMES.findall(keys))


@when(parsers.parse("il coche l'option « {key} »"))
def ticks(state: State, key: str) -> None:
	assert state.wizard is not None
	_at_options_page(state.wizard)
	state.wizard.options_page.boxes[key].setChecked(True)


@when(parsers.parse("il décoche l'option « {key} »"))
def unticks(state: State, key: str) -> None:
	assert state.wizard is not None
	_at_options_page(state.wizard)
	state.wizard.options_page.boxes[key].setChecked(False)


@then(parsers.re(r"l'assistant demande (?P<count>\d+) répertoires, les banques (?P<banks>.+)"))
def asks(state: State, count: str, banks: str) -> None:
	assert state.wizard is not None
	_at_directories_page(state.wizard)
	assert state.wizard.directory_page.names == [_(name) for name in NAMES.findall(banks)]
	assert len(state.wizard.directory_page.fields) == int(count)


def _bank(connection: psycopg.Connection[tuple[object, ...]], name: str) -> tuple[object, ...]:
	found = connection.execute(
		"SELECT id, no_repeat, extract(epoch FROM min_duration), extract(epoch FROM max_duration), silence_detection,"
		" properties FROM banks WHERE internal_name = %s",
		(_(name),),
	).fetchone()
	assert found is not None
	return found


@then(
	parsers.re(
		r"la banque « (?P<bank>[^»]*) » est (?P<repeat>sans répétition|répétable), de (?P<low>\d+) à (?P<high>\d+) secondes,"
		r" à (?P<target>-\d+) LUFS, silences retirés"
	)
)
def bank_is_set(
	empty_database: psycopg.Connection[tuple[object, ...]], bank: str, repeat: str, low: str, high: str, target: str
) -> None:
	_, no_repeat, minimum, maximum, silence, properties = _bank(empty_database, bank)
	assert (no_repeat, minimum, maximum, silence) == (repeat == "sans répétition", int(low), int(high), True)
	assert properties["loudness_normalization"] == {"target": int(target), "ceiling": -1}  # type: ignore[index]


@then(parsers.parse("la banque « {bank} » n'a pas de répertoire"))
def bank_without_directory(empty_database: psycopg.Connection[tuple[object, ...]], bank: str) -> None:
	identifier = _bank(empty_database, bank)[0]
	assert empty_database.execute("SELECT 1 FROM bank_directories WHERE bank_id = %s", (identifier,)).fetchone() is None


@then(parsers.parse("la banque « {bank} » a un répertoire"))
def bank_with_directory(empty_database: psycopg.Connection[tuple[object, ...]], bank: str) -> None:
	identifier = _bank(empty_database, bank)[0]
	assert empty_database.execute("SELECT 1 FROM bank_directories WHERE bank_id = %s", (identifier,)).fetchone()


def _thread_has_station_id(connection: psycopg.Connection[tuple[object, ...]]) -> bool:
	found = connection.execute(
		"SELECT properties ? 'timely_station_id' FROM events WHERE priority = 'background_programming'"
	).fetchone()
	assert found is not None
	return bool(found[0])


@then("le fil musical a le station ID régulier")
def thread_has_station_id(empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	assert _thread_has_station_id(empty_database)


@then("le fil musical n'a pas le station ID régulier")
def thread_lacks_station_id(empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	assert not _thread_has_station_id(empty_database)


@then(parsers.parse("le fichier machincast.toml règle le station ID régulier sur la banque « {bank} »"))
def toml_sets_station_id(state: State, bank: str) -> None:
	assert state.file is not None
	section = tomllib.loads(state.file.read_text(encoding="utf-8"))["plugins"]["timely_station_id"]
	assert section == {"bank": _(bank)}


@then(
	parsers.parse(
		"la base a le fil de nuit « {thread} », tous les jours de 22 h 30 à 6 h 30, qui joue la banque « {bank} »"
	)
)
def base_has_night(empty_database: psycopg.Connection[tuple[object, ...]], thread: str, bank: str) -> None:
	found = empty_database.execute(
		"SELECT e.priority, to_char(e.starts_at AT TIME ZONE current_setting('TimeZone'), 'HH24:MI'),"
		" to_char(e.ends_at AT TIME ZONE current_setting('TimeZone'), 'HH24:MI'), cardinality(e.recurrence_days),"
		" b.internal_name FROM events e JOIN event_items i ON i.event_id = e.id JOIN banks b ON b.id = i.bank_id"
		" WHERE e.internal_name = %s",
		(_(thread),),
	).fetchall()
	assert found == [("show", "22:30", "06:30", 7, _(bank))]


@when("l'assistant arrive à la page des options")
def reaches_options(state: State) -> None:
	assert state.wizard is not None
	_at_options_page(state.wizard)


@then(parsers.parse("l'option « {ticked} » est cochée et l'option « {unticked} » ne l'est pas"))
def options_state(state: State, ticked: str, unticked: str) -> None:
	assert state.wizard is not None
	boxes = state.wizard.options_page.boxes
	assert (boxes[ticked].isChecked(), boxes[unticked].isChecked()) == (True, False)


def _at_feeds_page(wizard: PrepareWizard) -> None:
	wizard.setStartId(wizard.pageIds()[4])
	wizard.restart()
	assert wizard.currentPage() is wizard.feeds_page


@then(parsers.parse("l'assistant passe de la page du scénario à celle des feeds, avec {rows:d} lignes"))
def goes_to_feeds(state: State, rows: int) -> None:
	assert state.wizard is not None
	_at_scenario_page(state.wizard)
	assert state.wizard.nextId() == state.wizard.pageIds()[4]
	_at_feeds_page(state.wizard)
	assert len(state.wizard.feeds_page.fields) == rows
	assert state.wizard.nextId() == state.wizard.pageIds()[5]


@when(parsers.parse("il saisit les adresses « {first} » et « {second} » pour les feeds"))
def types_addresses(state: State, first: str, second: str) -> None:
	assert state.wizard is not None
	_at_feeds_page(state.wizard)
	for field, address in zip(state.wizard.feeds_page.fields, (first, second), strict=True):
		field.setText(address)


@then("la page des feeds n'est pas complète")
def feeds_incomplete(state: State) -> None:
	assert state.wizard is not None
	assert not state.wizard.feeds_page.isComplete()


@then("la page des feeds est complète")
def feeds_complete(state: State) -> None:
	assert state.wizard is not None
	assert state.wizard.feeds_page.isComplete()


@then(
	parsers.parse(
		"la base a l'événement « {event} » de priorité « {priority} », dont le seul élément est le stream de l'adresse"
		" « {url} »"
	)
)
def event_has_stream(
	empty_database: psycopg.Connection[tuple[object, ...]], event: str, priority: str, url: str
) -> None:
	found = empty_database.execute(
		"SELECT e.priority::text, f.url, f.name FROM events e JOIN event_items i ON i.event_id = e.id"
		" JOIN sounds s ON s.id = i.sound_id JOIN feeds f ON f.id = s.feed_id WHERE e.internal_name = %s",
		(_(event),),
	).fetchall()
	assert found == [(priority, url, _(event))]


@then(parsers.parse("l'événement « {event} » a pour secours de stream l'événement « {other} »"))
def event_has_fallback(empty_database: psycopg.Connection[tuple[object, ...]], event: str, other: str) -> None:
	found = empty_database.execute(
		"SELECT o.internal_name FROM events e JOIN events o ON o.id = (e.properties ->> 'stream_fallback_event')::bigint"
		" WHERE e.internal_name = %s",
		(_(event),),
	).fetchall()
	assert found == [(_(other),)]


@then(
	parsers.parse(
		"l'événement « {event} » de priorité « {priority} » a pour seul élément la banque « {bank} » et le station ID"
		" régulier"
	)
)
def event_has_bank_and_station_id(
	empty_database: psycopg.Connection[tuple[object, ...]], event: str, priority: str, bank: str
) -> None:
	found = empty_database.execute(
		"SELECT e.priority::text, b.internal_name, e.properties ? 'timely_station_id' FROM events e"
		" JOIN event_items i ON i.event_id = e.id JOIN banks b ON b.id = i.bank_id WHERE e.internal_name = %s",
		(_(event),),
	).fetchall()
	assert found == [(priority, _(bank), True)]


@given(
	parsers.re(
		r"les plugins (?P<names>.+), dont « (?P<enabled>[^»]*) » est déjà activé(?P<virtual>, « [^»]* » faisant une sortie virtuelle)?"
	)
)
def known_plugins(state: State, names: str, enabled: str, virtual: str | None) -> None:
	faking = NAMES.findall(virtual or "")
	state.setup = Setup(
		tuple(PluginInfo(name, name.title(), name in faking) for name in NAMES.findall(names)), (enabled,)
	)


@then(parsers.re(r"l'assistant propose les plugins (?P<names>.+)"))
def offers(state: State, names: str) -> None:
	assert state.wizard is not None
	assert [plugin.name for plugin in state.wizard.offered()] == NAMES.findall(names)


@when(parsers.parse("il active le plugin « {name} »"))
def activates(state: State, name: str) -> None:
	assert state.wizard is not None
	page = state.wizard.plugins_page
	state.wizard.setStartId(state.wizard.pageIds()[6])
	state.wizard.restart()
	page.boxes[name].setChecked(True)


@then(parsers.parse("l'assistant rend les plugins en plus « {name} »"))
def returns_extra(state: State, name: str) -> None:
	assert state.wizard is not None
	assert state.wizard.choices().extra_plugins == (name,)


def _at_sounds_page(wizard: PrepareWizard) -> None:
	wizard.setStartId(wizard.pageIds()[7])
	wizard.restart()
	assert wizard.currentPage() is wizard.sounds_page


@when(parsers.parse("il choisit la carte « {on_air} » pour l'antenne et « {preview} » pour la pré-écoute"))
def picks_cards(state: State, on_air: str, preview: str, monkeypatch: pytest.MonkeyPatch) -> None:
	assert state.wizard is not None
	monkeypatch.setattr(plugins.active(), "virtual_outputs", [])
	_at_sounds_page(state.wizard)
	cards = state.wizard.sounds_page.cards
	assert cards is not None
	cards.ui.on_air.setCurrentIndex(cards.ui.on_air.findData(on_air))
	cards.ui.preview.setCurrentIndex(cards.ui.preview.findData(preview))


@then(
	parsers.parse(
		"le fichier machincast.toml a la sortie « {output} », l'antenne « {on_air} » et la pré-écoute « {preview} »"
	)
)
def file_has_cards(state: State, output: str, on_air: str, preview: str) -> None:
	assert state.file is not None
	audio = load(state.file).audio
	assert (audio.output, audio.device, audio.preview) == (output, on_air, preview)


@then("la page des sorties son n'est pas complète")
def sounds_incomplete(state: State) -> None:
	assert state.wizard is not None
	assert not state.wizard.sounds_page.isComplete()


@when("l'assistant arrive à la page des sorties son")
def reaches_sounds(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	assert state.wizard is not None
	monkeypatch.setattr(plugins.active(), "virtual_outputs", [])
	_at_sounds_page(state.wizard)


@then(parsers.parse("la sortie virtuelle est permise par le plugin « {name} »"))
def virtual_allowed(name: str) -> None:
	assert plugins.active().virtual_outputs == [name]


@then("la sortie virtuelle n'est permise par aucun plugin")
def virtual_refused() -> None:
	assert plugins.active().virtual_outputs == []


class FakeResumption:
	"""Une reprise sans base : elle dit ce qu'on lui fait dire, et note ce qu'on lui demande."""

	def __init__(self, outcome: recovery.Outcome | None = None, error: str | None = None) -> None:
		self.outcome = outcome
		self.error = error
		self.started_over = False
		self.relocated: list[tuple[str, str]] = []

	def run(self, imported: Path, dump: Path) -> recovery.Outcome:
		if self.error is not None:
			raise recovery.RecoveryError(self.error)
		assert self.outcome is not None
		return self.outcome

	def start_over(self) -> None:
		self.started_over = True

	def relocate(self, old: str, new: str) -> tuple[recovery.Gap, ...]:
		self.relocated.append((old, new))
		return ()


def _outcome(name: str, *, lost: bool = False, gaps: tuple[recovery.Gap, ...] = ()) -> recovery.Outcome:
	recap = recovery.Recap(name, lost, ("Morning show",), (("Music", 12), ("Jingles", 3)))
	return recovery.Outcome(recap, gaps, configuration_test())


def _offer(state: State, fake: FakeResumption) -> None:
	state.fake = fake
	state.setup = dataclasses.replace(state.setup, resumption=fake)


def _wizard(state: State, qtbot: QtBot) -> PrepareWizard:
	if state.wizard is None:
		state.wizard = PrepareWizard("fr", "", state.setup)
		qtbot.addWidget(state.wizard)
	return state.wizard


def _at(wizard: PrepareWizard, page_id: int) -> None:
	wizard.setStartId(page_id)
	wizard.restart()


@given("une reprise d'activité proposée")
def resumption_offered(state: State) -> None:
	_offer(state, FakeResumption())


@given(parsers.parse("une reprise d'activité qui échoue avec « {error} »"))
def resumption_fails(state: State, error: str) -> None:
	_offer(state, FakeResumption(error=error))


@given(
	parsers.re(r"une reprise d'activité qui réussit pour la radio « (?P<name>[^»]*) » avec des mots de passe perdus")
)
def resumption_lost(state: State, name: str) -> None:
	_offer(state, FakeResumption(_outcome(name, lost=True)))


@given(parsers.parse("une reprise d'activité qui réussit pour la radio « {name} » avec un répertoire manquant"))
def resumption_with_gap(state: State, name: str) -> None:
	gap = recovery.Gap("Music", "/absent/music", 12, absent=True)
	_offer(state, FakeResumption(_outcome(name, gaps=(gap,))))


@given(parsers.parse("une reprise d'activité qui réussit pour la radio « {name} » sans répertoire manquant"))
def resumption_whole(state: State, name: str) -> None:
	_offer(state, FakeResumption(_outcome(name)))


@when("l'installateur est à la page de la langue")
def at_language(state: State, qtbot: QtBot) -> None:
	_at(_wizard(state, qtbot), 0)


@then("la page suivante est celle de la reprise")
def next_is_resume(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.nextId() == PAGE_RESUME)


@then("la page suivante est celle du nom de la radio")
def next_is_name(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.nextId() == 1)


@then("la page suivante est celle du bilan")
def next_is_recap(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.nextId() == PAGE_RECAP)


@then("la page suivante est celle des répertoires manquants")
def next_is_gaps(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.nextId() == PAGE_GAPS)


@then("la page suivante est celle des sorties son")
def next_is_sounds(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.nextId() == PAGE_SOUNDS)


@then("la page suivante est celle de la reprise")
def next_is_resume_again(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.nextId() == PAGE_RESUME)


@when("l'installateur est à la page de la reprise et ne saisit aucun fichier")
def at_resume_empty(state: State, qtbot: QtBot) -> None:
	wizard = _wizard(state, qtbot)
	_at(wizard, PAGE_RESUME)
	assert wizard.page(PAGE_RESUME).validatePage()


@then("la page de la reprise est complète")
def resume_complete(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.page(PAGE_RESUME).isComplete())


@when(parsers.parse("l'installateur saisit les fichiers de reprise « {parameters} » et « {dump} »"))
def types_resume_files(state: State, qtbot: QtBot, parameters: str, dump: str) -> None:
	wizard = _wizard(state, qtbot)
	_at(wizard, PAGE_RESUME)
	page = wizard.page(PAGE_RESUME)
	page.parameters.setText(parameters)  # type: ignore[attr-defined]
	page.dump.setText(dump)  # type: ignore[attr-defined]


@then("la page de la reprise n'est pas complète")
def resume_incomplete(state: State) -> None:
	assert (state.wizard is not None) and (not state.wizard.page(PAGE_RESUME).isComplete())


def _resume(state: State, qtbot: QtBot, tmp_path: Path) -> bool:
	wizard = _wizard(state, qtbot)
	_at(wizard, PAGE_RESUME)
	page = wizard.page(PAGE_RESUME)
	parameters = tmp_path / "machincast.toml"
	dump = tmp_path / "base.dump"
	parameters.write_text("", encoding="utf-8")
	dump.write_text("", encoding="utf-8")
	page.parameters.setText(str(parameters))  # type: ignore[attr-defined]
	page.dump.setText(str(dump))  # type: ignore[attr-defined]
	assert page.isComplete()
	return page.validatePage()


@when("l'installateur saisit des fichiers de reprise qui existent et quitte la page")
def resumes(state: State, qtbot: QtBot, tmp_path: Path) -> None:
	state.exit_code = int(_resume(state, qtbot, tmp_path))


@then(parsers.parse("la page de la reprise reste affichée avec l'erreur « {error} »"))
def resume_error(state: State, error: str) -> None:
	assert (state.wizard is not None) and (state.exit_code == 0)
	assert state.wizard.page(PAGE_RESUME).error.text() == error  # type: ignore[attr-defined]


def _after_recap(state: State, qtbot: QtBot, tmp_path: Path, chosen: str | None) -> None:
	assert _resume(state, qtbot, tmp_path)
	assert state.wizard is not None
	_at(state.wizard, PAGE_RECAP)
	recap = state.wizard.recap_page()
	if chosen is not None:
		recap.options[chosen].setChecked(True)
	recap.validatePage()


@when("l'installateur reprend, puis continue après le bilan")
def resumes_and_continues(state: State, qtbot: QtBot, tmp_path: Path) -> None:
	_after_recap(state, qtbot, tmp_path, None)


CHOICES = {
	"Try again with another backup": "retry",
	"Start again with a blank use case": "blank",
	"Interrupt the installation": "interrupt",
}


@when(parsers.re(r"l'installateur reprend, puis choisit « (?P<text>[^»]*) » après le bilan"))
def resumes_and_chooses(state: State, qtbot: QtBot, tmp_path: Path, text: str) -> None:
	_after_recap(state, qtbot, tmp_path, CHOICES[text])


def _recap_text(state: State) -> str:
	assert state.wizard is not None
	_at(state.wizard, PAGE_RECAP)
	recap = state.wizard.page(PAGE_RECAP)
	return recap.summary.text()  # type: ignore[attr-defined]


@then(parsers.parse("le bilan dit la radio « {name} »"))
def recap_radio(state: State, name: str) -> None:
	assert name in _recap_text(state)


@then("le bilan dit que les mots de passe n'ont pas pu être retrouvés")
def recap_lost(state: State) -> None:
	assert _("The passwords could not be recovered: the key of the configuration file does not open them.") in (
		_recap_text(state)
	)


@then(parsers.parse("le bilan compte {events:d} événement récurrent et {banks:d} banques"))
def recap_counts(state: State, events: int, banks: int) -> None:
	assert state.wizard is not None
	_at(state.wizard, PAGE_RECAP)
	tree = state.wizard.page(PAGE_RECAP).tree  # type: ignore[attr-defined]
	assert [tree.topLevelItem(row).childCount() for row in range(tree.topLevelItemCount())] == [events, banks]


@when("il donne un répertoire qui existe pour le répertoire manquant")
def gives_directory(state: State, tmp_path: Path) -> None:
	assert state.wizard is not None
	_at(state.wizard, PAGE_GAPS)
	state.directory = tmp_path / "found"
	state.directory.mkdir()
	page = state.wizard.page(PAGE_GAPS)
	page.fields[0].setText(str(state.directory))  # type: ignore[attr-defined]
	page.validatePage()


@then("la reprise a déplacé le répertoire manquant vers ce répertoire")
def relocated(state: State) -> None:
	assert (state.fake is not None) and (state.directory is not None)
	assert state.fake.relocated == [("/absent/music", str(state.directory))]


@then("la base de la reprise a été remise à neuf")
def started_over(state: State) -> None:
	assert (state.fake is not None) and (state.fake.started_over)


@then("l'assistant est refusé")
def refused(state: State) -> None:
	assert (state.wizard is not None) and (state.wizard.result() == 0) and (not state.wizard.isVisible())


def _database_configuration() -> Configuration:
	configuration = configuration_test()
	database = dataclasses.replace(configuration.database, production=configuration.database.test)
	return dataclasses.replace(configuration, database=database)


@given("une base vide")
def empty_base(state: State, empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	state.real = recovery.Recovery(_database_configuration())


def _bank_with_sounds(connection: psycopg.Connection[tuple[object, ...]], directory: Path) -> None:
	bank = connection.execute(
		"INSERT INTO banks (internal_name, mode) VALUES ('Musique', 'random') RETURNING id"
	).fetchall()[0][0]
	connection.execute("INSERT INTO bank_directories (bank_id, directory) VALUES (%s, %s)", (bank, str(directory)))
	for position, name in enumerate(("a.mp3", "b.mp3"), start=1):
		sound = connection.execute(
			"INSERT INTO sounds (type, location, state) VALUES ('file', %s, 'active') RETURNING id",
			(str(directory / name),),
		).fetchall()[0][0]
		connection.execute(
			"INSERT INTO bank_sounds (bank_id, sound_id, position) VALUES (%s, %s, %s)", (bank, sound, position)
		)


@given("une base vide avec la banque « Musique » sur un répertoire absent et deux sonores actifs")
def base_with_missing(state: State, empty_database: psycopg.Connection[tuple[object, ...]], tmp_path: Path) -> None:
	state.real = recovery.Recovery(_database_configuration())
	state.directory = tmp_path / "absent"
	_bank_with_sounds(empty_database, state.directory)


@then(parsers.parse("la reprise voit le répertoire absent de la banque « {bank} », avec {missing:d} sonores manquants"))
def sees_gap(state: State, bank: str, missing: int) -> None:
	assert (state.real is not None) and (state.directory is not None)
	with state.real._connect() as connection:
		assert recovery.gaps(connection) == (recovery.Gap(bank, str(state.directory), missing, absent=True),)


@when("le répertoire de la banque « Musique » est déplacé vers un répertoire qui existe")
def moves_directory(state: State, tmp_path: Path) -> None:
	assert (state.real is not None) and (state.directory is not None)
	new = tmp_path / "ici"
	new.mkdir()
	state.real.relocate(str(state.directory), str(new))
	state.directory = new


@then("les sonores de la banque « Musique » ont leur emplacement dans ce répertoire")
def sounds_moved(state: State, empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	assert state.directory is not None
	found = empty_database.execute("SELECT location FROM sounds ORDER BY location").fetchall()
	assert [row[0] for row in found] == [str(state.directory / "a.mp3"), str(state.directory / "b.mp3")]
	directories = empty_database.execute("SELECT directory FROM bank_directories").fetchall()
	assert [row[0] for row in directories] == [str(state.directory)]


@then("aucun fichier n'a été créé dans ce répertoire")
def nothing_created(state: State) -> None:
	assert (state.directory is not None) and (list(state.directory.iterdir()) == [])


@then("la base est une installation neuve")
def base_is_fresh(state: State) -> None:
	assert (state.real is not None) and (state.real.fresh())


@when("une banque est créée")
def bank_created(empty_database: psycopg.Connection[tuple[object, ...]]) -> None:
	empty_database.execute("INSERT INTO banks (internal_name, mode) VALUES ('Une banque', 'random')")


@then("la base n'est plus une installation neuve")
def base_not_fresh(state: State) -> None:
	assert (state.real is not None) and (not state.real.fresh())


@when("la base est remise à neuf")
def base_started_over(state: State) -> None:
	assert state.real is not None
	state.real.start_over()


@given("un service installé pour la production")
def service_installed(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	assert state.file is not None
	shutil.copyfile(configuration_test().path, state.file)
	state.before = state.file.read_text(encoding="utf-8")
	monkeypatch.setattr(prepare_main.service, "read_state", lambda: service.ServiceState(True, "active"))


@given("un service absent")
def service_absent(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(prepare_main.service, "read_state", lambda: service.ABSENT)


@when("Machin prepare se lance avec --reset sans le mot de passe")
def reset_without_password(state: State, monkeypatch: pytest.MonkeyPatch) -> None:
	assert state.file is not None
	monkeypatch.setattr(prepare_main, "confirm_password", lambda: False)
	state.exit_code = prepare_main.reset(dataclasses.replace(load(state.file), path=state.file))


@when("Machin prepare se lance avec --reset")
def reset_run(state: State) -> None:
	assert state.file is not None
	configuration = dataclasses.replace(load(state.file), path=state.file)
	database = dataclasses.replace(configuration.database, production=configuration.database.test)
	state.exit_code = prepare_main.reset(dataclasses.replace(configuration, database=database))


@then("le fichier machincast.toml n'a plus que sa section database")
def only_database(state: State) -> None:
	assert state.file is not None
	assert list(tomllib.loads(state.file.read_text(encoding="utf-8"))) == ["database"]

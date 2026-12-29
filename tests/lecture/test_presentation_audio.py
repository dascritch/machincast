"""Scénarios de la présentation des sorties au serveur audio (https://github.com/dascritch/machincast/issues/296,
https://github.com/dascritch/machincast/issues/343).

Les sorties sont de vrais éléments GStreamer, créés sans être lancés : aucun serveur audio n'est joint.
"""

import ast
import re
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import antenna_port, audio
from machincast.configuration import PROJECT_DIRECTORY, Audio, AudioOutput
from machincast.devices import Device
from tests.lecture.test_locked_output import PipeWireBench, _pipewire_present, _stop

scenarios("presentation_audio.feature")

PROGRAMS = {
	"Machin player": audio.ON_AIR,
	"la pré-écoute": audio.PREVIEW,
	"l'essai de la sortie": audio.TRIAL,
}
ICON_KEYS = {
	"pipewiresink": "application.icon-name",
	"pulsesink": "application.icon_name",
	"pipewiresrc": "application.icon-name",
	"pulsesrc": "application.icon_name",
}
SOURCES = frozenset({"pipewiresrc", "pulsesrc"})
BINARIES = {"Machin_player": "ON_AIR", "Machin_cast": "STREAMING", "Machin_interface": "PREVIEW"}
MAINS = {
	"Machin_player": "src/machincast/player/__main__.py",
	"Machin_cast": "src/machincast/cast/__main__.py",
	"Machin_interface": "src/machincast/interface/__main__.py",
}


@pytest.fixture
def context() -> SimpleNamespace:
	return SimpleNamespace(output=None, source=None)


@when(parsers.parse("je crée la sortie « {output} » de {program}"))
def create(context: SimpleNamespace, output: AudioOutput, program: str) -> None:
	context.output = audio.create_output(output, None, presentation=PROGRAMS[program])


def _factory(item: audio.Gst.Element) -> str:
	factory = item.get_factory()
	assert factory is not None
	return str(factory.get_name())


@when(parsers.parse("je crée l'écoute de l'antenne « {output} »"))
def create_monitoring(context: SimpleNamespace, output: AudioOutput) -> None:
	block = antenna_port.monitor_source(Audio(output=output, device="casque", preview="casque"))
	elements = block.iterate_elements()
	result, item = elements.next()
	while result == audio.Gst.IteratorResult.OK:
		if _factory(item) in SOURCES:
			context.source = item
		result, item = elements.next()
	assert context.source is not None


@when(parsers.parse("je crée la capture du streaming « {output} »"))
def create_streaming_capture(context: SimpleNamespace, output: AudioOutput) -> None:
	block = antenna_port.monitor_source(Audio(output=output, device="casque", preview="casque"), audio.STREAMING)
	elements = block.iterate_elements()
	result, item = elements.next()
	while result == audio.Gst.IteratorResult.OK:
		if _factory(item) in SOURCES:
			context.source = item
		result, item = elements.next()
	assert context.source is not None


def _on_air_monitoring(_monkeypatch: pytest.MonkeyPatch) -> audio.Gst.Element:
	return antenna_port.monitor_source(Audio(output="pipewire", device="casque", preview="casque"))


def _input_monitoring(monkeypatch: pytest.MonkeyPatch) -> audio.Gst.Element:
	monkeypatch.setattr(audio, "input_devices", lambda _output: [Device("studio", "Studio")])
	return antenna_port.input_source(Audio(output="pipewire", device="casque", preview="casque"), "studio")


def _on_air_input(_monkeypatch: pytest.MonkeyPatch) -> audio.Gst.Element:
	block = audio.Gst.Bin.new(None)
	block.add(audio.create_capture("pipewire", "studio"))
	return block


CAPTURES = {
	"l'écoute de l'antenne": _on_air_monitoring,
	"le VU-mètre et la pré-écoute d'une entrée": _input_monitoring,
	"la voie d'antenne d'une entrée": _on_air_input,
}


@when(parsers.parse("je crée {capture} sous PipeWire"))
def create_a_capture(context: SimpleNamespace, monkeypatch: pytest.MonkeyPatch, capture: str) -> None:
	elements: list[audio.Gst.Element] = []
	CAPTURES[capture](monkeypatch).iterate_elements().foreach(elements.append)
	for element in elements:
		if _factory(element) == "pipewiresrc":
			context.source = element


@then(parsers.parse("la source réserve au moins {count:d} tampons"))
def buffers_kept(context: SimpleNamespace, count: int) -> None:
	assert context.source.get_property("min-buffers") >= count


@then(
	parsers.parse(
		"le nœud PipeWire du flux se nomme « {node} », décrit « {description} »",
	)
)
def output_node(context: SimpleNamespace, node: str, description: str) -> None:
	_node(context.output, node, description)


@then(parsers.parse("le nœud PipeWire de la source se nomme « {node} », décrit « {description} »"))
def source_node(context: SimpleNamespace, node: str, description: str) -> None:
	_node(context.source, node, description)


def _node(item: audio.Gst.Element, node: str, description: str) -> None:
	properties = item.get_property("stream-properties")
	assert properties is not None
	assert properties.get_string("node.name") == node
	assert properties.get_string("node.description") == description


@then(parsers.parse("la sortie se présente comme « {name} », pour le flux « {stream} », avec l'icône « {icon} »"))
def presented(context: SimpleNamespace, name: str, stream: str, icon: str) -> None:
	_presented(context.output, name, stream, icon)


@then(parsers.parse("la source se présente comme « {name} », pour le flux « {stream} », avec l'icône « {icon} »"))
def source_presented(context: SimpleNamespace, name: str, stream: str, icon: str) -> None:
	_presented(context.source, name, stream, icon)


@then("la source écoute la sortie de son périphérique (stream.capture.sink)")
def capture_kept(context: SimpleNamespace) -> None:
	properties = context.source.get_property("stream-properties")
	assert properties.get_value("stream.capture.sink") is True


@when(parsers.parse("{binary} se nomme"), target_fixture="names")
def named(binary: str) -> list[str]:
	"""Dans un processus à part : GLib ne retient que le premier nom d'application d'un processus."""
	code = (
		"from machincast import audio\n"
		f"audio.identify(audio.{BINARIES[binary]}, {binary!r})\n"
		"print(audio.GLib.get_application_name())\n"
		"print(audio.GLib.get_prgname())\n"
	)
	completed = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
	return completed.stdout.splitlines()


@when(parsers.parse("{first}, puis {second}, se nomment dans le même processus"), target_fixture="names")
def named_twice(first: str, second: str, warnings: list[str]) -> list[str]:
	"""Dans un processus à part ; ce que GLib avertit sort sur la sortie d'erreur."""
	code = (
		"from machincast import audio\n"
		f"audio.identify(audio.{BINARIES[first]}, {first!r})\n"
		f"audio.identify(audio.{BINARIES[second]}, {second!r})\n"
		"print(audio.GLib.get_application_name())\n"
		"print(audio.GLib.get_prgname())\n"
	)
	completed = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
	warnings.extend(completed.stderr.splitlines())
	return completed.stdout.splitlines()


@pytest.fixture
def warnings() -> list[str]:
	return []


@then(parsers.parse("GLib le nomme « {name} », du programme « {binary} »"))
def named_by_glib(names: list[str], name: str, binary: str) -> None:
	assert names == [name, binary]


@then("GLib n'a rien averti")
def no_glib_warning(warnings: list[str]) -> None:
	assert warnings == []


@then("la fonction run de Machin_player, de Machin_cast et de Machin_interface commence par se nommer")
def named_at_launch() -> None:
	for binary, file in MAINS.items():
		module = ast.parse((PROJECT_DIRECTORY / file).read_text(encoding="utf-8"))
		run = None
		for node in module.body:
			if (isinstance(node, ast.FunctionDef)) and (node.name == "run"):
				run = node
		assert run is not None, file
		statements = run.body
		if ast.get_docstring(run) is not None:
			statements = run.body[1:]
		first = ast.unparse(statements[0])
		assert first.startswith("audio.identify("), (binary, first)


def _presented(output: audio.Gst.Element, name: str, stream: str, icon: str) -> None:
	properties = output.get_property("stream-properties")
	assert properties is not None
	assert output.get_property("client-name") == name
	assert properties.get_string("application.name") == name
	assert properties.get_string("media.name") == stream
	assert properties.get_string(ICON_KEYS[_factory(output)]) == icon


@then("la sortie est créée, sans présentation")
def without_presentation(context: SimpleNamespace) -> None:
	assert context.output is not None
	assert context.output.find_property("client-name") is None


@then(parsers.parse("les propriétés du client PipeWire de la sortie nomment « {name} », avec l'icône « {icon} »"))
def client_pipewire(context: SimpleNamespace, name: str, icon: str) -> None:
	properties = context.output.get_property("client-properties")
	assert properties is not None
	assert (properties.get_string("application.name"), properties.get_string("application.icon-name")) == (name, icon)


@then("chaque appel à create_output, hors des tests, passe une présentation")
def present_calls() -> None:
	without = []
	for file in sorted((PROJECT_DIRECTORY / "src").rglob("*.py")):

		def present_node(node, file) -> None:
			if (not isinstance(node, ast.Call)) or (ast.unparse(node.func).split(".")[-1] != "create_output"):
				return
			found = False
			for word in node.keywords:
				if word.arg == "presentation":
					found = True
					break
			if not found:
				without.append(f"{file.relative_to(PROJECT_DIRECTORY)}:{node.lineno}")

		for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
			present_node(node, file)
	assert without == []


@then(parsers.parse("install.sh installe l'icône de MachinCast en « {path} » du compte"))
def installed_icon(path: str) -> None:
	assert path == f"icons/hicolor/512x512/apps/{audio.ICON}.png"
	install = (PROJECT_DIRECTORY / "install.sh").read_text(encoding="utf-8")
	assert f'ICONE_DU_THEME="${{XDG_DATA_HOME:-${{HOME}}/.local/share}}/{path}"' in install
	assert Path(PROJECT_DIRECTORY / "src/machincast/interface/machincast.png").is_file()
	assert 'installer_icone "${ICONE_DU_THEME}"' in install


# ─── Un vrai PipeWire (https://github.com/dascritch/machincast/issues/1113) ─


@pytest.fixture
def bench(tmp_path: Path) -> Iterator[PipeWireBench]:
	if not _pipewire_present():
		pytest.skip("pipewire ou wireplumber absent")
	bench = PipeWireBench(tmp_path)
	bench.start()
	yield bench
	bench.halt()


@given("un vrai PipeWire, avec la sortie « antenne »")
def real_pipewire(bench: PipeWireBench) -> None:
	bench.create_output("antenne")


@given("un programme déjà connecté, qui note le nom de chaque client à son arrivée", target_fixture="watcher")
def watcher(bench: PipeWireBench) -> Iterator[subprocess.Popen[str]]:
	"""pw-cli, resté ouvert : comme Plasma, il garde ce que PipeWire a dit d'un client à son arrivée ; pw-dump et pw-mon
	relisent le client, déjà renommé."""
	with subprocess.Popen(
		["pw-cli"], env=bench.env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
	) as process:
		assert bench._wait(lambda: any(_clients_named(bench, "pw-cli")))
		yield process
		process.terminate()


def _clients_named(bench: PipeWireBench, name: str) -> Iterator[bool]:
	for object_ in bench.objects():
		info = object_.get("info")
		if (object_.get("type") == "PipeWire:Interface:Client") and (isinstance(info, dict)):
			yield info.get("props", {}).get("application.name") == name


@when(parsers.parse("{binary} y joue un son"), target_fixture="noted")
def real_sound(bench: PipeWireBench, watcher: subprocess.Popen[str], binary: str) -> list[str]:
	"""Les noms notés, demandés pendant que le son joue. Le programme se dit d'abord prêt : GStreamer peut mettre plusieurs
	secondes à examiner ses greffons, avant que PipeWire n'ait un flux à relier."""
	player = subprocess.Popen(
		[sys.executable, "-m", "tests.pipewire_player", binary],
		env=bench.env,
		stdin=subprocess.PIPE,
		stdout=subprocess.PIPE,
		text=True,
	)
	assert player.stdout is not None
	assert player.stdout.readline().strip() == "prêt"
	program = getattr(audio, BINARIES[binary]).program
	linked = bench._wait(lambda: bench.linked_to(program) == {"antenne"})
	summary = bench.summary()
	noted, _errors = watcher.communicate("ls Client\nquit\n", timeout=10)
	_stop(player)
	assert linked, summary
	return re.findall(r'application\.name = "([^"]*)"', noted)


@then(parsers.parse("il a noté « {name} », et jamais le nom de l'interpréteur"))
def noted_name(noted: list[str], name: str) -> None:
	assert name in noted
	assert [other for other in noted if other.startswith("python")] == []


# ─── La configuration des clients de PipeWire ──────────────


@given("la configuration des clients de PipeWire du système", target_fixture="of_system")
def system_client_configuration() -> str:
	path = Path("/usr/share/pipewire/client.conf")
	if not path.is_file():
		pytest.skip("pipewire absent")
	return path.read_text(encoding="utf-8")


def _loaded(text: str) -> tuple[set[str], set[tuple[str, str]]]:
	"""Les modules et les greffons SPA que charge une configuration, sans ses commentaires."""
	kept = re.sub(r"^\s*#.*$", "", text, flags=re.MULTILINE)
	return set(re.findall(r"libpipewire-module-[\w-]+", kept)), set(re.findall(r"(\S+)\s*=\s*(\S+/libspa-\S+)", kept))


@then(parsers.parse("celle de {binary} charge les mêmes modules et les mêmes greffons, sous le nom « {name} »"))
def same_configuration(of_system: str, binary: str, name: str) -> None:
	own = audio.client_configuration(binary).read_text(encoding="utf-8")
	for ours, system in zip(_loaded(own), _loaded(of_system), strict=True):
		assert system <= ours
	assert f'application.name = "{name}"' in own

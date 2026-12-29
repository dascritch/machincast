"""Étapes des scénarios de la langue des messages (https://github.com/dascritch/machincast/issues/360)."""

import itertools
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast import catalog, i18n, service_language

ROOT = Path(__file__).resolve().parents[2]

scenarios("language.feature")

LANGUAGE_VARIABLES = ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG")


@dataclass
class Context:
	variables: dict[str, str] = field(default_factory=dict)
	process: subprocess.CompletedProcess[str] | None = None
	relaunches: list[tuple[str, object, dict[str, str]]] = field(default_factory=list)


def _variables(text: str) -> dict[str, str]:
	"""« LC_ALL=fr_CA.UTF-8 LANG=en_US.UTF-8 » : les variables de langue d'une session."""
	pair_list = []
	for pair in text.split():
		pair_list.append(pair.split("=", 1))
	return dict(pair_list)


def _session(text: str) -> dict[str, str]:
	"""L'environnement d'un programme lancé dans cette session : celui des scénarios, sans leurs variables de langue."""
	environment = {}
	for key, value in os.environ.items():
		if key not in LANGUAGE_VARIABLES:
			environment[key] = value
	environment.update(_variables(text))
	return environment


@given(parsers.re("les variables de langue « (?P<variables>.*) »"), target_fixture="context")
def language_variables(variables: str) -> Context:
	return Context(variables=_variables(variables))


@then(parsers.parse("la langue des messages est « {code} »"))
def language_is(context: Context, code: str) -> None:
	assert i18n.language(context.variables) == code, context.variables


@when(parsers.parse("je demande l'aide de Machin_player dans une session « {variables} »"), target_fixture="context")
def player_help(variables: str) -> Context:
	process = subprocess.run(
		[sys.executable, "-m", "machincast.player", "--help"],
		capture_output=True,
		text=True,
		timeout=60,
		env=_session(variables),
	)
	return Context(process=process)


@then(parsers.parse("l'aide commence par « {start} »"))
def help_starts(context: Context, start: str) -> None:
	assert context.process is not None
	assert context.process.returncode == 0, context.process.stderr
	description = context.process.stdout.split("\n\n", 1)[1]
	assert " ".join(description.split()).startswith(start), context.process.stdout


@when(
	parsers.parse("j'ouvre les préférences de l'interface dans une session « {variables} »"),
	target_fixture="context",
)
def open_preferences(variables: str) -> Context:
	program = (
		"from PySide6.QtWidgets import QDialog\n"
		"from machincast.interface.application import application\n"
		"from machincast.interface.ui.preferences import Ui_PreferencesWindow\n"
		"application('essai')\n"
		"window = QDialog()\n"
		"Ui_PreferencesWindow().setupUi(window)\n"
		"print(window.windowTitle())\n"
	)
	environment = _session(variables) | {"QT_QPA_PLATFORM": "offscreen"}
	process = subprocess.run(
		[sys.executable, "-c", program], capture_output=True, text=True, timeout=60, env=environment
	)
	return Context(process=process)


@when(
	parsers.parse("je demande les noms des états d'un sonore dans une session « {variables} »"),
	target_fixture="context",
)
def state_names(variables: str) -> Context:
	"""https://github.com/dascritch/machincast/issues/567"""
	program = (
		"from machincast.indexer.check import LABELS\n"
		"from machincast.interface.lists import STATES\n"
		"print('|'.join(LABELS.values()))\n"
		"print('|'.join(STATES.values()))\n"
	)
	environment = _session(variables) | {"QT_QPA_PLATFORM": "offscreen"}
	process = subprocess.run(
		[sys.executable, "-c", program], capture_output=True, text=True, timeout=60, env=environment
	)
	return Context(process=process)


@when(
	parsers.parse("je demande les libellés et les nombres de l'interface dans une session « {variables} »"),
	target_fixture="context",
)
def interface_texts(variables: str) -> Context:
	"""https://github.com/dascritch/machincast/issues/768 : chaque valeur sur sa ligne, dans l'ordre des étapes."""
	program = (
		"from datetime import timedelta\n"
		"from PySide6.QtWidgets import QDoubleSpinBox\n"
		"from machincast.i18n import whole\n"
		"from machincast.interface import preferences, timeline, vu_meter\n"
		"from machincast.interface.application import application\n"
		"from machincast.interface.lists import PRIORITIES, TYPES\n"
		"from machincast.shared.fades import LABELS\n"
		"application('essai')\n"
		"field = QDoubleSpinBox()\n"
		"preferences.set_(field, 'tenth', timedelta(minutes=1))\n"
		"field.setValue(10.0)\n"
		"print('|'.join(TYPES.values()))\n"
		"print(PRIORITIES['fallback'])\n"
		"print(LABELS['starts'])\n"
		"print(field.text())\n"
		"print(timeline.instant(40.0))\n"
		"print(f'{whole(44100)} Hz')\n"
		"print(', '.join(vu_meter.CHANNEL_NAMES))\n"
	)
	environment = _session(variables) | {"QT_QPA_PLATFORM": "offscreen"}
	process = subprocess.run(
		[sys.executable, "-c", program], capture_output=True, text=True, timeout=60, env=environment
	)
	return Context(process=process)


def _line(context: Context, rank: int) -> str:
	assert context.process is not None
	assert context.process.returncode == 0, context.process.stderr
	return context.process.stdout.splitlines()[rank]


@then(parsers.re("les types d'un sonore se nomment (?P<names>.+)"))
def type_names(context: Context, names: str) -> None:
	assert _line(context, 0) == "|".join(re.findall(r"« ([^»]+) »", names))


@then(parsers.parse("la priorité de secours se nomme « {name} »"))
def fallback_name(context: Context, name: str) -> None:
	assert _line(context, 1) == name


@then(parsers.parse("le fondu qui commence au silence détecté se dit « {label} »"))
def fade_label(context: Context, label: str) -> None:
	assert _line(context, 2) == label


@then(parsers.parse("10 secondes s'écrivent « {text} » dans un champ de durée"))
def field_text(context: Context, text: str) -> None:
	assert _line(context, 3) == text


@then(parsers.parse("40 secondes s'écrivent « {text} » sur une frise"))
def timeline_text(context: Context, text: str) -> None:
	assert _line(context, 4) == text


@then(parsers.parse("44100 Hz s'écrivent « {text} » dans la pré-écoute"))
def frequency_text(context: Context, text: str) -> None:
	assert _line(context, 5) == text


@then(parsers.parse("les canaux du VU-mètre se nomment « {names} »"))
def channel_names(context: Context, names: str) -> None:
	assert _line(context, 6) == names


@when(
	parsers.parse("je demande l'aide et la documentation que MachinCast ouvre dans une session « {variables} »"),
	target_fixture="context",
)
def opened_documentation(variables: str) -> Context:
	"""https://github.com/dascritch/machincast/issues/769 : chaque valeur sur sa ligne, dans l'ordre des étapes ; le
	plugin push par son répertoire source."""
	program = (
		"from machincast.interface import tab_help, version\n"
		"from machincast.webserver import pages\n"
		"from machincast_push.texts import t\n"
		"print(version.DOCUMENTATION)\n"
		"print(tab_help.address('list:bank', 'https://exemple/blob/main/' + version.DOCUMENTATION).split('/main/')[1])\n"
		"print(tab_help.read('on_air')[0].text)\n"
		"print(pages.SPECIFICATION)\n"
		"print(t('Mark the reruns: “(rerun of 02/12/2026)” in the models'))\n"
	)
	environment = _session(variables) | {"PYTHONPATH": str(ROOT / "plugins" / "push" / "src")}
	process = subprocess.run(
		[sys.executable, "-c", program], capture_output=True, text=True, timeout=60, env=environment, cwd=ROOT
	)
	return Context(process=process)


@then(parsers.parse("le guide de l'antenne est « {path} »"))
def guide_path(context: Context, path: str) -> None:
	assert _line(context, 0) == path


@then(parsers.parse("la page d'aide de la liste des banques est « {path} »"))
def help_path(context: Context, path: str) -> None:
	assert _line(context, 1) == path


@then(parsers.parse("l'aide contextuelle de l'heure dit « {text} »"))
def help_entry(context: Context, text: str) -> None:
	assert _line(context, 2) == text


@then(parsers.parse("la spécification de l'intranet est « {path} »"))
def specification_path(context: Context, path: str) -> None:
	assert _line(context, 3) == path


@then(parsers.parse("la case des rediffusions du plugin push se nomme « {label} »"))
def reruns_label(context: Context, label: str) -> None:
	assert _line(context, 4) == label


@then(parsers.re("l'indexeur et la liste des sonores les nomment (?P<names>.+)"))
def named_states(context: Context, names: str) -> None:
	assert context.process is not None
	expected = "|".join(re.findall(r"« ([^»]+) »", names))
	assert context.process.stdout.splitlines() == [expected, expected], (context.process.stdout, context.process.stderr)


@then(parsers.parse("leur titre est « {title} »"))
def preferences_title(context: Context, title: str) -> None:
	assert context.process is not None
	assert context.process.stdout.strip() == title, (context.process.stdout, context.process.stderr)


@then(parsers.re("le message « (?P<message>.*) » du log s'affiche « (?P<shown>.*) »"))
def logged_message(message: str, shown: str) -> None:
	assert i18n.current() == "fr"
	assert i18n.logged(message) == shown


@when("je vérifie les catalogues de traduction", target_fixture="context")
def check_catalogues() -> Context:
	process = subprocess.run(
		[sys.executable, "-m", "machincast.catalog", "--check"], capture_output=True, text=True, timeout=120
	)
	return Context(process=process)


PLURALS = {"au singulier": None, "au pluriel": "{count} sounds"}
"""Le pluriel du message « {count} sound », selon la forme qu'il a dans le code."""
TRANSLATED = {
	"au singulier": 'msgid "{count} sound"\nmsgstr "{count} sonore"\n',
	"au pluriel": (
		'msgid "{count} sound"\nmsgid_plural "{count} sounds"\n'
		'msgstr[0] "{count} sonore"\nmsgstr[1] "{count} sonores"\n'
	),
}


@given(parsers.re(r"un catalogue français où « {count} sound » est traduit (?P<form>au \w+)"))
def translated_message(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, form: str) -> None:
	(tmp_path / "fr.po").write_text(TRANSLATED[form], encoding="utf-8")
	monkeypatch.setattr(i18n, "catalog_file", lambda code: tmp_path / f"{code}.po")
	monkeypatch.setattr(catalog, "scripts", list)


@when(
	parsers.re(r"l'outil met à jour ce catalogue, le message étant (?P<form>au \w+) dans le code"),
	target_fixture="said",
)
def update_catalogue(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], form: str) -> str:
	message = catalog.Message("{count} sound", PLURALS[form])
	monkeypatch.setattr(catalog, "extract", lambda: {message.key: message})
	assert catalog.main([]) == 0
	return "".join(capsys.readouterr())


@then(parsers.parse("l'outil compte {count:d} message non traduit"))
def counted_untranslated(said: str, count: int) -> None:
	assert f"1 messages, {count} untranslated" in said


@then("la vérification réussit")
def check_succeeds(context: Context) -> None:
	assert context.process is not None
	assert context.process.returncode == 0, context.process.stderr


@then("chaque traduction garde les champs de son message")
def same_fields() -> None:
	"""Une traduction qui perdrait, ajouterait ou renommerait un champ {nom} ferait échouer son str.format. Le singulier
	peut se passer du nombre que donne le pluriel : chaque forme garde les champs de la sienne."""
	fields = re.compile(r"(?<!\{)\{([A-Za-z_]\w*)")
	messages = catalog.extract()

	def same_code(code) -> None:
		if code == i18n.SOURCE:
			return
		translations = i18n.read_catalog(i18n.catalog_file(code).read_text(encoding="utf-8"))
		for key, message in messages.items():
			translated = translations[key]
			if isinstance(translated, tuple):
				forms = translated
			else:
				forms = (translated,)
			sources = itertools.chain([message.msgid], itertools.repeat(str(message.plural)))
			for source, form in zip(sources, forms, strict=False):
				assert set(fields.findall(form)) == set(fields.findall(source)), (code, source, form)

	for code in i18n.LANGUAGES:
		same_code(code)


@when(parsers.re("(?P<executable>Machin_\\w+) se lance avec la clé service.language à « (?P<language>[^»]+) »"))
def service_launched(context: Context, executable: str, language: str) -> None:
	"""Le relancement est celui qu'on observe : le processus des scénarios n'est jamais remplacé."""
	context.relaunches = []

	def record(program: str, arguments: object, environment: dict[str, str]) -> None:
		context.relaunches.append((program, arguments, environment))

	service_language.relaunch(
		executable,
		language,
		environment=context.variables,
		arguments=["python", "-m", "machincast.player"],
		execute=record,
	)


@then(parsers.parse("il se relance avec LANGUAGE={code}"))
def relaunched(context: Context, code: str) -> None:
	assert len(context.relaunches) == 1, context.relaunches
	program, arguments, environment = context.relaunches[0]
	assert (program, list(arguments)) == ("python", ["python", "-m", "machincast.player"])
	assert environment["LANGUAGE"] == code


@then("il ne se relance pas")
def not_relaunched(context: Context) -> None:
	assert context.relaunches == []


@when(parsers.parse("je cherche les noms du message « {message} »"), target_fixture="names")
def searched_names(message: str) -> set[str]:
	return i18n.translations(message)


@then(parsers.parse("les noms trouvés sont « {english} » et « {french} »"))
def found_names(names: set[str], english: str, french: str) -> None:
	assert names == {english, french}


MENUS = ("&File", "&View", "&Tabs", "&Broadcast", "Pl&ugins", "&Maintenance", "&Help")
"""Les menus de Machin interface, tels que les messages les nomment, sans leur raccourci."""


@then("chaque entrée de menu que cite un message existe, sous le même nom, dans chaque langue")
def cited_entries() -> None:
	messages = list(catalog.extract())
	cited, unknown = [], []
	for code in i18n.LANGUAGES:
		texts = [i18n.load(code).gettext(message) for message in messages]
		labels = {text.replace("&", "") for text in texts}
		menus = [i18n.load(code).gettext(menu).replace("&", "") for menu in MENUS]
		pattern = re.compile(rf"\b(?:{'|'.join(menus)}) → (?P<entry>[^…,.;:)\n]+…?)")
		for text in texts:
			for entry in pattern.findall(text):
				cited.append((code, entry))
				if entry not in labels:
					unknown.append((code, entry, text))
	assert len({code for code, _ in cited}) == len(i18n.LANGUAGES), cited
	assert unknown == []

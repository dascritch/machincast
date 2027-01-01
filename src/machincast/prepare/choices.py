"""Ce que l'installateur a choisi, et son écriture dans machincast.toml (https://github.com/dascritch/machincast/issues/372)."""

from dataclasses import dataclass
from pathlib import Path

import tomlkit

from machincast import created_files
from machincast.i18n import _
from machincast.prepare.scenarios import ALERTS, PUSH, STATION_BANK, STATION_ID, TIMELY_STATION_ID, Scenario


@dataclass(frozen=True)
class Choices:
	"""La langue des services, le nom de la radio, le scénario d'usage, et le répertoire de chacune des banques que le
	scénario crée, dans l'ordre de ses banques qui en demandent un, et les options cochées."""

	language: str
	radio_name: str
	scenario: Scenario
	directories: tuple[str, ...] = ()
	options: tuple[str, ...] = ()
	feeds: tuple[str, ...] = ()
	"""L'adresse de chacun des feeds du scénario, dans l'ordre de ses événements."""
	extra_plugins: tuple[str, ...] = ()
	"""Les plugins que l'installateur active en plus de ceux du scénario."""
	output: str | None = None
	on_air: str | None = None
	preview: str | None = None
	"""Le type de sortie audio, et les cartes son de l'antenne et de la pré-écoute ; None : le fichier reste tel quel."""


def _table(document: tomlkit.TOMLDocument, name: str) -> tomlkit.items.Table:
	if name not in document:
		document.add(name, tomlkit.table())
	section = document[name]
	assert isinstance(section, tomlkit.items.Table)
	return section


def alerting(choices: Choices) -> list[str]:
	"""Les plugins qui préviennent d'un incident : Push, et celui de chaque canal coché ; aucun sans canal."""
	channels = [name for name in ALERTS if name in choices.options]
	if channels == []:
		return []
	return [PUSH, *channels]


def selected(choices: Choices) -> list[str]:
	"""Les plugins du scénario, le station ID régulier seulement si l'installateur l'a voulu quand le scénario le
	demande, ceux qui préviennent d'un incident, puis ceux que l'installateur ajoute."""
	asked = STATION_ID in choices.scenario.options
	chosen = [
		name
		for name in choices.scenario.plugins
		if (name != TIMELY_STATION_ID) or (not asked) or (STATION_ID in choices.options)
	]
	return [*chosen, *alerting(choices), *choices.extra_plugins]


def write(path: Path, choices: Choices, enabled: tuple[str, ...]) -> None:
	"""service.language, metadata.public_text, et plugins.enabled : ceux déjà activés, puis ceux que le scénario
	présélectionne ; audio.output, audio.device et audio.preview, s'ils sont choisis ; avec le station ID régulier, la banque de ses identifiants, [plugins.timely_station_id] ;
	avec un canal où prévenir d'un incident, [plugins.push] alerts ; le
	reste du fichier reste tel quel, commentaires compris."""
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	_table(document, "service")["language"] = choices.language
	_table(document, "metadata")["public_text"] = choices.radio_name
	names = tomlkit.array()
	plugin_names = selected(choices)
	names.extend([*enabled, *[name for name in plugin_names if name not in enabled]])
	plugins = _table(document, "plugins")
	plugins["enabled"] = names
	if TIMELY_STATION_ID in plugin_names:
		section = tomlkit.table()
		section["bank"] = _(STATION_BANK)
		plugins[TIMELY_STATION_ID] = section
	if alerting(choices) != []:
		# Push demande alors les adresses au lancement de l'interface (machincast_push.alerts.awaited).
		_table(document, "plugins").setdefault(PUSH, tomlkit.table())["alerts"] = True
	audio = _table(document, "audio")
	for key, value in (("output", choices.output), ("device", choices.on_air), ("preview", choices.preview)):
		if value is not None:
			audio[key] = value
	created_files.write_text(path, tomlkit.dumps(document))

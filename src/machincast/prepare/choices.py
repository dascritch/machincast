"""Ce que l'installateur a choisi, et son écriture dans machincast.toml (https://github.com/dascritch/machincast/issues/372)."""

from dataclasses import dataclass
from pathlib import Path

import tomlkit

from machincast import created_files
from machincast.i18n import _
from machincast.prepare.scenarios import STATION_BANK, STATION_ID, TIMELY_STATION_ID, Scenario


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


def _table(document: tomlkit.TOMLDocument, name: str) -> tomlkit.items.Table:
	if name not in document:
		document.add(name, tomlkit.table())
	section = document[name]
	assert isinstance(section, tomlkit.items.Table)
	return section


def selected(choices: Choices) -> list[str]:
	"""Les plugins du scénario ; le station ID régulier seulement si l'installateur l'a voulu, quand le scénario le
	demande."""
	asked = STATION_ID in choices.scenario.options
	return [
		name
		for name in choices.scenario.plugins
		if (name != TIMELY_STATION_ID) or (not asked) or (STATION_ID in choices.options)
	]


def write(path: Path, choices: Choices, enabled: tuple[str, ...]) -> None:
	"""service.language, metadata.public_text, et plugins.enabled : ceux déjà activés, puis ceux que le scénario
	présélectionne ; avec le station ID régulier, la banque de ses identifiants, [plugins.timely_station_id] ; le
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
	created_files.write_text(path, tomlkit.dumps(document))

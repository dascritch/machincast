"""Ce que l'installateur a choisi, et son écriture dans machincast.toml (https://github.com/dascritch/machincast/issues/372)."""

from dataclasses import dataclass
from pathlib import Path

import tomlkit

from machincast import created_files
from machincast.prepare.scenarios import Scenario


@dataclass(frozen=True)
class Choices:
	"""La langue des services, le nom de la radio, le scénario d'usage, et le répertoire de chacune des banques que le
	scénario crée, dans l'ordre de ses banques."""

	language: str
	radio_name: str
	scenario: Scenario
	directories: tuple[str, ...] = ()


def _table(document: tomlkit.TOMLDocument, name: str) -> tomlkit.items.Table:
	if name not in document:
		document.add(name, tomlkit.table())
	section = document[name]
	assert isinstance(section, tomlkit.items.Table)
	return section


def write(path: Path, choices: Choices, enabled: tuple[str, ...]) -> None:
	"""service.language, metadata.public_text, et plugins.enabled : ceux déjà activés, puis ceux que le scénario
	présélectionne ; le reste du fichier reste tel quel, commentaires compris."""
	document = tomlkit.parse(path.read_text(encoding="utf-8"))
	_table(document, "service")["language"] = choices.language
	_table(document, "metadata")["public_text"] = choices.radio_name
	names = tomlkit.array()
	names.extend([*enabled, *[name for name in choices.scenario.plugins if name not in enabled]])
	_table(document, "plugins")["enabled"] = names
	created_files.write_text(path, tomlkit.dumps(document))

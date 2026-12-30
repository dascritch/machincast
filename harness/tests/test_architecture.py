"""Les règles d'architecture, sur du code fictif (https://github.com/dascritch/machincast/issues/1160)."""

from pathlib import Path

import pytest
from harness import architecture
from harness.source_code import Source

SCREEN = "src/machincast/interface/ecran.py"
ADAPTER = "src/machincast/player/airplay_postgres.py"
ENTRY = "src/machincast/player/__main__.py"
CONTRACT = "src/machincast/plugins/on_air.py"
PLUGIN = "plugins/essai/src/machincast_essai/section.py"
FIRST = "src/machincast/player/first.py"
SECOND = "src/machincast/player/second.py"
THIRD = "src/machincast/player/third.py"
PANEL = "plugins/essai/src/machincast_essai/panel.py"
TRANSPORT = "plugins/essai/src/machincast_essai/transport.py"


def gaps(key: str, path: str, text: str) -> list[int]:
	"""Les lignes des écarts de cette règle, dans un fichier fictif."""
	(rule,) = [rule for rule in architecture.RULES if rule.key == key]
	return [gap.line for gap in rule.gaps([Source.from_text(path, text)])]


@pytest.mark.parametrize(
	("key", "path", "text", "lines"),
	[
		("base", SCREEN, "import re\nimport psycopg\nfrom psycopg.rows import TupleRow\n", [2]),
		("base", SCREEN, "from machincast.interface.queries import events\n", [1]),
		("base", SCREEN, "from machincast.database import open_connection\n", [1]),
		("base", PLUGIN, "import psycopg\n", [1]),
		("base", ADAPTER, "import psycopg\n", []),
		("base", ENTRY, "import psycopg\n", []),
		("base", SCREEN, "from machincast.shared import grid_repository\n", []),
		("connexion", SCREEN, "def lire(connection, jour):\n\tpass\n", [1]),
		("connexion", SCREEN, "class E:\n\tdef __init__(self, *, connection):\n\t\tpass\n", [2]),
		("connexion", ADAPTER, "def lire(connection):\n\tpass\n", []),
		("connexion", SCREEN, "def lire(depot):\n\tpass\n", []),
		("connexion-optionnelle", SCREEN, "if connection is None:\n\tpass\n", [1]),
		("connexion-optionnelle", SCREEN, "assert self.connection is not None\n", [1]),
		("connexion-optionnelle", SCREEN, "if clock is None:\n\tpass\n", []),
		("lignes-brutes", ADAPTER, "def lire(connection) -> list[TupleRow]:\n\tpass\n", [1]),
		("lignes-brutes", ADAPTER, "def lire(connection) -> list[User]:\n\tpass\n", []),
		("lignes-brutes", SCREEN, "def lire() -> TupleRow:\n\tpass\n", []),
		("registre-global", SCREEN, "points = plugins.active().points\n", [1]),
		("registre-global", ENTRY, "points = plugins.active().points\n", []),
		("registre-du-lecteur", "src/machincast/player/rundown.py", "points = plugins.active().points\n", [1]),
		("registre-du-lecteur", SCREEN, "points = plugins.active().points\n", []),
		("nom-de-plugin", SCREEN, "if 'feed' in plugins.active().names():\n\tpass\n", [1]),
		("nom-de-plugin", SCREEN, "if 'feeds' in self.offered:\n\tpass\n", []),
		("qt", "src/machincast/shared/grille.py", "from PySide6.QtCore import QTimer\n", [1]),
		("qt", SCREEN, "from PySide6.QtCore import QTimer\n", []),
		("qt", PLUGIN, "from PySide6.QtCore import QTimer\n", []),
		("regle-metier", "plugins/essai/src/machincast_essai/rule.py", "from gi.repository import Gst\n", [1]),
		("regle-metier", "src/machincast/shared/grid_rules.py", "import datetime\n", []),
		("binaires", SCREEN, "from machincast.player import outputs\n", [1]),
		(
			"binaires",
			SCREEN,
			"from machincast.player import outputs\nfrom machincast.player.outputs import hides\n",
			[1],
		),
		("binaires", SCREEN, "import machincast\nfrom machincast.interface import card\n", []),
		("shared", "src/machincast/shared/grille.py", "from machincast.player import engine\n", [1]),
		("shared", "src/machincast/shared/grille.py", "from machincast.shared import grid\n", []),
		("charge", SCREEN, "points.collect('p', {'connection': connection})\n", [1]),
		("charge", SCREEN, "points.collect('p', {'parent': parent})\n", []),
		("contrat-fige", "src/machincast/plugins/cast.py", "@dataclass\nclass Sound:\n\tidentifier: int\n", [2]),
		(
			"contrat-fige",
			"src/machincast/plugins/cast.py",
			"@dataclass(frozen=True)\nclass Sound:\n\tplaying: contract.PlayingSound\n",
			[3],
		),
		("contrat-fige", CONTRACT, "@dataclass(frozen=True)\nclass A:\n\tsound: int\n\tbanks: Mapping[str, int]\n", []),
		("contrat-fige", CONTRACT, "@dataclass\nclass A:\n\tsound: int\n", [2]),
		("contrat-fige", CONTRACT, "@dataclass(frozen=True)\nclass A:\n\tbanks: dict[str, int]\n", [3]),
		("contrat-fige", CONTRACT, "@dataclass(frozen=True)\nclass A:\n\tlast_play: Callable[[int], int]\n", [3]),
		("contrat-fige", CONTRACT, "@dataclass(frozen=True)\nclass A:\n\tconnection: psycopg.Connection\n", [3]),
		("contrat-fige", SCREEN, "class A:\n\tbanks: dict[str, int]\n", []),
		("question-figee", "src/machincast/player/rundown.py", "points.collect(POINT, {'sound': 1})\n", [1]),
		("question-figee", "src/machincast/player/rundown.py", "points.collect(POINT, candidate)\n", []),
		("question-figee", SCREEN, "points.collect(POINT, {'sound': 1})\n", []),
	],
)
def test_a_rule_finds_its_gaps(key: str, path: str, text: str, lines: list[int]) -> None:
	assert gaps(key, path, text) == lines


@pytest.mark.parametrize(
	("port", "contracts"),
	[
		("src/machincast/player/sound_repository.py", "tests/contrat"),
		("plugins/essai/src/machincast_essai/sound_repository.py", "plugins/essai/tests/contrat"),
	],
)
def test_a_port_needs_its_adapter_and_its_contract(tmp_path: Path, port: str, contracts: str) -> None:
	source = Source.from_text(port, "")
	(tmp_path / port).parent.mkdir(parents=True)
	(tmp_path / contracts).mkdir(parents=True)
	assert [gap.text for gap in architecture.incomplete_ports(source, tmp_path)] == [
		"port sans adaptateur PostgreSQL",
		"port sans suite de contrat",
	]
	(tmp_path / port).with_name("sound_postgres.py").touch()
	(tmp_path / contracts / "test_sound_repository.py").touch()
	assert list(architecture.incomplete_ports(source, tmp_path)) == []


CYCLE = "cycle d'imports : machincast.player.first -> machincast.player.second -> machincast.player.first"
"""Le cycle fictif de deux modules, dans les exemples qui suivent."""


@pytest.mark.parametrize(
	("fictional", "expected"),
	[
		(
			[
				(FIRST, "from machincast.player.second import effort\n"),
				(SECOND, "from machincast.player.first import travail\n"),
			],
			[f"{FIRST}:1 : {CYCLE}"],
		),
		(
			[
				(FIRST, "from machincast.player import second\n"),
				(SECOND, "from machincast.player.first import travail\n"),
			],
			[f"{FIRST}:1 : {CYCLE}"],
		),
		(
			[(FIRST, "from .second import effort\n"), (SECOND, "from machincast.player.first import travail\n")],
			[f"{FIRST}:1 : {CYCLE}"],
		),
		(
			[
				(FIRST, "from machincast.player.second import effort\n"),
				(SECOND, "from machincast.player.third import suite\n"),
				(THIRD, "from machincast.player.first import travail\n"),
			],
			[
				f"{FIRST}:1 : cycle d'imports : machincast.player.first -> machincast.player.second"
				" -> machincast.player.third -> machincast.player.first"
			],
		),
		(
			[
				(FIRST, "from machincast.player.second import effort\n"),
				(
					SECOND,
					"from machincast.player.first import travail\nfrom machincast.player.third import suite\n",
				),
				(THIRD, "from machincast.player.second import suite\n"),
			],
			[
				f"{FIRST}:1 : {CYCLE}",
				f"{SECOND}:2 : cycle d'imports : machincast.player.second -> machincast.player.third"
				" -> machincast.player.second",
			],
		),
		(
			[
				(PANEL, "from machincast_essai.transport import Depot\n"),
				(TRANSPORT, "from machincast_essai.panel import Panneau\n"),
			],
			[
				f"{PANEL}:1 : cycle d'imports : machincast_essai.panel -> machincast_essai.transport -> machincast_essai.panel"
			],
		),
		(
			[(FIRST, "from machincast.player.second import effort\n"), (SECOND, "import os\n")],
			[],
		),
		(
			[
				(FIRST, "import os\nfrom machincast.player.absent import rien\n"),
				(SECOND, "from machincast.player.first import travail\n"),
			],
			[],
		),
		(
			[
				(FIRST, "from machincast.player.second import effort\n"),
				(
					SECOND,
					"from typing import TYPE_CHECKING\n\nif TYPE_CHECKING:\n\tfrom machincast.player.first import travail\n",
				),
			],
			[],
		),
		(
			[
				(FIRST, "from machincast.player.second import effort\n"),
				(SECOND, "def preparer():\n\tfrom machincast.player.first import travail\n\treturn travail\n"),
			],
			[],
		),
	],
)
def test_cyclic_dependencies(fictional: list[tuple[str, str]], expected: list[str]) -> None:
	sources = [Source.from_text(path, text) for path, text in fictional]
	assert [str(gap) for gap in architecture.cyclic_dependencies(sources)] == expected


def test_the_cycles_rule_is_blocking() -> None:
	(rule,) = [rule for rule in architecture.RULES if rule.key == "cycles"]
	sources = [
		Source.from_text(FIRST, "from machincast.player.second import effort\n"),
		Source.from_text(SECOND, "from machincast.player.first import travail\n"),
	]
	assert rule.blocking
	assert [str(gap) for gap in rule.gaps(sources)] == [f"{FIRST}:1 : {CYCLE}"]


def test_the_command_lists_the_gaps_and_fails_only_on_a_blocking_rule(
	capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
	faulty = (Source.from_text(SCREEN, "import psycopg\n"),)
	monkeypatch.setattr(architecture, "sources", lambda: faulty)
	assert architecture.main(["--rule", "base"]) == 0
	assert "src/machincast/interface/ecran.py:1 : importe psycopg" in capsys.readouterr().out
	faulty = (Source.from_text("src/machincast/shared/a.py", "from machincast.player import engine\n"),)
	assert architecture.main(["--rule", "shared", "--summary"]) == 1
	assert capsys.readouterr().out.count("src/machincast/shared/a.py:1 : ") == 1

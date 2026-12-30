"""La référence des écarts d'architecture, sur du code fictif (https://github.com/dascritch/machincast/issues/906)."""

from pathlib import Path

import pytest
from harness import architecture, baseline
from harness.source_code import Gap, Source

CARD = "src/machincast/interface/fiche.py"
LISTS = "src/machincast/interface/listes.py"
ADAPTER = "src/machincast/interface/fiche_postgres.py"
ENTRY = "src/machincast/interface/__main__.py"
READS = "def lire(connection):\n\tpass\n"
WRITES = "def ecrire(connection):\n\tpass\n"


def gaps(**texts: str) -> list[Gap]:
	"""Les fonctions à paramètre « connection » de ces fichiers fictifs."""
	paths = {"card": CARD, "lists": LISTS, "adapter": ADAPTER, "entry": ENTRY}
	(rule,) = [rule for rule in architecture.RULES if rule.key == "connexion"]
	return rule.gaps([Source.from_text(paths[name], text) for name, text in texts.items()])


@pytest.mark.parametrize(
	("texts", "known", "refused"),
	[
		pytest.param({"card": READS}, {CARD: 1}, [], id="autant"),
		pytest.param({"card": READS}, {CARD: 2}, [], id="moins"),
		pytest.param({"card": READS + WRITES}, {CARD: 1}, [f"{CARD}:1", f"{CARD}:3"], id="un de plus"),
		pytest.param({"card": READS, "lists": WRITES}, {CARD: 1}, [f"{LISTS}:1"], id="un nouveau fichier"),
		pytest.param({"lists": READS}, {CARD: 1}, [], id="un code déplacé"),
		pytest.param({"card": READS, "adapter": WRITES}, {CARD: 1}, [], id="un adaptateur"),
		pytest.param({"card": READS, "entry": WRITES}, {CARD: 1}, [], id="un point d'entrée"),
		pytest.param({"card": READS}, {}, [f"{CARD}:1"], id="une règle suivie partout"),
	],
)
def test_only_more_gaps_than_the_baseline_are_refused(
	texts: dict[str, str], known: dict[str, int], refused: list[str]
) -> None:
	(rule,) = [rule for rule in architecture.RULES if rule.key == "connexion"]
	found = gaps(**texts)
	assert (baseline.difference(found, known) > 0) is (refused != [])
	said = architecture.comparison(rule, found, known)
	assert [line.split(" ")[0] for line in said.split("\n\t")[1:]] == refused


@pytest.fixture
def played(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
	"""La commande lit une fiche fictive, sans suivre les imports du dépôt, et une référence à part."""
	file = tmp_path / "reference.json"
	monkeypatch.setattr(baseline, "FILE", file)
	monkeypatch.setattr(architecture, "EVERY_RULE", architecture.RULES)
	monkeypatch.setattr(architecture, "sources", lambda: (Source.from_text(CARD, READS),))
	return file


def test_the_command_names_the_file_the_line_and_the_rule_it_refuses(
	played: Path, capsys: pytest.CaptureFixture[str]
) -> None:
	baseline.write({"connexion": {}})
	assert architecture.main(["--rule", "connexion", "--summary"]) == 1
	said = capsys.readouterr().out
	assert "règle 2, le code métier reçoit un port, jamais une connexion : 1 de plus que la référence" in said
	assert "Écarts de plus que la référence : 1\n" in said
	assert f"{CARD}:1 : lire() prend une connexion" in said


def test_the_command_offers_a_lower_baseline(played: Path, capsys: pytest.CaptureFixture[str]) -> None:
	baseline.write({"connexion": {CARD: 2}})
	assert architecture.main(["--rule", "connexion"]) == 0
	assert f"1 de moins que la référence, à baisser par {baseline.UPDATE}" in capsys.readouterr().out


def test_the_command_writes_the_baseline(played: Path, capsys: pytest.CaptureFixture[str]) -> None:
	assert architecture.main(["--update-baseline"]) == 0
	written = baseline.read()
	assert written["connexion"] == {CARD: 1}
	assert architecture.main(["--rule", "connexion"]) == 0
	assert baseline.UPDATE not in capsys.readouterr().out


def test_a_rule_followed_everywhere_has_no_baseline() -> None:
	"""Un premier écart y est toujours refusé."""
	assert sorted(baseline.read()) == sorted(rule.key for rule in architecture.EVERY_RULE if not rule.blocking)

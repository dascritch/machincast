"""Les contrats des échanges avec Machin player et avec Machin cast, et le code qui en est généré."""

import re
from pathlib import Path

import pytest
from harness.player_contract import CONTRACTS, GENERATED, SOURCES, generate

DECLARED = re.compile(r"^\t+[\w. ]+ = \d+;$")


@pytest.mark.parametrize("name", GENERATED, ids=lambda name: str(name.name))
def test_le_code_genere_correspond_au_contrat(name: Path, tmp_path: Path) -> None:
	generate(tmp_path)

	assert (tmp_path / name).read_text() == (SOURCES / name).read_text(), (
		"un contrat a changé, ou son code a été modifié à la main : lancer « python -m harness.player_contract »"
	)


@pytest.mark.parametrize("contract", CONTRACTS, ids=lambda contract: str(contract.name))
def test_chaque_champ_et_chaque_valeur_a_son_commentaire(contract: Path) -> None:
	lines = (SOURCES / contract).read_text().splitlines()
	declared = [number for number, line in enumerate(lines) if DECLARED.match(line)]
	uncommented = [lines[number].strip() for number in declared if not lines[number - 1].strip().startswith("//")]

	assert declared != []
	assert uncommented == []

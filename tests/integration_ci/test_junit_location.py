"""Emplacement d'un scénario pytest-bdd dans le rapport JUnit (https://github.com/dascritch/machincast/issues/846).

pytest-bdd génère la fonction de test dans sa propre bibliothèque : sans correction, le rapport désigne
pytest_bdd/scenario.py au lieu du fichier .feature du scénario.
"""

from dataclasses import dataclass
from pathlib import Path

from tests.junit_location import feature_location

RACINE = Path("/depot")


@dataclass
class SampleFeature:
	filename: str


@dataclass
class SampleScenario:
	feature: SampleFeature
	line_number: int


def sample_scenario_function() -> None:
	"""Fonction de test d'un scénario, comme pytest-bdd la génère."""


def sample_plain_function() -> None:
	"""Fonction de test ordinaire, sans scénario."""


def test_un_scenario_designe_son_fichier_feature_et_la_ligne_de_son_titre() -> None:
	registre = {sample_scenario_function: SampleScenario(SampleFeature("/depot/tests/features/references.feature"), 12)}

	emplacement = feature_location(sample_scenario_function, registre, RACINE)

	assert emplacement == ("tests/features/references.feature", 12)


def test_un_test_sans_scenario_garde_son_emplacement() -> None:
	registre = {sample_scenario_function: SampleScenario(SampleFeature("/depot/tests/features/references.feature"), 12)}

	assert feature_location(sample_plain_function, registre, RACINE) is None


def test_un_fichier_feature_hors_du_depot_garde_son_chemin_absolu() -> None:
	registre = {sample_scenario_function: SampleScenario(SampleFeature("/ailleurs/x.feature"), 3)}

	assert feature_location(sample_scenario_function, registre, RACINE) == ("/ailleurs/x.feature", 3)


def test_le_conftest_corrige_lemplacement_des_scenarios() -> None:
	conftest = (Path(__file__).resolve().parents[1] / "conftest.py").read_text(encoding="utf-8")
	assert "def pytest_collection_modifyitems(" in conftest
	assert "feature_location(" in conftest
	assert "scenario_wrapper_template_registry" in conftest

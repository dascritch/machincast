"""Emplacement d'un scénario pytest-bdd dans le rapport JUnit (https://github.com/dascritch/machincast/issues/846).

pytest-bdd génère la fonction de test d'un scénario dans sa propre bibliothèque : pytest la situe alors dans
pytest_bdd/scenario.py. Le rapport JUnit de la CI, au format xunit1, reprend cet emplacement pour l'attribut file et
l'attribut line de chaque test. Ce module donne à la place le fichier .feature du scénario et la ligne de son titre.
Il n'importe ni pytest-bdd ni le reste des tests : le registre des scénarios lui est passé par tests/conftest.py.
"""

from collections.abc import Mapping
from pathlib import Path
from typing import Protocol


class _Feature(Protocol):
	filename: str


class _Scenario(Protocol):
	feature: _Feature
	line_number: int


def feature_location(
	function: object,
	registry: Mapping[object, _Scenario],
	rootpath: Path,
) -> tuple[str, int] | None:
	"""Chemin du fichier .feature, relatif au dépôt, et ligne du titre du scénario ; None pour un test ordinaire.

	La ligne est celle du titre, comptée depuis 1 : l'annotation de la CI se pose sur elle.
	"""
	scenario = registry.get(function)
	if scenario is None:
		return None
	chemin = Path(scenario.feature.filename)
	texte = str(chemin)
	if chemin.is_relative_to(rootpath):
		texte = str(chemin.relative_to(rootpath))
	return (texte, scenario.line_number)

"""Cohésion d'une classe : TCC et LCOM*.

Les deux partent de la même observation : quelles méthodes d'instance touchent quels attributs de `self`.
Une classe cohésive a des méthodes qui travaillent sur les mêmes données.
"""

import ast
from itertools import combinations

from harness.metrics.classes import attributes_by_method


def tcc(cls: ast.ClassDef) -> float | None:
	"""Tight Class Cohesion : part des paires de méthodes qui partagent au moins un attribut (de 0 à 1, 1 est le mieux).

	Indéfinie (None) sous deux méthodes, ou quand aucune méthode ne touche d'attribut : un port (`Protocol`) ou une
	classe sans état n'a pas de données à partager, et 0 la classerait à tort parmi les moins cohésives.
	"""
	methods = attributes_by_method(cls)
	pairs = list(combinations(methods, 2))
	if not pairs:
		return None
	shared: set[str] = set()
	for attributes in methods:
		shared.update(attributes)
	if not shared:
		return None
	connected = 0
	for first, second in pairs:
		if first & second:
			connected += 1
	return connected / len(pairs)


def lcom(cls: ast.ClassDef) -> float | None:
	"""LCOM* (Henderson-Sellers), de 0 à 1 : 0 quand toutes les méthodes touchent tous les attributs, 1 quand chaque
	attribut n'est touché que par une méthode (la classe est plusieurs classes collées ensemble).

	Seuls comptent les attributs touchés par au moins une méthode d'instance. Indéfinie (None) sous deux méthodes ou
	sans attribut.
	"""
	methods = attributes_by_method(cls)
	attributes: set[str] = set()
	for touched in methods:
		attributes.update(touched)
	if (len(methods) < 2) or (not attributes):
		return None
	touches = 0
	for attribute in attributes:
		for touched in methods:
			if attribute in touched:
				touches += 1
	average_methods_per_attribute = touches / len(attributes)
	return max(0.0, (average_methods_per_attribute - len(methods)) / (1 - len(methods)))

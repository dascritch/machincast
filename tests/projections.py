"""Les projections d'une requête SQL (https://github.com/dascritch/machincast/issues/1176,
doc/fr/regles/base-de-donnees.md, Projections).

Une requête liste ses colonnes : la projection « * » sur une table, une vue, une relation dérivée ou un alias
(`elements.*`) ferait entrer une colonne ajoutée par une migration dans la réponse sans décision. `count(*)` reste
une fonction, pas une projection.
"""

import re
from pathlib import Path

from tests.joins import _strings

STAR_AT_START = re.compile(r"\bSELECT\s+(?:DISTINCT\s+)?\*")
"""`SELECT *`, en tête de liste de colonnes."""
STAR_ALIAS = re.compile(r"\bSELECT\b[^;]*?\b\w+\.\*(?=\s*(?:,|\bFROM\b))")
"""Un élément « alias.* » dans la liste de colonnes, jusqu'au premier `FROM`."""
STAR_LATER = re.compile(r"\bSELECT\b[^;]*?,\s*\*(?=\s*(?:,|\bFROM\b))")
"""Un élément « * » après une virgule dans la liste de colonnes."""


def star_projections(sql: str) -> list[str]:
	"""Les formes de projection « * » que contient ce texte."""
	found = []
	if (STAR_AT_START.search(sql)) or (STAR_LATER.search(sql)):
		found.append("*")
	if STAR_ALIAS.search(sql):
		found.append("alias.*")
	return found


def projections_of(path: Path) -> list[str]:
	"""Les projections « * » d'un fichier Python ou SQL, « ligne : forme »."""
	faults = []
	for line, text in _strings(path):
		for form in star_projections(text):
			faults.append(f"{line} : {form}")
	return faults

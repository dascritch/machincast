"""Chercher un texte en base sans tenir compte des majuscules ni des accents (machincast.interface.folding)
(https://github.com/dascritch/machincast/issues/780, https://github.com/dascritch/machincast/issues/1005)."""

import re

from machincast.interface.folding import without_accents

LATIN = (*range(0x20, 0x250), *range(0x1E00, 0x1F00))
"""Les caractères latins, accentués ou non, que la recherche en base sait reconnaître."""


def _variants() -> dict[str, str]:
	"""Pour chaque caractère sans accent ni majuscule, tous ceux que without_accents y ramène : « eEéÉèÈ… » pour « e »."""
	variants: dict[str, str] = {}
	for code in LATIN:
		plain = without_accents(chr(code))
		variants[plain] = variants.get(plain, "") + chr(code)
	return variants


VARIANTS = _variants()


def searched(text: str) -> str:
	"""L'expression régulière de PostgreSQL qui trouve ce texte n'importe où, comme without_accents : « [eEéÉ…][tT…] »
	pour « et ». La base compare ainsi le texte tel qu'elle le garde : le ramener à ses lettres sans accent, ligne par
	ligne, prenait l'essentiel de la recherche."""
	return "".join(f"[{re.escape(VARIANTS.get(letter, letter))}]" for letter in without_accents(text))

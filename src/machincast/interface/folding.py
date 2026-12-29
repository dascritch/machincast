"""Comparer des textes sans tenir compte des majuscules ni des accents
(https://github.com/dascritch/machincast/issues/780). La recherche en base s'en sert aussi
(machincast.interface.queries.folding)."""

import unicodedata


def without_accents(text: str) -> str:
	"""Le texte en minuscules, sans accents ni cédilles : « Été » donne « ete ». Un texte en ASCII n'en a aucun, et un
	filtre en parcourt des dizaines de milliers (https://github.com/dascritch/machincast/issues/780)."""
	lowered = text.casefold()
	if lowered.isascii():
		return lowered
	return "".join(letter for letter in unicodedata.normalize("NFKD", lowered) if not unicodedata.combining(letter))

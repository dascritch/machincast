"""Un texte en minuscules et sans accents, en SQL, pour les filtres et la recherche
(https://github.com/dascritch/machincast/issues/780)."""


def folded(expression: str, accented: str, plain: str) -> str:
	"""L'expression SQL en minuscules, ses lettres accentuées ramenées à leur lettre de base : accented et plain, des
	constantes du code, les donnent dans le même ordre. translate compare chaque caractère à toutes ces lettres : un
	texte en ASCII, qui n'en a aucune, s'en passe."""
	return (
		f"CASE WHEN octet_length({expression}) = char_length({expression}) THEN lower({expression})"
		f" ELSE lower(translate({expression}, '{accented}', '{plain}')) END"
	)

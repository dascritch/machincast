"""Les jointures implicites d'une requête SQL (https://github.com/dascritch/machincast/issues/780,
doc/fr/regles/base-de-donnees.md, Jointures, vues et index).

Une jointure s'écrit JOIN … ON, ou CROSS JOIN. NATURAL JOIN et JOIN … USING dépendent du nom des colonnes, et une virgule
entre deux tables de FROM perd sa condition dans WHERE. Les mots-clés se cherchent en majuscules, comme le code les
écrit. DELETE … USING, ALTER … USING et RAISE … USING, sans liste de colonnes entre parenthèses, ne sont pas en cause.
"""

import ast
import re
from pathlib import Path

IMPLICIT = {
	"NATURAL": re.compile(r"\bNATURAL\s[A-Z\s]*JOIN\b"),
	"USING": re.compile(r"\bUSING\s*\(\s*\w+(\s*,\s*\w+)*\s*\)"),
	"virgule": re.compile(r"\bFROM\s+[\w.]+(\s+(AS\s+)?\w+)?\s*,"),
}
REVOKED = re.compile(r"\bREVOKE\b[^;]*;")
"""Un droit retiré à plusieurs rôles se lit « FROM machincast_player, machincast_indexer »."""


def implicit_joins(sql: str) -> list[str]:
	"""Les formes de jointure implicite que contient ce texte."""
	return [form for form, pattern in IMPLICIT.items() if pattern.search(REVOKED.sub("", sql))]


def _text(node: ast.AST) -> str:
	"""Le texte d'une chaîne, x à la place de chaque valeur d'une f-string ; vide pour tout autre nœud."""
	if (isinstance(node, ast.Constant)) and (isinstance(node.value, str)):
		return node.value
	if isinstance(node, ast.JoinedStr):
		return "".join((_text(value)) or ("x") for value in node.values)
	return ""


def _strings(path: Path) -> list[tuple[int, str]]:
	"""Les chaînes d'un module, docstrings exceptées, avec leur ligne ; un fichier SQL en est une."""
	source = path.read_text(encoding="utf-8")
	if path.suffix == ".sql":
		return [(1, source)]
	tree = ast.parse(source)
	docstrings = {node.value for node in ast.walk(tree) if isinstance(node, ast.Expr)}
	found = []
	for node in ast.walk(tree):
		if node not in docstrings:
			found.append((getattr(node, "lineno", 0), _text(node)))
	return found


def joins_of(path: Path) -> list[str]:
	"""Les jointures implicites d'un fichier Python ou SQL, « ligne : forme »."""
	faults = []
	for line, text in _strings(path):
		for form in implicit_joins(text):
			faults.append(f"{line} : {form}")
	return faults

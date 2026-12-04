"""Le périmètre mesuré : le paquet `machincast`, hors écrans générés par pyside6-uic.

Les tests ne sont jamais mesurés : `harness.metrics.sources.collect` les écarte déjà.
"""

from pathlib import Path

PACKAGE = "machincast"

# Écrans compilés par pyside6-uic, jamais modifiés à la main (CONTRIBUTING.md) : leur mesure ne dit rien du code écrit.
EXCLUDED_DIRECTORIES = ("interface/ui",)

# Bibliothèques tierces que le code traverse : les compter couplées au projet noierait ses propres types sous Qt,
# psycopg ou GStreamer. Elles forment le socle, avec la bibliothèque standard.
FOUNDATION_MODULES = frozenset({"PySide6", "gi", "psycopg", "yoyo", "magic", "tomlkit"})


def excluded_paths(src_root: Path) -> list[Path]:
	"""Les dossiers écartés de la mesure, sous la racine des imports (`src`)."""
	paths = []
	for name in EXCLUDED_DIRECTORIES:
		paths.append(src_root / PACKAGE / name)
	return paths


def description() -> str:
	"""Le périmètre en une phrase, pour le pied du commentaire de PR."""
	names = []
	for name in EXCLUDED_DIRECTORIES:
		names.append(f"`{name}/`")
	return f"`{PACKAGE}/`, hors {', '.join(names)}"

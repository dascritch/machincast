"""Un tableau à exporter, et ce qu'un plugin en fait un fichier (https://github.com/dascritch/machincast/issues/391).

Le contrat du point « interface.table_formats » : des valeurs figées, sans Qt. Machin interface construit le tableau, le
plugin l'écrit dans son format.
"""

import csv
import io
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

POINT = "interface.table_formats"
"""Le point d'extension des formats de tableau (machincast.plugins.points.CORE)."""

SEPARATOR = ";"
"""Séparateur du CSV, comme ceux de la diffusion et de l'airplay."""

type Value = str | datetime | timedelta | None


@dataclass(frozen=True)
class Cell:
	value: Value
	"""Le texte de la cellule, sa date, avec son fuseau, ou sa durée ; None, une cellule vide."""
	colour: str | None = None
	"""La couleur que l'interface lui donne, « #rrggbb », comme celle d'une émission ; None, aucune."""


@dataclass(frozen=True)
class Table:
	name: str
	titles: tuple[str, ...]
	rows: tuple[tuple[Cell, ...], ...]

	def in_csv(self) -> str:
		output = io.StringIO()
		writer = csv.writer(output, delimiter=SEPARATOR, lineterminator="\n")
		writer.writerow(self.titles)
		for row in self.rows:
			writer.writerow([cell.value for cell in row])
		return output.getvalue()


@dataclass(frozen=True)
class TableFormat:
	"""Un format de fichier, que le sélecteur de fichier d'un export propose."""

	label: str
	"""« Tableur CSV »."""
	extension: str
	"""« .csv »."""
	write: Callable[[Table], bytes]
	"""Le contenu du fichier."""

	@property
	def filter(self) -> str:
		"""« Tableur CSV (*.csv) », comme le sélecteur de fichier le montre."""
		return f"{self.label} (*{self.extension})"

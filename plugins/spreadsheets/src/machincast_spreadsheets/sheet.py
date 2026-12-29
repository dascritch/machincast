"""Ce que les deux formats de tableur ont en commun (https://github.com/dascritch/machincast/issues/391) : le genre et la
couleur de chaque cellule, la largeur des colonnes, un texte sûr en XML, et l'archive ZIP."""

import io
import re
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from itertools import chain
from xml.sax.saxutils import escape

from machincast.plugins.tables import Cell, Table, Value

TEXT, DATE, DURATION = "text", "date", "duration"
REFUSED = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")
"""Ce que XML n'accepte pas, et qu'une étiquette ou un nom de fichier peut contenir."""
FORBIDDEN = re.compile(r"[\[\]:*?/\\]")
LONGEST_NAME = 31
"""Ce que LibreOffice et Excel refusent dans le nom d'une feuille, et ses caractères au plus dans Excel."""
NARROWEST, WIDEST = 8, 60
"""Caractères d'une colonne, au moins et au plus."""


@dataclass(frozen=True, order=True)
class Look:
	"""Un style de cellule du fichier."""

	kind: str
	colour: str = ""
	"""« #rrggbb », ou vide."""


def kind(value: Value) -> str:
	if isinstance(value, datetime):
		return DATE
	if isinstance(value, timedelta):
		return DURATION
	return TEXT


def look(cell: Cell) -> Look:
	return Look(kind(cell.value), (cell.colour) or (""))


def looks(table: Table) -> list[Look]:
	"""Les styles dont le tableau se sert, sans doublon, toujours dans le même ordre."""
	return sorted(set(map(look, chain.from_iterable(table.rows))))


def local(moment: datetime) -> datetime:
	"""L'heure du poste, à la seconde entamée, comme l'interface la montre : un tableur n'a pas de fuseau."""
	return moment.astimezone().replace(tzinfo=None, microsecond=0)


def shown(value: Value) -> str:
	"""Ce que montre la cellule : « 2026-10-16 20:00:00 », « 00:03:34 »."""
	if isinstance(value, datetime):
		return str(local(value))
	if isinstance(value, timedelta):
		minutes, seconds = divmod(round(value.total_seconds()), 60)
		return f"{minutes // 60:02d}:{minutes % 60:02d}:{seconds:02d}"
	return (value) or ("")


def safe(text: str) -> str:
	return escape(REFUSED.sub("\ufffd", text), {'"': "&quot;"})


def sheet_name(table: Table) -> str:
	"""Le nom de la feuille, sans ce que les tableurs refusent."""
	return safe(FORBIDDEN.sub("-", table.name)[:LONGEST_NAME])


def widths(table: Table) -> list[int]:
	"""La largeur de chaque colonne, en caractères : celle de son plus long texte, entre deux bornes."""
	longest = list(map(len, table.titles))
	for row in table.rows:
		lengths = [len(shown(cell.value)) for cell in row]
		longest = list(map(max, longest, lengths))
	return [min(max(length + 2, NARROWEST), WIDEST) for length in longest]


def archive(files: Mapping[str, str]) -> bytes:
	"""Les fichiers dans une archive ZIP, dans cet ordre ; le même tableau donne toujours le même fichier. « mimetype » n'est
	pas comprimé : un lecteur d'OpenDocument le lit au début du fichier."""
	content = io.BytesIO()
	with zipfile.ZipFile(content, "w") as zipped:
		for name, text in files.items():
			method = {"mimetype": zipfile.ZIP_STORED}.get(name, zipfile.ZIP_DEFLATED)
			zipped.writestr(zipfile.ZipInfo(name), text, method)
	return content.getvalue()

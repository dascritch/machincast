"""Scénarios des tableurs LibreOffice et Excel (https://github.com/dascritch/machincast/issues/391).

Chaque fichier se relit par son XML, sans le code du plugin : read_ods et read_xlsx rendent la même feuille, dont chaque
cellule est un texte, « date 2026-10-16 20:00:00 », « texte Direct, blanc sur #aa3366 ».
"""

import io
import re
import zipfile
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from types import SimpleNamespace
from typing import Any
from xml.etree import ElementTree
from xml.etree.ElementTree import Element

import machincast_spreadsheets
from machincast_spreadsheets import ods, xlsx
from pytest_bdd import parsers, scenarios, then, when
from tests.interface_steps import NAME

from conftest import PLUGIN
from machincast import plugins
from machincast.plugins.tables import POINT, Cell, Table, TableFormat

scenarios(str(PLUGIN / "tests" / "features" / "spreadsheets.feature"))

WRITERS: dict[str, Callable[[Table], bytes]] = {".ods": ods.write, ".xlsx": xlsx.write}
COLOURED = re.compile(r"(?P<text>.+) \((?P<colour>#[0-9a-f]{6})\)")
SYMBOLS = str.maketrans({"␣": " ", "⏎": "\n", "␇": "\x07"})
"""Ce qu'un tableau Gherkin ne sait pas écrire."""
INKS = {"#ffffff": "blanc", "#000000": "noir"}
DAY_ZERO = datetime(1899, 12, 30)  # celui d'Excel, sans fuseau
ODF = "{urn:oasis:names:tc:opendocument:xmlns:%s:1.0}"
OFFICE, TABLE, TEXT, STYLE, FO, CONFIG = (
	ODF % name for name in ("office", "table", "text", "style", "xsl-fo-compatible", "config")
)
MAIN = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


@dataclass
class Sheet:
	"""Une feuille relue."""

	name: str = ""
	titles: list[str] = field(default_factory=list)
	bold: bool = False
	frozen: bool = False
	rows: list[list[str]] = field(default_factory=list)


@dataclass
class Trial:
	files: list[bytes] = field(default_factory=list)
	sheet: Sheet = field(default_factory=Sheet)
	offered: list[str] = field(default_factory=list)


def _parts(content: bytes) -> dict[str, Element]:
	"""Les parties XML de l'archive, par leur nom."""
	found = {}
	with zipfile.ZipFile(io.BytesIO(content)) as zipped:
		for name in zipped.namelist():
			if name != "mimetype":
				found[name] = ElementTree.fromstring(zipped.read(name))
	return found


def _described(kind: str, text: str, ink: str | None, colour: str | None) -> str:
	if (kind == "") and (text == ""):
		return ""
	if colour is not None:
		text += f", {INKS[str(ink).lower()]} sur {colour.lower()}"
	return f"{kind} {text}"


def _duration(seconds: float) -> str:
	minutes, rest = divmod(round(seconds), 60)
	return f"{minutes // 60:02d}:{minutes % 60:02d}:{rest:02d}"


# ─── OpenDocument ──────────────────────────────────────────


def _collapsed(text: str | None) -> str:
	return re.sub(" +", " ", (text) or (""))


def _ods_text(cell: Element) -> str:
	"""Comme un lecteur d'OpenDocument : plusieurs espaces n'en font qu'une, et celles des bouts de ligne se perdent, sauf
	celles que <text:s/> compte."""
	lines = []
	for paragraph in cell.findall(f"{TEXT}p"):
		line = _collapsed(paragraph.text)
		for space in paragraph:
			assert space.tag == f"{TEXT}s"
			line += "\0" * int(space.get(f"{TEXT}c", "1")) + _collapsed(space.tail)
		lines.append(line.strip(" ").replace("\0", " "))
	return "\n".join(lines)


def _ods_value(cell: Element) -> tuple[str, str]:
	kind = cell.get(f"{OFFICE}value-type", "")
	if kind == "date":
		return "date", str(datetime.fromisoformat(cell.get(f"{OFFICE}date-value", "")))
	if kind == "time":
		found = re.fullmatch(r"PT(\d+)H(\d+)M(\d+)S", cell.get(f"{OFFICE}time-value", ""))
		assert found is not None
		hours, minutes, seconds = map(int, found.groups())
		return "durée", _duration(hours * 3600 + minutes * 60 + seconds)
	return {"string": "texte"}.get(kind, ""), _ods_text(cell)


def read_ods(content: bytes) -> Sheet:
	with zipfile.ZipFile(io.BytesIO(content)) as zipped:
		first = zipped.infolist()[0]
		assert (first.filename, first.compress_type) == ("mimetype", zipfile.ZIP_STORED)
		assert zipped.read("mimetype") == b"application/vnd.oasis.opendocument.spreadsheet"
	parts = _parts(content)
	styles = {style.get(f"{STYLE}name"): style for style in parts["content.xml"].iter(f"{STYLE}style")}

	def attribute(cell: Element, tag: str, name: str) -> str | None:
		properties = styles[cell.get(f"{TABLE}style-name")].find(f"{STYLE}{tag}-properties")
		if properties is None:
			return None
		return properties.get(f"{FO}{name}")

	def described(cell: Element) -> str:
		ink, colour = attribute(cell, "text", "color"), attribute(cell, "table-cell", "background-color")
		return _described(*_ods_value(cell), ink, colour)

	(table,) = parts["content.xml"].iter(f"{TABLE}table")
	(titles,) = table.findall(f"{TABLE}table-header-rows/{TABLE}table-row")
	split = {item.get(f"{CONFIG}name"): item.text for item in parts["settings.xml"].iter(f"{CONFIG}config-item")}
	return Sheet(
		str(table.get(f"{TABLE}name")),
		[_ods_text(cell) for cell in titles],
		all(attribute(cell, "text", "font-weight") == "bold" for cell in titles),
		(split["VerticalSplitMode"], split["VerticalSplitPosition"]) == ("2", "1"),
		[list(map(described, row)) for row in table.findall(f"{TABLE}table-row")],
	)


# ─── Office Open XML ───────────────────────────────────────


def _xlsx_value(cell: Element, format_: str) -> tuple[str, str]:
	if cell.get("t") == "inlineStr":
		return "texte", "".join(text.text or "" for text in cell.iter(f"{MAIN}t"))
	number = cell.find(f"{MAIN}v")
	if number is None:
		return "", ""
	days = timedelta(days=float(str(number.text)))
	if format_ == "[hh]:mm:ss":
		return "durée", _duration(days.total_seconds())
	assert format_ == "yyyy\\-mm\\-dd\\ hh:mm:ss"
	return "date", str((DAY_ZERO + days + timedelta(milliseconds=500)).replace(microsecond=0))


def read_xlsx(content: bytes) -> Sheet:
	parts = _parts(content)
	styles, sheet = parts["xl/styles.xml"], parts["xl/worksheets/sheet1.xml"]
	numbers = {found.get("numFmtId"): str(found.get("formatCode")) for found in styles.iter(f"{MAIN}numFmt")}
	fonts, fills = list(styles.iter(f"{MAIN}font")), list(styles.iter(f"{MAIN}fill"))
	formats = list(styles.findall(f"{MAIN}cellXfs/{MAIN}xf"))
	for counted in ("numFmts", "fonts", "fills", "borders", "cellStyleXfs", "cellXfs", "cellStyles"):
		(group,) = styles.findall(f"{MAIN}{counted}")
		assert group.get("count") == str(len(group)), counted

	def described(cell: Element) -> str:
		style = formats[int(cell.get("s", "0"))]
		ink = fonts[int(style.get("fontId", "0"))].find(f"{MAIN}color")
		colour = fills[int(style.get("fillId", "0"))].find(f"{MAIN}patternFill/{MAIN}fgColor")
		value = _xlsx_value(cell, numbers.get(style.get("numFmtId"), ""))
		assert ink is not None
		if colour is None:
			return _described(*value, None, None)
		return _described(*value, f"#{str(ink.get('rgb'))[2:]}", f"#{str(colour.get('rgb'))[2:]}")

	titles, *rows = sheet.iter(f"{MAIN}row")
	places = [cell.get("r") for cell in titles]
	assert places == [f"{chr(ord('A') + rank)}1" for rank in range(len(places))]
	(pane,) = sheet.iter(f"{MAIN}pane")
	(named,) = parts["xl/workbook.xml"].iter(f"{MAIN}sheet")
	return Sheet(
		str(named.get("name")),
		[_xlsx_value(cell, "")[1] for cell in titles],
		all(
			fonts[int(formats[int(cell.get("s", "0"))].get("fontId", "0"))].find(f"{MAIN}b") is not None
			for cell in titles
		),
		(pane.get("ySplit"), pane.get("state")) == ("1", "frozen"),
		[list(map(described, row)) for row in rows],
	)


READERS = {".ods": read_ods, ".xlsx": read_xlsx}


# ─── Étapes ────────────────────────────────────────────────


def _write(trial: Trial, format_: str, table: Table) -> None:
	trial.files.append(WRITERS[format_](table))
	trial.sheet = READERS[format_](trial.files[-1])


def _cell(title: str, text: str) -> Cell:
	if title == "Début":
		return Cell(datetime.fromisoformat(text).astimezone())
	if title == "Durée":
		hours, minutes, seconds = map(int, text.split(":"))
		return Cell(timedelta(hours=hours, minutes=minutes, seconds=seconds))
	coloured = COLOURED.fullmatch(text)
	if coloured is None:
		return Cell(text)
	return Cell(coloured["text"], coloured["colour"])


@when("Machin interface charge le plugin", target_fixture="trial")
def loaded() -> Trial:
	def subscribe(point: str, function: Any) -> None:
		plugins.active().points.subscribe("spreadsheets", point, function)

	machincast_spreadsheets.register(SimpleNamespace(on=subscribe))  # type: ignore[arg-type]
	found = Trial()
	for _plugin, answer in plugins.active().points.collect(POINT):
		assert isinstance(answer, TableFormat)
		found.offered.append(answer.filter)
	return found


@then(parsers.parse("il offre {formats}"))
def offers(trial: Trial, formats: str) -> None:
	assert trial.offered == NAME.findall(formats)


@when(parsers.parse("le plugin écrit en « {format_} » le tableau « {name} » :"), target_fixture="trial")
def write_table(format_: str, name: str, datatable: list[list[str]]) -> Trial:
	titles, *rows = datatable
	found = Trial()
	_write(found, format_, Table(name, tuple(titles), tuple(tuple(map(_cell, titles, row)) for row in rows)))
	return found


@when(parsers.parse("le plugin écrit en « {format_} » le texte « {text} »"), target_fixture="trial")
def write_text(format_: str, text: str) -> Trial:
	found = Trial()
	_write(found, format_, Table("essai", ("Texte",), ((Cell(text.translate(SYMBOLS)),),)))
	return found


@when(
	parsers.parse("le plugin écrit en « {format_} » une ligne de trois cellules, dont la deuxième est vide"),
	target_fixture="trial",
)
def write_with_empty(format_: str) -> Trial:
	found = Trial()
	_write(found, format_, Table("essai", ("1", "2", "3"), ((Cell("a"), Cell(None), Cell("c")),)))
	return found


@when(parsers.parse("le plugin écrit en « {format_} » le tableau vide « {name} »"), target_fixture="trial")
def write_empty(format_: str, name: str) -> Trial:
	found = Trial()
	_write(found, format_, Table(name, ("Titre",), ()))
	return found


@when(parsers.parse("le plugin écrit deux fois en « {format_} » le même tableau"), target_fixture="trial")
def write_twice(format_: str) -> Trial:
	found = Trial()
	table = Table(
		"essai", ("Titre", "Émission"), ((Cell("a"), Cell("b", "#aa3366")), (Cell("c"), Cell("d", "#ffee88")))
	)
	_write(found, format_, table)
	_write(found, format_, table)
	return found


@then(parsers.parse("la feuille s'appelle « {name} »"))
def sheet_name(trial: Trial, name: str) -> None:
	assert trial.sheet.name == name


@then(parsers.parse("ses titres {titles} sont en gras, et restent affichés"))
def titles(trial: Trial, titles: str) -> None:
	assert trial.sheet.titles == NAME.findall(titles)
	assert (trial.sheet.bold, trial.sheet.frozen) == (True, True)


@then("ses cellules sont :")
def cells(trial: Trial, datatable: list[list[str]]) -> None:
	assert trial.sheet.rows == datatable


@then(parsers.parse("la cellule relue est le texte « {text} »"))
def text_read(trial: Trial, text: str) -> None:
	assert trial.sheet.rows == [[f"texte {text.translate(SYMBOLS)}"]]


@then("la ligne relue est « a », vide, « c »")
def row_read(trial: Trial) -> None:
	assert trial.sheet.rows == [["texte a", "", "texte c"]]


@then("les deux fichiers sont identiques")
def identical(trial: Trial) -> None:
	first, second = trial.files
	assert first == second

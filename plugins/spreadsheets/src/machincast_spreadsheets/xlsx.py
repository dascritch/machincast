"""Un tableau en classeur Excel (.xlsx) (https://github.com/dascritch/machincast/issues/391) : Office Open XML,
https://ecma-international.org/publications-and-standards/standards/ecma-376/.

Les titres sont en gras, et restent affichés quand la feuille défile ; une date et une durée sont de vraies valeurs,
qu'Excel trie et additionne ; une cellule colorée a la couleur que l'interface lui donne.
"""

from datetime import datetime, timedelta

from machincast.plugins.tables import Cell, Table, Value
from machincast.shared.colours import BLACK, readable_text
from machincast_spreadsheets.sheet import (
	DATE,
	DURATION,
	Look,
	archive,
	local,
	look,
	looks,
	safe,
	sheet_name,
	shown,
	widths,
)

HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
OFFICE = "http://schemas.openxmlformats.org"
MAIN = f'xmlns="{OFFICE}/spreadsheetml/2006/main"'
RELATIONS = f"{OFFICE}/officeDocument/2006/relationships"
ORIGIN = datetime(1899, 12, 30)  # le jour zéro d'Excel, sans fuseau
DAY = timedelta(days=1)
TITLE = 1
"""Le rang du style des titres ; ceux des cellules le suivent."""
FORMATS = {DATE: 164, DURATION: 165}
"""Les numéros de nos formats de nombre : 164 est le premier qu'Excel laisse libre."""
LONGEST_TEXT = 32767
"""Les caractères d'une cellule, au plus : au-delà, Excel dit le fichier abîmé."""

TYPES = f"""{HEAD}<Types xmlns="{OFFICE}/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/xl/workbook.xml" \
ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
<Override PartName="/xl/worksheets/sheet1.xml" \
ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
<Override PartName="/xl/styles.xml" \
ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>
</Types>
"""


def _relations(targets: dict[str, str]) -> str:
	"""Les parties que celle-ci demande, chacune par son genre."""
	found = "".join(
		f'<Relationship Id="rId{rank}" Type="{RELATIONS}/{kind}" Target="{target}"/>'
		for rank, (kind, target) in enumerate(targets.items(), start=1)
	)
	return f'{HEAD}<Relationships xmlns="{OFFICE}/package/2006/relationships">{found}</Relationships>\n'


def _workbook(table: Table) -> str:
	return (
		f'{HEAD}<workbook {MAIN} xmlns:r="{RELATIONS}"><sheets><sheet name="{sheet_name(table)}" sheetId="1" r:id="rId1"/>'
		"</sheets></workbook>\n"
	)


def _many(name: str, items: list[str]) -> str:
	return f'<{name} count="{len(items)}">{"".join(items)}</{name}>\n'


def _font(colour: str = BLACK, *, before: str = "") -> str:
	"""Celle d'Excel : sans police, un tableur prend la sienne."""
	return f'<font>{before}<sz val="11"/><color rgb="FF{colour[1:].upper()}"/><name val="Calibri"/></font>'


def _styles(styles: list[Look]) -> str:
	"""Une police et un fond par style, au même rang que lui ; Excel réserve les deux premiers fonds."""
	fonts = [_font(), _font(before="<b/>")]
	fills = ['<fill><patternFill patternType="none"/></fill>', '<fill><patternFill patternType="gray125"/></fill>']
	formats = ["<xf/>", f'<xf fontId="{TITLE}" applyFont="1"/>']
	for rank, style in enumerate(styles, start=TITLE + 1):
		colour, background = BLACK, '<patternFill patternType="none"/>'
		if style.colour != "":
			colour = readable_text(style.colour)
			background = f'<patternFill patternType="solid"><fgColor rgb="FF{style.colour[1:].upper()}"/></patternFill>'
		fonts.append(_font(colour))
		fills.append(f"<fill>{background}</fill>")
		formats.append(
			f'<xf numFmtId="{FORMATS.get(style.kind, 0)}" fontId="{rank}" fillId="{rank}" applyNumberFormat="1" '
			'applyFont="1" applyFill="1"/>'
		)
	numbers = [
		f'<numFmt numFmtId="{FORMATS[DATE]}" formatCode="yyyy\\-mm\\-dd\\ hh:mm:ss"/>',
		f'<numFmt numFmtId="{FORMATS[DURATION]}" formatCode="[hh]:mm:ss"/>',
	]
	normal = '<cellStyle name="Normal" xfId="0" builtinId="0"/>'
	return (
		f"{HEAD}<styleSheet {MAIN}>{_many('numFmts', numbers)}{_many('fonts', fonts)}{_many('fills', fills)}"
		f"{_many('borders', ['<border/>'])}{_many('cellStyleXfs', ['<xf/>'])}{_many('cellXfs', formats)}"
		f"{_many('cellStyles', [normal])}</styleSheet>\n"
	)


def _letters(column: int) -> str:
	"""« A » pour la colonne 0, « AA » pour la 26."""
	before, letter = divmod(column, 26)
	name = chr(ord("A") + letter)
	if before > 0:
		name = f"{_letters(before - 1)}{name}"
	return name


def _value(value: Value) -> tuple[str, str]:
	"""Le type de la cellule, en attribut, et son contenu : une date et une durée sont un nombre de jours."""
	if isinstance(value, datetime):
		return "", f"<v>{(local(value) - ORIGIN) / DAY!r}</v>"
	if isinstance(value, timedelta):
		return "", f"<v>{round(value.total_seconds()) / DAY.total_seconds()!r}</v>"
	if value is None:
		return "", ""
	return ' t="inlineStr"', f'<is><t xml:space="preserve">{safe(shown(value)[:LONGEST_TEXT])}</t></is>'


def _cell(place: str, style: int, value: Value) -> str:
	type_, content = _value(value)
	return f'<c r="{place}" s="{style}"{type_}>{content}</c>'


def _row(number: int, cells: list[tuple[int, Value]]) -> str:
	found = [_cell(f"{_letters(column)}{number}", *cell) for column, cell in enumerate(cells)]
	return f'<row r="{number}">{"".join(found)}</row>\n'


def _sheet(table: Table, ranks: dict[Look, int]) -> str:
	def ranked(cell: Cell) -> tuple[int, Value]:
		return ranks[look(cell)], cell.value

	columns = [
		f'<col min="{rank}" max="{rank}" width="{width}" customWidth="1"/>'
		for rank, width in enumerate(widths(table), start=1)
	]
	rows = [_row(1, [(TITLE, title) for title in table.titles])]
	for number, row in enumerate(table.rows, start=2):
		rows.append(_row(number, list(map(ranked, row))))
	return (
		f'{HEAD}<worksheet {MAIN}><sheetViews><sheetView workbookViewId="0">'
		'<pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
		f"<cols>{''.join(columns)}</cols>\n<sheetData>{''.join(rows)}</sheetData></worksheet>\n"
	)


def write(table: Table) -> bytes:
	styles = looks(table)
	ranks = {style: rank for rank, style in enumerate(styles, start=TITLE + 1)}
	return archive(
		{
			"[Content_Types].xml": TYPES,
			"_rels/.rels": _relations({"officeDocument": "xl/workbook.xml"}),
			"xl/workbook.xml": _workbook(table),
			"xl/_rels/workbook.xml.rels": _relations({"worksheet": "worksheets/sheet1.xml", "styles": "styles.xml"}),
			"xl/worksheets/sheet1.xml": _sheet(table, ranks),
			"xl/styles.xml": _styles(styles),
		}
	)

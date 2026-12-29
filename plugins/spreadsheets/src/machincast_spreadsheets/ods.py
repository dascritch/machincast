"""Un tableau en classeur OpenDocument (.ods), celui de LibreOffice (https://github.com/dascritch/machincast/issues/391) :
OpenDocument 1.3, https://docs.oasis-open.org/office/OpenDocument/v1.3/.

Les titres sont en gras, et restent affichés quand la feuille défile ; une date et une durée sont de vraies valeurs, que
LibreOffice trie et additionne ; une cellule colorée a la couleur que l'interface lui donne.
"""

import re
from datetime import datetime

from machincast.plugins.tables import Cell, Table, Value
from machincast.shared.colours import readable_text
from machincast_spreadsheets.sheet import (
	DATE,
	DURATION,
	Look,
	archive,
	kind,
	local,
	look,
	looks,
	safe,
	sheet_name,
	shown,
	widths,
)

MIMETYPE = "application/vnd.oasis.opendocument.spreadsheet"
NAMES = " ".join(
	f'xmlns:{prefix}="urn:oasis:names:tc:opendocument:xmlns:{name}:1.0"'
	for prefix, name in {
		"office": "office",
		"table": "table",
		"text": "text",
		"style": "style",
		"number": "datastyle",
		"fo": "xsl-fo-compatible",
		"config": "config",
		"manifest": "manifest",
	}.items()
)
HEAD = '<?xml version="1.0" encoding="UTF-8"?>\n'
CHARACTER = 0.2
"""Centimètres d'un caractère, pour la largeur des colonnes."""
SPACES = re.compile("^ +| +$| {2,}")
"""Les espaces qu'OpenDocument réduit à une, ou retire, sans <text:s/>."""

MANIFEST = f"""{HEAD}<manifest:manifest {NAMES} manifest:version="1.3">
<manifest:file-entry manifest:full-path="/" manifest:media-type="{MIMETYPE}"/>
<manifest:file-entry manifest:full-path="content.xml" manifest:media-type="text/xml"/>
<manifest:file-entry manifest:full-path="settings.xml" manifest:media-type="text/xml"/>
</manifest:manifest>
"""

FORMATS = """<number:date-style style:name="shown-date">
<number:year number:style="long"/><number:text>-</number:text><number:month number:style="long"/>
<number:text>-</number:text><number:day number:style="long"/><number:text> </number:text>
<number:hours number:style="long"/><number:text>:</number:text><number:minutes number:style="long"/>
<number:text>:</number:text><number:seconds number:style="long"/></number:date-style>
<number:time-style style:name="shown-duration" number:truncate-on-overflow="false">
<number:hours number:style="long"/><number:text>:</number:text><number:minutes number:style="long"/>
<number:text>:</number:text><number:seconds number:style="long"/></number:time-style>
<style:style style:name="title" style:family="table-cell"><style:text-properties fo:font-weight="bold"/></style:style>
"""


def _name(style: Look) -> str:
	return f"{style.kind}{style.colour.replace('#', '-')}"


def _style(style: Look) -> str:
	data = {DATE: ' style:data-style-name="shown-date"', DURATION: ' style:data-style-name="shown-duration"'}
	colours = ""
	if style.colour != "":
		colours = (
			f'<style:table-cell-properties fo:background-color="{style.colour}"/>'
			f'<style:text-properties fo:color="{readable_text(style.colour)}"/>'
		)
	return (
		f'<style:style style:name="{_name(style)}" style:family="table-cell"{data.get(style.kind, "")}>'
		f"{colours}</style:style>\n"
	)


def _paragraphs(text: str) -> str:
	"""Un paragraphe par ligne, toutes ses espaces gardées."""
	lines = [SPACES.sub(lambda found: f'<text:s text:c="{len(found[0])}"/>', line) for line in safe(text).split("\n")]
	return "".join(f"<text:p>{line}</text:p>" for line in lines)


def _value(value: Value) -> str:
	"""Le type et la valeur de la cellule, en attributs."""
	if value is None:
		return ""
	attributes = {
		DATE: ' office:value-type="date" office:date-value="{}"',
		DURATION: ' office:value-type="time" office:time-value="PT{}H{}M{}S"',
	}
	given = [shown(value)]
	if kind(value) == DURATION:
		given = shown(value).split(":")
	if isinstance(value, datetime):
		given = [local(value).isoformat()]
	return attributes.get(kind(value), ' office:value-type="string"').format(*given)


def _cell(cell: Cell) -> str:
	text = shown(cell.value)
	return (
		f'<table:table-cell table:style-name="{_name(look(cell))}"{_value(cell.value)}>'
		f"{_paragraphs(text)}</table:table-cell>"
	)


def _content(table: Table) -> str:
	columns, styles, titles, rows = [], [FORMATS], [], []
	for rank, width in enumerate(widths(table)):
		styles.append(
			f'<style:style style:name="column-{rank}" style:family="table-column"><style:table-column-properties '
			f'style:column-width="{width * CHARACTER:.1f}cm"/></style:style>\n'
		)
		columns.append(f'<table:table-column table:style-name="column-{rank}"/>')
	styles += map(_style, looks(table))
	for title in table.titles:
		titles.append(
			'<table:table-cell table:style-name="title" office:value-type="string">'
			f"{_paragraphs(title)}</table:table-cell>"
		)
	for row in table.rows:
		rows.append(f"<table:table-row>{''.join(map(_cell, row))}</table:table-row>\n")
	return (
		f'{HEAD}<office:document-content {NAMES} office:version="1.3">\n'
		f"<office:automatic-styles>{''.join(styles)}</office:automatic-styles>\n"
		f'<office:body><office:spreadsheet><table:table table:name="{sheet_name(table)}">{"".join(columns)}\n'
		f"<table:table-header-rows><table:table-row>{''.join(titles)}</table:table-row></table:table-header-rows>\n"
		f"{''.join(rows)}</table:table></office:spreadsheet></office:body></office:document-content>\n"
	)


def _settings(table: Table) -> str:
	"""La ligne des titres reste affichée : la feuille est figée sous elle."""
	frozen = "".join(
		f'<config:config-item config:name="{name}" config:type="{type_}">{value}</config:config-item>'
		for name, type_, value in (
			("VerticalSplitMode", "short", 2),
			("VerticalSplitPosition", "int", 1),
			("ActiveSplitRange", "short", 2),
			("PositionBottom", "int", 1),
		)
	)
	return (
		f'{HEAD}<office:document-settings {NAMES} xmlns:ooo="http://openoffice.org/2004/office" office:version="1.3">'
		'<office:settings><config:config-item-set config:name="ooo:view-settings">'
		'<config:config-item-map-indexed config:name="Views"><config:config-item-map-entry>'
		'<config:config-item-map-named config:name="Tables">'
		f'<config:config-item-map-entry config:name="{sheet_name(table)}">{frozen}</config:config-item-map-entry>'
		"</config:config-item-map-named></config:config-item-map-entry></config:config-item-map-indexed>"
		"</config:config-item-set></office:settings></office:document-settings>\n"
	)


def write(table: Table) -> bytes:
	return archive(
		{
			"mimetype": MIMETYPE,
			"content.xml": _content(table),
			"settings.xml": _settings(table),
			"META-INF/manifest.xml": MANIFEST,
		}
	)

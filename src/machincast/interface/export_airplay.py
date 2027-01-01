"""Export de l'onglet Airplay (https://github.com/dascritch/machincast/issues/244, spec § 8.1).

Trois formats, et ceux des plugins, en tableau (in_table), tous privés : chacun donne l'artiste, le titre et
l'emplacement du passage, et aussi son texte public, tel que la page publique de la diffusion l'affiche, masquage
appliqué (machincast.player.outputs.public_text) :

- CSV : une ligne par passage, du plus récent au plus ancien, avec les colonnes COLONNES, comme le CSV de la diffusion
  (séparateur « ; », heures « AAAA-MM-JJ HH:MM:SS », durée « HH:MM:SS »), le texte public après le titre ;
- HTML : une page autonome, sans JavaScript, avec un tableau des passages, du plus récent au plus ancien ;
- M3U : une liste de lecture étendue, du plus ancien au plus récent comme le .pls de la diffusion, chaque fichier
  précédé de sa durée et de son artiste et titre (#EXTINF), et de son texte public en commentaire. Un passage sans
  emplacement n'y figure pas.

Le CSV et le M3U s'écrivent en UTF-8, le CSV avec BOM pour les tableurs.
"""

import csv
import io
from collections.abc import Callable, Mapping
from datetime import datetime, timedelta
from functools import partial

from machincast import templating
from machincast.configuration import Metadata
from machincast.i18n import _
from machincast.interface.table_formats import CSV
from machincast.player.outputs import Line, artist_and_title, public_text
from machincast.plugins.tables import Cell, Table, TableFormat
from machincast.shared.play_documents import YES_NO

COLUMNS = (
	"start",
	"end",
	"duration",
	"artist",
	"title",
	"public_text",
	"location",
	"event",
	"sequence",
	"bank",
	"without_incident",
)
"""L'en-tête de l'export CSV : un format de données, en anglais, qui ne dépend pas de la langue
(https://github.com/dascritch/machincast/issues/367)."""
type Colours = Callable[[], Mapping[str | None, str | None]]
type Export = tuple[str, Callable[[list[Line]], bytes]]
"""Un format du sélecteur d'export : l'extension du fichier, et ce qui y écrit les passages."""
HTML_HEADERS = (
	_("Start"),
	_("End"),
	_("Duration"),
	_("Artist"),
	_("Title"),
	_("Public text"),
	_("Location"),
	_("Event"),
	_("Sequence"),
	_("Bank"),
	_("Incident"),
)


def written(metadata: Metadata, title: str, instant: datetime) -> dict[str, Export]:
	"""Les trois formats, par leur filtre du sélecteur."""
	return {
		# Le BOM laisse les tableurs reconnaître l'UTF-8 du CSV.
		CSV.filter: (CSV.extension, lambda lines: in_csv(lines, metadata).encode("utf-8-sig")),
		_("HTML page (*.html)"): (".html", lambda lines: in_html(lines, metadata, title, instant).encode()),
		_("M3U playlist (*.m3u)"): (".m3u", lambda lines: in_m3u(lines, metadata).encode()),
	}


def in_tables(formats: Mapping[str, TableFormat], metadata: Metadata, colours: Colours) -> dict[str, Export]:
	"""Les formats des plugins, par leur filtre ; colours : la couleur de chaque événement, par son nom."""

	def write(format_: TableFormat, lines: list[Line]) -> bytes:
		return format_.write(in_table(lines, metadata, colours()))

	return {name: (format_.extension, partial(write, format_)) for name, format_ in formats.items()}


def _hour(instant: datetime | None) -> str:
	if instant is None:
		return ""
	return f"{instant.astimezone():%Y-%m-%d %H:%M:%S}"


def _duration(duration: timedelta | None) -> str:
	if duration is None:
		return ""
	seconds = round(duration.total_seconds())
	return f"{seconds // 3600:02d}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"


def _incident(line: Line) -> str:
	"""Comme la colonne « Incident » de l'airplay de l'interface : « oui » pour un passage qui en a eu un."""
	if line.without_incident is False:
		return _("yes")
	return ""


def _without_incident(line: Line) -> str:
	if line.without_incident is None:
		return ""
	return YES_NO[line.without_incident]


def _values(line: Line, metadata: Metadata) -> list[str]:
	return [
		_hour(line.start),
		_hour(line.end),
		_duration(line.duration),
		(line.artist) or (""),
		(line.title) or (""),
		public_text(line, metadata),
		(line.location) or (""),
		(line.event) or (""),
		(line.sequence) or (""),
		(line.bank) or (""),
	]


def in_csv(lines: list[Line], metadata: Metadata) -> str:
	buffer = io.StringIO()
	writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
	writer.writerow(COLUMNS)
	for line in lines:
		writer.writerow([*_values(line, metadata), _without_incident(line)])
	return buffer.getvalue()


def in_table(lines: list[Line], metadata: Metadata, colours: Mapping[str | None, str | None]) -> Table:
	"""Les passages, pour le tableur d'un plugin (https://github.com/dascritch/machincast/issues/391) : les colonnes de la
	page HTML, de vraies dates et de vraies durées, et la couleur de chaque événement, par son nom."""
	rows = []
	for line in lines:
		public = public_text(line, metadata)
		values = (line.start, line.end, line.duration, line.artist, line.title, public, line.location)
		rows.append(
			(
				*map(Cell, values),
				Cell(line.event, colours.get(line.event)),
				*map(Cell, (line.sequence, line.bank, _incident(line))),
			)
		)
	return Table("airplay", HTML_HEADERS, tuple(rows))


def in_html(lines: list[Line], metadata: Metadata, title: str, instant: datetime) -> str:
	"""Les passages, avec leurs incidents, en une page HTML autonome exportée à cet instant ; du gabarit
	airplay.html.jinja (https://github.com/dascritch/machincast/issues/736)."""
	rows = []
	for line in lines:
		rows.append([*_values(line, metadata), _incident(line)])
	return templating.DOCUMENTS.render(
		"airplay.html.jinja",
		title=title,
		headers=HTML_HEADERS,
		rows=rows,
		exported={"iso": instant.isoformat(), "hour": _hour(instant)},
	)


def in_m3u(lines: list[Line], metadata: Metadata) -> str:
	"""Les passages qui ont un emplacement, du plus ancien au plus récent, en liste de lecture M3U étendue."""
	entries = ["#EXTM3U"]

	def in_line(line: Line) -> None:
		if not line.location:
			return
		duration = -1
		if line.duration is not None:
			duration = round(line.duration.total_seconds())
		entries.append(f"#EXTINF:{duration},{(artist_and_title(line)) or (line.location)}")
		entries.append(_("# public text: {public_text}").format(public_text=public_text(line, metadata)))
		entries.append(line.location)

	for line in reversed(lines):
		in_line(line)
	return "\n".join([*entries, ""])

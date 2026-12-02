"""Le planning exporté (https://github.com/dascritch/machincast/issues/662), en HTML, en PDF ou en CSV.

- Par semaine : du lundi au dimanche, chaque semaine sur sa page en PDF, une colonne par jour, chaque session sur sa ligne,
  « 07:00 – 09:00 La matinale ».
- Par jour : un tableau par jour, l'heure de début, celle de fin, et le nom.
- Le PDF est le HTML, imprimé par Qt (QTextDocument), en A4, à l'italienne par semaine, à la française par jour.
- Le CSV, une session par ligne, séparé par des points-virgules, que les tableurs français ouvrent tels quels :
  le jour, le début, la fin, le nom, la priorité, le jour de la session rediffusée, l'annulation et la couleur, puis
  une colonne par champ de métadonnées choisi.
- En HTML et en PDF, sous le nom, la valeur de chaque champ de métadonnées choisi
  (https://github.com/dascritch/machincast/issues/649) : un lien cliquable, une adresse e-mail à écrire, une image,
  ou un texte.

Le nom est le nom public, sinon le nom interne, ou le nom interne, selon l'option ; une rediffusion, avec l'option,
dit « (rediffusion du 02/12/2026) », une session annulée « (annulée) ». Avec les couleurs, une session a celle de son
émission, son texte noir ou blanc le plus lisible dessus.
"""

import csv
import html
import io
from collections.abc import Iterable
from datetime import date, timedelta
from pathlib import Path

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

from machincast.i18n import short_date
from machincast.shared.grid import DAY_NAMES
from machincast_calendar.planning import CSV, DAY, HTML, WEEK, Options, Session
from machincast_calendar.texts import t

PRIORITY_LABELS = {"show": "Show", "special": "Special"}
MARGIN = 12.0
"""Les marges d'une page du PDF, en millimètres."""


def label(session: Session, options: Options) -> str:
	"""Le nom à montrer, avec ses mentions : rediffusion, annulée."""
	text = session.name(options.names)
	if (options.reruns) and (session.rerun is not None):
		text += t(" (rerun of {day})").format(day=short_date(session.rerun.date()))
	if session.cancelled:
		text += t(" (cancelled)")
	return text


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
IMAGE_HEIGHT = 32
"""La hauteur, en pixels, d'une image de métadonnées dans le planning."""


def metadata_html(value: str) -> str:
	"""Une valeur de métadonnées en HTML : un lien, une adresse e-mail, une image du poste, sinon un texte."""
	escaped = html.escape(value)
	if (value.startswith("http://")) or (value.startswith("https://")):
		return f'<a href="{escaped}">{escaped}</a>'
	if ("@" in value) and (" " not in value) and (not value.startswith("/")):
		return f'<a href="mailto:{escaped}">{escaped}</a>'
	if (value.startswith("/")) and (Path(value).suffix.lower() in IMAGE_SUFFIXES):
		return f'<img src="{html.escape(Path(value).as_uri())}" height="{IMAGE_HEIGHT}">'
	return escaped


def _metadata(session: Session, options: Options) -> str:
	"""Les valeurs des champs choisis, chacune sur sa ligne, sous le nom."""
	parts = []
	for name in options.metadata:
		value = session.metadata.get(name, "")
		if value != "":
			parts.append(f"<br>{metadata_html(value)}")
	return "".join(parts)


def hours(session: Session) -> str:
	return f"{session.start:%H:%M} – {session.end:%H:%M}"


def title(options: Options) -> str:
	return t("Schedule from {first} to {last}").format(first=short_date(options.first), last=short_date(options.last))


def _days(options: Options) -> list[date]:
	found = []
	day = options.first
	while day <= options.last:
		found.append(day)
		day += timedelta(days=1)
	return found


def _by_day(sessions: Iterable[Session]) -> dict[date, list[Session]]:
	found: dict[date, list[Session]] = {}
	for session in sessions:
		found.setdefault(session.start.date(), []).append(session)
	return found


def day_title(day: date) -> str:
	"""« Lundi 07/12/2026 »."""
	name = DAY_NAMES[day.weekday()]
	return f"{name[:1].upper()}{name[1:]} {short_date(day)}"


def _cell_style(session: Session, options: Options) -> str:
	if (not options.colours) or (session.colour is None):
		return ""
	return f' bgcolor="{session.colour}" style="background-color: {session.colour}; color: {session.text_colour}"'


def _entry(session: Session, options: Options) -> str:
	return (
		f"<tr><td{_cell_style(session, options)}>{html.escape(hours(session))}<br>"
		f"<b>{html.escape(label(session, options))}</b>{_metadata(session, options)}</td></tr>"
	)


def _week_html(monday: date, days: dict[date, list[Session]], options: Options, *, new_page: bool) -> str:
	heads = []
	cells = []
	for offset in range(7):
		day = monday + timedelta(days=offset)
		heads.append(f"<th>{html.escape(day_title(day))}</th>")
		entries = []
		if options.first <= day <= options.last:
			for session in days.get(day, []):
				entries.append(_entry(session, options))
		inner = ""
		if entries:
			inner = '<table class="sessions" width="100%" cellspacing="2">' + "".join(entries) + "</table>"
		cells.append(f'<td valign="top" width="14%">{inner}</td>')
	week = t("Week of {day}").format(day=short_date(monday))
	heading = "<h2>"
	if new_page:
		heading = '<h2 style="page-break-before: always">'
	return (
		f"{heading}{html.escape(week)}</h2>"
		f'<table class="week" width="100%" border="1" cellspacing="0" cellpadding="3"><tr>{"".join(heads)}</tr>'
		f"<tr>{''.join(cells)}</tr></table>"
	)


def _day_html(day: date, sessions: list[Session], options: Options) -> str:
	rows = []
	for session in sessions:
		style = _cell_style(session, options)
		rows.append(
			f"<tr><td>{session.start:%H:%M}</td><td>{session.end:%H:%M}</td>"
			f"<td{style}>{html.escape(label(session, options))}{_metadata(session, options)}</td></tr>"
		)
	if not rows:
		rows.append(f'<tr><td colspan="3"><i>{html.escape(t("No show"))}</i></td></tr>')
	head = (
		f'<tr><th width="12%">{html.escape(t("Start"))}</th><th width="12%">{html.escape(t("End"))}</th>'
		f"<th>{html.escape(t('Show'))}</th></tr>"
	)
	return (
		f"<h2>{html.escape(day_title(day))}</h2>"
		f'<table class="day" width="100%" border="1" cellspacing="0" cellpadding="3">{head}{"".join(rows)}</table>'
	)


def html_text(sessions: list[Session], options: Options, station: str = "") -> str:
	"""Le planning en HTML, par semaine ou par jour."""
	days = _by_day(sessions)
	parts: list[str] = []
	if options.layout == WEEK:
		monday = options.first - timedelta(days=options.first.weekday())
		while monday <= options.last:
			parts.append(_week_html(monday, days, options, new_page=parts != []))
			monday += timedelta(weeks=1)
	if options.layout == DAY:
		for day in _days(options):
			parts.append(_day_html(day, days.get(day, []), options))
	heading = title(options)
	if station != "":
		heading = f"{station} — {heading}"
	return (
		'<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8">'
		f"<title>{html.escape(heading)}</title>"
		"<style>body { font-family: sans-serif; } table { border-collapse: collapse; } th { text-align: left; }"
		"</style></head>"
		f"<body><h1>{html.escape(heading)}</h1>{''.join(parts)}</body></html>\n"
	)


def csv_text(sessions: list[Session], options: Options) -> str:
	"""Le planning en CSV, une session par ligne."""
	written = io.StringIO()
	writer = csv.writer(written, delimiter=";", lineterminator="\n")
	writer.writerow(
		[
			t("Day"),
			t("Start"),
			t("End"),
			t("Show"),
			t("Priority"),
			t("Rerun of"),
			t("Cancelled"),
			t("Colour"),
			*options.metadata,
		]
	)
	for session in sessions:
		rerun = ""
		if (options.reruns) and (session.rerun is not None):
			rerun = session.rerun.date().isoformat()
		colour = ""
		if (options.colours) and (session.colour is not None):
			colour = session.colour
		cancelled = ""
		if session.cancelled:
			cancelled = t("yes")
		writer.writerow(
			[
				session.start.date().isoformat(),
				f"{session.start:%H:%M}",
				f"{session.end:%H:%M}",
				session.name(options.names),
				t(PRIORITY_LABELS.get(session.priority, session.priority)),
				rerun,
				cancelled,
				colour,
				*_metadata_cells(session, options),
			]
		)
	return written.getvalue()


def _metadata_cells(session: Session, options: Options) -> list[str]:
	cells = []
	for name in options.metadata:
		cells.append(session.metadata.get(name, ""))
	return cells


def pdf_bytes(document: str, options: Options) -> bytes:
	"""Le HTML imprimé en PDF, A4, à l'italienne pour une présentation par semaine."""
	data = QByteArray()
	buffer = QBuffer(data)
	buffer.open(QIODevice.OpenModeFlag.WriteOnly)
	writer = QPdfWriter(buffer)
	writer.setTitle(title(options))
	orientation = QPageLayout.Orientation.Portrait
	if options.layout == WEEK:
		orientation = QPageLayout.Orientation.Landscape
	writer.setPageLayout(
		QPageLayout(QPageSize(QPageSize.PageSizeId.A4), orientation, QMarginsF(MARGIN, MARGIN, MARGIN, MARGIN))
	)
	text = QTextDocument()
	text.setHtml(document)
	text.print_(writer)
	del writer
	buffer.close()
	return bytes(data.data())


def exported(sessions: list[Session], options: Options, station: str = "") -> bytes:
	"""Le fichier exporté, dans le format de l'option."""
	if options.format == CSV:
		return csv_text(sessions, options).encode("utf-8")
	document = html_text(sessions, options, station)
	if options.format == HTML:
		return document.encode("utf-8")
	return pdf_bytes(document, options)

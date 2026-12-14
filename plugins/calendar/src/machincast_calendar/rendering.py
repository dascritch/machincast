"""Le planning exporté (https://github.com/dascritch/machincast/issues/662), en HTML, en PDF ou en CSV.

- Par semaine : la grille horaire de l'agenda de l'intranet (machincast.webserver.hour_grid,
  https://github.com/dascritch/machincast/issues/715), une colonne par jour, du lundi au dimanche, les heures à
  gauche, chaque session à ses heures et à sa couleur, une session annulée hachurée ; un document autonome, la feuille
  de style de l'intranet incluse. Son PDF est cette page, imprimée par le moteur web de Qt (machincast_calendar.printing),
  une semaine par page, A4 à l'italienne.
- Par jour : un tableau par jour, l'heure de début, celle de fin, et le nom ; son PDF est le HTML, imprimé par Qt
  (QTextDocument), en A4, à la française.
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

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

from machincast.i18n import current, short_date
from machincast.shared.grid import DAY_NAMES
from machincast.webserver import hour_grid
from machincast.webserver.hour_grid import Exported
from machincast_calendar import printing
from machincast_calendar.planning import CSV, HTML, WEEK, Options, Session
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


def _metadata(session: Session, options: Options) -> str:
	"""Les valeurs des champs choisis, chacune sur sa ligne, sous le nom."""
	parts = []
	for name in options.metadata:
		value = session.metadata.get(name, "")
		if value != "":
			parts.append(f"<br>{hour_grid.metadata_html(value)}")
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


def _exported(session: Session, options: Options) -> Exported:
	"""La session dans la grille horaire de l'intranet : son nom avec ses mentions, sa couleur, annulée hachurée, et ses
	métadonnées sous son nom."""
	colour = None
	if options.colours:
		colour = session.colour
	return Exported(
		event=session.event,
		name=label(session, options),
		priority=session.priority,
		start=session.start.astimezone(),
		end=session.end.astimezone(),
		colour=colour,
		skipped=session.cancelled,
		details=_metadata(session, options).removeprefix("<br>"),
	)


def week_title(monday: date) -> str:
	return t("Week of {day}").format(day=short_date(monday))


def grid_document(sessions: list[Session], options: Options, station: str = "") -> str:
	"""Le planning par semaine, en grille horaire, comme l'agenda de l'intranet
	(machincast.webserver.hour_grid, https://github.com/dascritch/machincast/issues/715)."""
	exported_list = []
	for session in sessions:
		exported_list.append(_exported(session, options))
	return hour_grid.document(
		heading(options, station),
		hour_grid.weeks(exported_list, options.first, options.last, week_title, details=options.details),
		current(),
	)


def heading(options: Options, station: str) -> str:
	found = title(options)
	if station != "":
		found = f"{station} — {found}"
	return found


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
	if options.layout == WEEK:
		return grid_document(sessions, options, station)
	days = _by_day(sessions)
	parts: list[str] = []
	for day in _days(options):
		parts.append(_day_html(day, days.get(day, []), options))
	full_heading = heading(options, station)
	return (
		'<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8">'
		f"<title>{html.escape(full_heading)}</title>"
		"<style>body { font-family: sans-serif; } table { border-collapse: collapse; } th { text-align: left; }"
		"</style></head>"
		f"<body><h1>{html.escape(full_heading)}</h1>{''.join(parts)}</body></html>\n"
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
	"""Le HTML imprimé en PDF, A4, à la française : la présentation par jour."""
	data = QByteArray()
	buffer = QBuffer(data)
	buffer.open(QIODevice.OpenModeFlag.WriteOnly)
	writer = QPdfWriter(buffer)
	writer.setTitle(title(options))
	writer.setPageLayout(
		QPageLayout(
			QPageSize(QPageSize.PageSizeId.A4),
			QPageLayout.Orientation.Portrait,
			QMarginsF(MARGIN, MARGIN, MARGIN, MARGIN),
		)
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
	if options.layout == WEEK:
		return printing.pdf_of_page(document)
	return pdf_bytes(document, options)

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

from collections.abc import Iterable
from datetime import date, timedelta

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QMarginsF
from PySide6.QtGui import QPageLayout, QPageSize, QPdfWriter, QTextDocument

from machincast import templating
from machincast.i18n import current, short_date
from machincast.interface.typical_week import EVERY_WEEK
from machincast.plugins.tables import Cell, Table, TableFormat
from machincast.shared import week as first_day
from machincast.shared.grid import DAY_NAMES
from machincast.webserver import hour_grid
from machincast.webserver.hour_grid import Exported
from machincast_calendar import planning, printing
from machincast_calendar.planning import CSV, DAY, HTML, TYPICAL, Options, Session
from machincast_calendar.texts import t

TEMPLATES = templating.Templates("machincast_calendar", gettext=t)
"""Les gabarits du plugin, dans machincast_calendar/templates/, traduits par t."""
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


def _metadata(session: Session, options: Options) -> list[str]:
	"""Les valeurs des champs choisis, dans l'ordre des options, sans les vides."""
	values = []
	for name in options.metadata:
		value = session.metadata.get(name, "")
		if value != "":
			values.append(value)
	return values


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
	"""Les sessions par jour du calendrier : à 4 h, une session de 2 h le lundi est du dimanche
	(https://github.com/dascritch/machincast/issues/817)."""
	found: dict[date, list[Session]] = {}
	for session in sessions:
		found.setdefault(first_day.grid_day(session.start), []).append(session)
	return found


def day_title(day: date) -> str:
	"""« Lundi 07/12/2026 »."""
	name = DAY_NAMES[day.weekday()]
	return f"{name[:1].upper()}{name[1:]} {short_date(day)}"


def _exported(session: Session, options: Options) -> Exported:
	"""La session dans la grille horaire de l'intranet : son nom avec ses mentions, sa couleur, annulée hachurée, et ses
	métadonnées sous son nom, après sa récurrence dans la semaine type quand ce n'est pas chaque semaine."""
	values = _metadata(session, options)
	if (session.rhythm is not None) and (session.rhythm != EVERY_WEEK):
		values.insert(0, session.rhythm)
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
		metadata=tuple(values),
		share=session.share,
	)


def week_title(first: date) -> str:
	return t("Week of {day}").format(day=short_date(first))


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


def typical_document(sessions: list[Session], options: Options, station: str = "") -> str:
	"""La semaine type en grille horaire, comme celle de l'interface : toute la grille, sans dates
	(machincast.webserver.hour_grid.typical_week, https://github.com/dascritch/machincast/issues/817)."""
	exported_list = []
	for session in sessions:
		exported_list.append(_exported(session, options))
	name = t("Typical week")
	found = name
	if station != "":
		found = f"{station} — {name}"
	return hour_grid.document(
		found,
		hour_grid.typical_week(exported_list, planning.typical_days()[0], name, details=options.details),
		current(),
	)


def heading(options: Options, station: str) -> str:
	found = title(options)
	if station != "":
		found = f"{station} — {found}"
	return found


def _day_session(session: Session, options: Options) -> dict[str, object]:
	"""Une session du planning par jour : ses heures, son nom avec ses mentions, sa couleur si l'option la demande, et
	ses métadonnées, chacune un lien, une adresse e-mail, une image ou un texte (hour_grid.metadata_html)."""
	colour = None
	if options.colours:
		colour = session.colour
	values = []
	for value in _metadata(session, options):
		values.append(hour_grid.metadata_html(value))
	return {
		"start": f"{session.start:%H:%M}",
		"end": f"{session.end:%H:%M}",
		"label": label(session, options),
		"colour": colour,
		"text_colour": session.text_colour,
		"metadata": values,
	}


def html_text(sessions: list[Session], options: Options, station: str = "") -> str:
	"""Le planning en HTML, par semaine, ou par jour, du gabarit days.html.jinja
	(https://github.com/dascritch/machincast/issues/736)."""
	if options.layout == TYPICAL:
		return typical_document(sessions, options, station)
	if options.layout != DAY:
		return grid_document(sessions, options, station)
	by_day = _by_day(sessions)
	days = []
	for day in _days(options):
		day_sessions = []
		for session in by_day.get(day, []):
			day_sessions.append(_day_session(session, options))
		days.append({"title": day_title(day), "sessions": day_sessions})
	return TEMPLATES.render("days.html.jinja", heading=heading(options, station), days=days)


CSV_TABLE = TableFormat("CSV", ".csv", lambda table: table.in_csv().encode())
"""Le format du planning en tableau, avec ceux qu'un autre plugin offre
(https://github.com/dascritch/machincast/issues/391)."""


def in_table(sessions: list[Session], options: Options) -> Table:
	"""Le planning en tableau, une session par ligne ; son jour est celui du calendrier : à 4 h, une session de 2 h le
	lundi est du dimanche (https://github.com/dascritch/machincast/issues/817), ses heures restent celles de
	l'horloge."""
	titles = (
		t("Day"),
		t("Start"),
		t("End"),
		t("Show"),
		t("Priority"),
		t("Rerun of"),
		t("Cancelled"),
		t("Colour"),
		*options.metadata,
	)
	rows = []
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
		texts = (
			t(PRIORITY_LABELS.get(session.priority, session.priority)),
			rerun,
			cancelled,
			colour,
			*_metadata_cells(session, options),
		)
		rows.append(
			(
				Cell(first_day.grid_day(session.start).isoformat()),
				Cell(f"{session.start:%H:%M}"),
				Cell(f"{session.end:%H:%M}"),
				Cell(session.name(options.names), (colour) or (None)),
				*map(Cell, texts),
			)
		)
	return Table(title(options), titles, tuple(rows))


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


def exported(
	sessions: list[Session], options: Options, station: str = "", table_format: TableFormat = CSV_TABLE
) -> bytes:
	"""Le fichier exporté, dans le format de l'option ; table_format : celui du tableau, pour un tableur."""
	if options.format == CSV:
		return table_format.write(in_table(sessions, options))
	document = html_text(sessions, options, station)
	if options.format == HTML:
		return document.encode("utf-8")
	if options.layout != DAY:
		return printing.pdf_of_page(document)
	return pdf_bytes(document, options)

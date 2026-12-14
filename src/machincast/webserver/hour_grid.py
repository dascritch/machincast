"""La semaine de la page /calendar en grille horaire, comme le calendrier de l'interface
(https://github.com/dascritch/machincast/issues/580, machincast.interface.calendar).

- Une colonne par jour, du lundi au dimanche, de 0 h à 24 h, les heures à gauche ; aujourd'hui en gras, et l'heure
  actuelle d'un trait rouge. La grille montre 12 heures dans sa hauteur, et défile ; le script (static/intranet.js)
  l'ouvre à 07:00 (FIRST_HOUR).
- Chaque occurrence est un bloc à ses heures, de la couleur de sa priorité : pleine où elle est à l'antenne, estompée
  où un autre événement la couvre, hachurée pour une session sautée. Ceux qui se chevauchent se placent côte à côte
  (machincast.shared.side_by_side, comme l'interface). Son infobulle dit son nom, sa priorité, ses heures et ce qui en
  joue.
- Une occurrence de 24 heures ou plus, dont le fil musical permanent, va dans la bande de la journée entière, sous le
  nom des jours ; elle y est pleine, de gauche à droite, à ses heures à l'antenne.
- Les blocs estompés gardent une teinte claire, opaque, et le texte des blocs reste sombre, en thème sombre aussi. Sur
  un écran étroit, les jours prennent leur nom court (short_title).

Un plugin la reprend, hors de l'intranet, dans un document autonome (document, https://github.com/dascritch/machincast/issues/715) :
le planning exporté du plugin « calendrier », en HTML et en PDF, et la grille que pousse le plugin « push ». La feuille
de style de l'intranet y est incluse, avec ses règles d'impression : la journée entière, sans défilement, une semaine
par page, A4 à l'italienne. Une occurrence peut y avoir des détails, en HTML, sous son nom (« details ») : ses
métadonnées.

En SVG, sans script ni attribut style, que la politique de sécurité du contenu (default-src 'self') refuse : chaque
bloc est un <svg> imbriqué, placé en pourcentages, qui coupe ce qui le dépasse ; son texte est en HTML hCalendar, dans
un <foreignObject> : un `vevent` (`h-event`), son nom en `summary`, ses heures de ce jour en `dtstart` et `dtend`, sa
priorité en `category`.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from html import escape
from importlib import resources
from pathlib import Path
from typing import Any

from machincast.i18n import _
from machincast.shared.colours import BLACK, WHITE, mixed, readable_text
from machincast.shared.grid import DAY_NAMES, RANKS, Priority
from machincast.shared.side_by_side import columns
from machincast.webserver.calendar import ONE_DAY, PRIORITIES, WEEK, day_title, end_hour, hour, midnight, remark

HOUR_HEIGHT = 48
"""Pixels d'une heure de la grille."""
FIRST_HOUR = 7
"""L'heure en haut de la grille à l'ouverture de la page, comme dans l'interface ; le script y fait défiler la grille."""
NAME_HEIGHT = 24
"""Pixels du nom des jours."""
LINE_HEIGHT = 22
"""Pixels d'un bloc de la bande de la journée entière."""
GAP = 4
MINUTES = 24 * 60
MASK = _("by another event")


@dataclass(frozen=True)
class Block:
	"""Une occurrence, sur un jour de la semaine."""

	ordinal: int
	"""Son rang dans le calendrier : deux occurrences aux mêmes heures font deux blocs."""
	day: date
	start: datetime
	end: datetime
	plays: tuple[tuple[datetime, datetime], ...]
	"""Ses moments à l'antenne, ce jour-là."""
	whole_day: bool
	"""Dans la bande de la journée entière."""
	entry: dict[str, Any] = field(compare=False, hash=False)
	details: bool = field(default=False, compare=False, hash=False)
	"""Son texte dit aussi ses heures et sa priorité (https://github.com/dascritch/machincast/issues/717)."""

	@property
	def skipped(self) -> bool:
		return bool(self.entry["skipped"])

	@property
	def faded(self) -> bool:
		"""Rien n'en joue ce jour-là : un autre événement la couvre."""
		return (self.plays == ()) and (not self.skipped)


FOND_SHARE = 0.3
"""La part de la couleur dans le fond estompé d'un bloc, comme color-mix(… 30%, #ffffff) de la feuille de style."""
FRAME_SHARE = 0.7
"""La part de la couleur dans son cadre, plus sombre, comme color-mix(…, #000000 30%)."""


def _plays(entry: dict[str, Any], start: datetime, end: datetime) -> tuple[tuple[datetime, datetime], ...]:
	found = []
	for moment in entry["on_air"]:
		departure, arrival = max(moment["start"], start), min(moment["end"], end)
		if departure < arrival:
			found.append((departure, arrival))
	return tuple(found)


def blocks(found: list[dict[str, Any]], first: date, *, details: bool = False) -> list[Block]:
	"""Les blocs de la semaine de first : une occurrence qui passe minuit en donne un par jour qu'elle touche ; avec
	details, leur texte dit aussi leurs heures et leur priorité."""
	found_blocks = []
	for ordinal, entry in enumerate(found):
		whole_day = entry["end"] - entry["start"] >= ONE_DAY
		for offset in range(WEEK):
			day = first + timedelta(days=offset)
			start, end = max(entry["start"], midnight(day)), min(entry["end"], midnight(day + ONE_DAY))
			if start < end:
				found_blocks.append(
					Block(ordinal, day, start, end, _plays(entry, start, end), whole_day, entry, details)
				)
	return sorted(
		found_blocks, key=lambda b: (b.day, b.start, RANKS[Priority(b.entry["priority"])], b.entry["id"], b.ordinal)
	)


def _minutes(day: date, moment: datetime) -> float:
	"""Les minutes de moment depuis le début de day, à l'heure murale du poste : 1440 pour la fin du jour, même un jour
	de changement d'heure."""
	if moment >= midnight(day + ONE_DAY):
		return MINUTES
	local = moment.astimezone()
	return local.hour * 60 + local.minute + local.second / 60


def short_title(day: date) -> str:
	"""Le nom court d'un jour, sur un écran étroit : « mer. 18/11 »."""
	return _("{weekday}. {day:02d}/{month:02d}").format(
		weekday=DAY_NAMES[day.weekday()][:3], day=day.day, month=day.month
	)


def _percent(fraction: float) -> str:
	return f"{fraction * 100:.4f}%"


def _schedule(block: Block) -> str:
	"""Les heures de l'occurrence, avec ses jours quand elle en touche plusieurs."""
	start, end = block.entry["start"], block.entry["end"]
	if (end - start <= ONE_DAY) and ((start.date() == end.date()) or (end == midnight(start.date() + ONE_DAY))):
		return f"{hour(start)} – {end_hour(start, end)}"
	return f"{day_title(start.date())} {hour(start)} – {day_title(end.date())} {hour(end)}"


def _what_plays(block: Block) -> str:
	if block.skipped:
		return _("Skipped session")
	if block.plays == ((block.start, block.end),):
		return _("Plays in full")
	if block.plays == ():
		return _("Hidden in full {mask}").format(mask=MASK)
	moment_list = []
	for start, end in block.plays:
		moment_list.append(
			_("from {schedule} to {schedule2}").format(schedule=hour(start), schedule2=end_hour(start, end))
		)
	return _("Plays {moments}; hidden the rest of the time {mask}").format(
		moments=_(" and ").join(moment_list), mask=MASK
	)


def tooltip(block: Block) -> str:
	"""L'infobulle d'un bloc : l'événement et sa priorité, ses heures, sa suppression et ce qui en joue ce jour-là."""
	entry = block.entry
	label = PRIORITIES.get(Priority(entry["priority"]), entry["priority"])
	lines = [f"{entry['name']} — {label}", _schedule(block)]
	if entry["deleted"]:
		lines.append(_("Deleted event"))
	lines.append(_what_plays(block))
	return "\n".join(lines)


def _vevent(block: Block) -> str:
	"""Le texte d'un bloc, en hCalendar."""
	entry = block.entry
	classes = ["vevent", "h-event", entry["priority"]]
	if block.faded:
		classes.append("couvert")
	if block.skipped:
		classes.append("saute")
	title = escape(tooltip(block)).replace("\n", "&#10;")
	return (
		f'<div class="{" ".join(classes)}" title="{title}">'
		f'<span class="summary p-name">{escape(entry["name"])}</span>'
		f"{_hours_and_priority(block)}{remark(entry)}{_details(entry)}</div>"
	)


def _hours_and_priority(block: Block) -> str:
	"""Les heures et la priorité d'un bloc, seulement à la demande (Block.details) : l'infobulle les donne toujours
	(https://github.com/dascritch/machincast/issues/717)."""
	if not block.details:
		return ""
	entry = block.entry
	label = PRIORITIES.get(Priority(entry["priority"]), entry["priority"])
	return (
		f' <time class="dtstart dt-start" datetime="{block.start.isoformat()}">{hour(block.start)}</time>–'
		f'<time class="dtend dt-end" datetime="{block.end.isoformat()}">{end_hour(block.start, block.end)}</time> '
		f'<span class="category p-category">{escape(label)}</span>'
	)


def _details(entry: dict[str, Any]) -> str:
	"""Les détails d'une occurrence, du HTML déjà échappé, qu'un document autonome ajoute sous son nom."""
	details = entry.get("details")
	if (not isinstance(details, str)) or (details == ""):
		return ""
	return f'<div class="details">{details}</div>'


def _under_the_name(block: Block, colour: str, background: str) -> str:
	"""Ce qu'il y a sous le nom, en haut du bloc : sa couleur quand il y est à l'antenne, sinon son fond estompé
	(https://github.com/dascritch/machincast/issues/715)."""
	if (block.plays != ()) and (block.plays[0][0] == block.start):
		return colour
	return background


def _block(block: Block, place: tuple[str, str, str, str], pattern: str) -> str:
	"""Un bloc à sa place (x, y, largeur, hauteur) : estompé, plein à ses moments à l'antenne, de haut en bas dans les
	heures, de gauche à droite dans la bande, hachuré s'il est sauté, puis son cadre et son texte."""
	x, y, width, height = place
	# La couleur d'un plugin passe par les attributs du SVG, que la feuille de style ne remplace pas : l'intranet
	# n'écrit aucun style dans la page (https://github.com/dascritch/machincast/issues/635).
	colour = block.entry.get("colour")
	classes = ["bloc", block.entry["priority"]]
	fond = fill = stroke = ""
	if colour is not None:
		background = mixed(colour, FOND_SHARE)
		classes.append("colore")
		if readable_text(_under_the_name(block, colour, background)) == WHITE:
			classes.append("texte-clair")
		fond = f' fill="{background}"'
		fill = f' fill="{colour}"'
		stroke = f' stroke="{mixed(colour, FRAME_SHARE, BLACK)}"'
	parts = [
		f'<svg class="{" ".join(classes)}" x="{x}" y="{y}" width="{width}" height="{height}">',
		f'<rect class="fond" width="100%" height="100%"{fond}/>',
	]
	for start, end in block.plays:
		if block.whole_day:
			left, right = _minutes(block.day, start) / MINUTES, _minutes(block.day, end) / MINUTES
			parts.append(
				f'<rect class="antenne" x="{_percent(left)}" width="{_percent(right - left)}" height="100%"{fill}/>'
			)
		else:
			length = (block.end - block.start).total_seconds()
			top = (start - block.start).total_seconds() / length
			bottom = (end - block.start).total_seconds() / length
			parts.append(
				f'<rect class="antenne" y="{_percent(top)}" height="{_percent(bottom - top)}" width="100%"{fill}/>'
			)
	if block.skipped:
		parts.append(f'<rect class="hachures" width="100%" height="100%" fill="url(#{pattern})"/>')
	parts += [
		f'<rect class="cadre" width="100%" height="100%"{stroke}/>',
		f'<foreignObject width="100%" height="100%">{_vevent(block)}</foreignObject>',
		"</svg>",
	]
	return "".join(parts)


def _hatching(identifier: str) -> str:
	return (
		f'<defs><pattern id="{identifier}" width="8" height="8" patternUnits="userSpaceOnUse">'
		'<path d="M0,8 L8,0" stroke="#000000" stroke-opacity="0.35" stroke-width="1.5"/></pattern></defs>'
	)


def _separations(height: str) -> list[str]:
	lines = []
	for index in range(WEEK + 1):
		x = _percent(index / WEEK)
		lines.append(f'<line class="separation" x1="{x}" x2="{x}" y1="0" y2="{height}"/>')
	return lines


def _today_class(day: date, now: datetime) -> str:
	if day == now.date():
		return " aujourdhui"
	return ""


def _header(days: list[date], found: list[Block], now: datetime) -> str:
	"""Le nom des jours, et la bande de la journée entière."""
	by_day: dict[date, list[Block]] = {}
	for block in found:
		if block.whole_day:
			by_day.setdefault(block.day, []).append(block)
	rows = 1
	for day_blocks in by_day.values():
		rows = max(rows, len(day_blocks))
	height = NAME_HEIGHT + rows * LINE_HEIGHT + GAP
	parts = [
		'<div class="entete">',
		'<div class="coin"></div>',
		f'<svg class="noms" width="100%" height="{height}">',
		_hatching("hachures-bande"),
		*_separations("100%"),
	]
	for index, day in enumerate(days):
		for kind, label in (("nom-du-jour", day_title(day)), ("nom-court", short_title(day))):
			parts.append(
				f'<text class="{kind}{_today_class(day, now)}" x="{_percent((index + 0.5) / WEEK)}" y="17" '
				f'text-anchor="middle">{escape(label)}</text>'
			)
		parts.append(f'<g class="bande" aria-label="{escape(day_title(day))}">')
		for rank, block in enumerate(by_day.get(day, [])):
			place = (
				_percent(index / WEEK),
				str(NAME_HEIGHT + rank * LINE_HEIGHT + 1),
				_percent(1 / WEEK),
				str(LINE_HEIGHT - 2),
			)
			parts.append(_block(block, place, "hachures-bande"))
		parts.append("</g>")
	parts += ["</svg>", "</div>"]
	return "\n".join(parts)


def _hours() -> str:
	"""La frise des heures : le milieu de chaque heure sur sa ligne ; « 00:00 », au bord du haut, pend sous la sienne
	(https://github.com/dascritch/machincast/issues/717)."""
	parts = [f'<svg class="heures" width="100%" height="{24 * HOUR_HEIGHT}">']
	for value in range(24):
		baseline = "central"
		if value == 0:
			baseline = "hanging"
		parts.append(
			f'<text class="heure" x="100%" dx="-6" y="{_percent(value / 24)}" dominant-baseline="{baseline}"'
			f' text-anchor="end">{value:02d}:00</text>'
		)
	parts.append("</svg>")
	return "\n".join(parts)


def _day(index: int, day: date, found: list[Block], now: datetime) -> str:
	"""Les blocs des heures d'un jour, côte à côte quand ils se chevauchent."""
	day_blocks = []
	for block in found:
		if (block.day == day) and (not block.whole_day):
			day_blocks.append(block)
	places = columns(day_blocks)
	parts = [f'<g class="jour{_today_class(day, now)}" aria-label="{escape(day_title(day))}">']
	for block in day_blocks:
		column, count = places[block]
		top, bottom = _minutes(day, block.start) / MINUTES, _minutes(day, block.end) / MINUTES
		place = (
			_percent((index + column / count) / WEEK),
			_percent(top),
			_percent(1 / (WEEK * count)),
			_percent(bottom - top),
		)
		parts.append(_block(block, place, "hachures"))
	parts.append("</g>")
	return "\n".join(parts)


def _grid(days: list[date], found: list[Block], now: datetime) -> str:
	"""Les heures de chaque jour, et le trait de l'heure actuelle."""
	parts = [f'<svg class="jours" width="100%" height="{24 * HOUR_HEIGHT}">', _hatching("hachures")]
	for value in range(25):
		y = _percent(value / 24)
		parts.append(f'<line class="trait" x1="0" x2="100%" y1="{y}" y2="{y}"/>')
	parts += _separations("100%")
	for index, day in enumerate(days):
		parts.append(_day(index, day, found, now))
	if now.date() in days:
		index = days.index(now.date())
		y = _percent(_minutes(now.date(), now) / MINUTES)
		parts.append(
			f'<line class="maintenant" x1="{_percent(index / WEEK)}" x2="{_percent((index + 1) / WEEK)}" '
			f'y1="{y}" y2="{y}"/>'
		)
	parts.append("</svg>")
	return "\n".join(parts)


def week(found: list[dict[str, Any]], first: date, now: datetime, *, details: bool = False) -> str:
	"""La semaine de first en grille horaire, telle qu'elle est à now, à l'heure du poste ; avec details, chaque bloc
	dit aussi ses heures et sa priorité."""
	days = []
	for offset in range(WEEK):
		days.append(first + timedelta(days=offset))
	now = now.astimezone()
	found_blocks = blocks(found, first, details=details)
	return "\n".join(
		(
			'<div class="calendrier">',
			_header(days, found_blocks, now),
			f'<div class="defilement" id="grille" data-premiere-heure="{FIRST_HOUR}">',
			_hours(),
			_grid(days, found_blocks, now),
			"</div>",
			"</div>",
		)
	)


EXPORTED = """
/* Un document autonome (https://github.com/dascritch/machincast/issues/715) : la journée entière, sans défilement. */
body { margin: 1rem; }
.calendrier .defilement { max-height: none; overflow: visible; }
.semaine { margin: 0 0 1.5rem; }
.bloc .vevent .details { font-size: 0.72rem; overflow-wrap: anywhere; }
.bloc .vevent .details img { max-height: 32px; }
.bloc .vevent .details a { color: inherit; }
@page { size: A4 landscape; margin: 10mm; }
@media print {
	:root { --fond: #ffffff; --texte: #1f1f1f; --discret: #5f5f5f; --cadre: #d0d0d0; }
	body { margin: 0; }
	h1 { margin: 0 0 3mm; font-size: 14pt; }
	.semaine { break-after: page; break-inside: avoid; margin: 0; }
	.semaine:last-child { break-after: auto; }
	.semaine h2 { margin: 0 0 4mm; }
	.calendrier svg.heures, .calendrier svg.jours { height: 135mm; }
	.calendrier text.nom-du-jour { display: inline; }
	.calendrier text.nom-court { display: none; }
}
"""
"""Ce qu'un document autonome ajoute à la feuille de style de l'intranet."""
OUTSIDE = datetime(1970, 1, 1, tzinfo=UTC)
"""L'heure d'un document autonome : hors de toute semaine, sans jour en gras ni trait de l'heure actuelle."""


@dataclass(frozen=True)
class Exported:
	"""Une session d'un document autonome : son événement, son nom tel qu'écrit (avec ses mentions), sa priorité, son
	début et sa fin, avec leur fuseau ; sa couleur, ou None ; annulée, hachurée ; ses détails, du HTML déjà échappé."""

	event: int
	name: str
	priority: str
	start: datetime
	end: datetime
	colour: str | None = None
	skipped: bool = False
	details: str = ""

	def entry(self) -> dict[str, Any]:
		"""L'occurrence telle que week la dessine : à l'antenne toute sa durée, sauf annulée."""
		on_air = []
		if not self.skipped:
			on_air.append({"start": self.start, "end": self.end})
		return {
			"id": self.event,
			"name": self.name,
			"priority": self.priority,
			"colour": self.colour,
			"start": self.start,
			"end": self.end,
			"on_air": on_air,
			"covered": False,
			"skipped": self.skipped,
			"deleted": False,
			"defined": True,
			"details": self.details,
		}


def weeks(
	sessions: list[Exported],
	first: date,
	last: date,
	heading: Callable[[date], str],
	*,
	details: bool = False,
) -> list[tuple[str, str]]:
	"""Les semaines qui touchent les jours du premier au dernier, du lundi au dimanche, chacune son titre
	(heading(lundi)) et sa grille, avec les sessions de ces jours seulement."""
	entries = []
	for session in sessions:
		if first <= session.start.date() <= last:
			entries.append(session.entry())
	found = []
	start = first - timedelta(days=first.weekday())
	while start <= last:
		found.append((heading(start), week(entries, start, OUTSIDE, details=details)))
		start += timedelta(days=WEEK)
	return found


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
IMAGE_HEIGHT = 32
"""La hauteur, en pixels, d'une image de métadonnées sous un nom."""


def metadata_html(value: str) -> str:
	"""Une valeur de métadonnées en HTML (https://github.com/dascritch/machincast/issues/649) : un lien, une adresse
	e-mail, une image du poste, sinon un texte."""
	escaped = escape(value)
	if (value.startswith("http://")) or (value.startswith("https://")):
		return f'<a href="{escaped}">{escaped}</a>'
	if ("@" in value) and (" " not in value) and (not value.startswith("/")):
		return f'<a href="mailto:{escaped}">{escaped}</a>'
	if (value.startswith("/")) and (Path(value).suffix.lower() in IMAGE_SUFFIXES):
		return f'<img src="{escape(Path(value).as_uri())}" height="{IMAGE_HEIGHT}">'
	return escaped


def stylesheet() -> str:
	"""La feuille de style de l'intranet, et ce qu'y ajoute un document autonome."""
	css = resources.files("machincast.webserver").joinpath("static", "intranet.css").read_text(encoding="utf-8")
	return css + EXPORTED


def document(title: str, weeks: list[tuple[str, str]], language: str) -> str:
	"""Un document HTML autonome, sans script : le titre, puis chaque semaine, son titre et sa grille horaire
	(week, rendue à OUTSIDE)."""
	sections = []
	for heading, grid in weeks:
		sections.append(f'<section class="semaine"><h2>{escape(heading)}</h2>\n{grid}\n</section>')
	body = "\n".join(sections)
	return (
		f'<!DOCTYPE html>\n<html lang="{escape(language)}"><head><meta charset="utf-8">'
		f"<title>{escape(title)}</title><style>{stylesheet()}</style></head>\n"
		f"<body><h1>{escape(title)}</h1>\n{body}\n</body></html>\n"
	)

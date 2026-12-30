"""La semaine de la page /calendar en grille horaire, comme le calendrier de l'interface
(https://github.com/dascritch/machincast/issues/580, machincast.interface.calendar).

- Une colonne par jour, du premier jour de la semaine au dernier, chacune sa section (https://github.com/dascritch/machincast/issues/758) :
  la feuille de style les range côte à côte, ou n'en montre qu'une, aujourd'hui sur un écran étroit, ou celle que désigne
  l'ancre de l'adresse (« #jour-3 ») sans script ni nouvelle requête ; lundi ou dimanche selon [grid] first_day
  (https://github.com/dascritch/machincast/issues/762), de 0 h à 24 h, ou, pour la page /calendar, de l'heure où
  commence un jour, [grid] day_start, à la même heure le lendemain (https://github.com/dascritch/machincast/issues/787) ;
  les heures à gauche ; aujourd'hui en gras, et l'heure actuelle d'un trait rouge, ceux du jour du calendrier. La
  grille montre 12 heures dans sa hauteur, et défile ; le script (static/intranet.js) l'ouvre à 07:00 (FIRST_HOUR). Le
  début d'un jour n'est que d'affichage : un bloc garde ses heures, en hCalendar comme dans son infobulle.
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

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from importlib import resources
from pathlib import Path
from typing import Any

from markupsafe import Markup

from machincast.i18n import _
from machincast.shared import week as first_day
from machincast.shared.colours import BLACK, WHITE, mixed, readable_text
from machincast.shared.grid import DAY_NAMES, RANKS, Priority
from machincast.shared.side_by_side import columns
from machincast.webserver import rendering
from machincast.webserver.calendar import (
	ONE_DAY,
	PRIORITIES,
	WEEK,
	day_title,
	end_hour,
	hour,
	label,
	midnight,
	opening,
	timing,
)

HOUR_HEIGHT = 48
"""Pixels d'une heure de la grille."""
FIRST_HOUR = 7
"""L'heure en haut de la grille à l'ouverture de la page, comme dans l'interface ; le script y fait défiler la grille."""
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
	day_start: int = field(default=0, compare=False, hash=False)
	"""L'heure où commence son jour (https://github.com/dascritch/machincast/issues/787)."""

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


def blocks(found: list[dict[str, Any]], first: date, *, details: bool = False, day_start: int = 0) -> list[Block]:
	"""Les blocs de la semaine de first : une occurrence qui passe le début d'un jour, minuit ou day_start, en donne un
	par jour qu'elle touche ; avec details, leur texte dit aussi leurs heures et leur priorité."""
	found_blocks = []
	for ordinal, entry in enumerate(found):
		whole_day = entry["end"] - entry["start"] >= ONE_DAY
		for offset in range(WEEK):
			day = first + timedelta(days=offset)
			start, end = (
				max(entry["start"], opening(day, day_start)),
				min(entry["end"], opening(day + ONE_DAY, day_start)),
			)
			if start < end:
				found_blocks.append(
					Block(ordinal, day, start, end, _plays(entry, start, end), whole_day, entry, details, day_start)
				)
	return sorted(
		found_blocks, key=lambda b: (b.day, b.start, RANKS[Priority(b.entry["priority"])], b.entry["id"], b.ordinal)
	)


def _minutes(day: date, moment: datetime, day_start: int = 0) -> float:
	"""Les minutes de moment depuis le début de day, à day_start, à l'heure murale du poste : 1440 pour la fin du jour,
	même un jour de changement d'heure."""
	if moment >= opening(day + ONE_DAY, day_start):
		return MINUTES
	local = moment.astimezone()
	return (local.hour * 60 + local.minute + local.second / 60 - day_start * 60) % MINUTES


def short_title(day: date) -> str:
	"""Le nom court d'un jour, sur un écran étroit : « mer. 18/11 »."""
	return _("{weekday}. {day:02d}/{month:02d}").format(
		weekday=DAY_NAMES[day.weekday()][:3], day=day.day, month=day.month
	)


def _day_caption(day: date, *, dated: bool, short: bool = False) -> str:
	"""Le nom d'un jour en tête de sa colonne : « lundi 30/11 », ou « mer. 18/11 » sur un écran étroit ; « lundi » et
	« mer. » dans la semaine type, qui n'a pas de dates."""
	if dated:
		if short:
			return short_title(day)
		return day_title(day)
	name = DAY_NAMES[day.weekday()]
	if short:
		return f"{name[:3]}."
	return name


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


def _hours(block: Block) -> dict[str, str] | None:
	"""Les heures d'un bloc, seulement à la demande (Block.details) : l'infobulle les donne toujours
	(https://github.com/dascritch/machincast/issues/717)."""
	if not block.details:
		return None
	return timing(block.start, block.end)


def _text_classes(block: Block) -> str:
	classes = ["vevent", "h-event", block.entry["priority"]]
	if block.faded:
		classes.append("couvert")
	if block.skipped:
		classes.append("saute")
	return " ".join(classes)


def _under_the_name(block: Block, colour: str, background: str) -> str:
	"""Ce qu'il y a sous le nom, en haut du bloc : sa couleur quand il y est à l'antenne, sinon son fond estompé
	(https://github.com/dascritch/machincast/issues/715)."""
	if (block.plays != ()) and (block.plays[0][0] == block.start):
		return colour
	return background


def _on_air(block: Block) -> list[tuple[str, str]]:
	"""Ses moments à l'antenne, chacun son début et sa longueur dans le bloc : de gauche à droite dans la bande, de
	haut en bas dans les heures."""
	found = []
	for start, end in block.plays:
		if block.whole_day:
			left = _minutes(block.day, start, block.day_start) / MINUTES
			right = _minutes(block.day, end, block.day_start) / MINUTES
			found.append((_percent(left), _percent(right - left)))
		else:
			length = (block.end - block.start).total_seconds()
			top = (start - block.start).total_seconds() / length
			bottom = (end - block.start).total_seconds() / length
			found.append((_percent(top), _percent(bottom - top)))
	return found


def _drawn(block: Block, place: tuple[str, str, str, str], pattern: str) -> dict[str, Any]:
	"""Un bloc à sa place (x, y, largeur, hauteur), pour la macro block de hour_grid.html.jinja : estompé, plein à ses
	moments à l'antenne, hachuré s'il est sauté, puis son cadre et son texte."""
	x, y, width, height = place
	# La couleur d'un plugin passe par les attributs du SVG, que la feuille de style ne remplace pas : l'intranet
	# n'écrit aucun style dans la page (https://github.com/dascritch/machincast/issues/635).
	colour = block.entry.get("colour")
	classes = ["bloc", block.entry["priority"]]
	background = frame = ""
	if colour is not None:
		background = mixed(colour, FOND_SHARE)
		frame = mixed(colour, FRAME_SHARE, BLACK)
		classes.append("colore")
		if readable_text(_under_the_name(block, colour, background)) == WHITE:
			classes.append("texte-clair")
	return {
		"classes": " ".join(classes),
		"x": x,
		"y": y,
		"width": width,
		"height": height,
		"colour": colour,
		"background": background,
		"frame": frame,
		"whole_day": block.whole_day,
		"on_air": _on_air(block),
		"skipped": block.skipped,
		"pattern": pattern,
		"text_classes": _text_classes(block),
		"tooltip": tooltip(block).split("\n"),
		"entry": block.entry,
		"hours": _hours(block),
		"label": label(block.entry),
		"metadata": _metadata(block.entry),
		"link": block.entry.get("link", ""),
	}


def _metadata(entry: dict[str, Any]) -> list[dict[str, str]]:
	"""Les valeurs de métadonnées d'une occurrence, qu'un document autonome écrit sous son nom ; dans un bloc qui est un
	lien, ses liens et ses adresses e-mail s'écrivent en texte : un lien n'en contient pas d'autre
	(https://github.com/dascritch/machincast/issues/761)."""
	found = []
	for value in entry.get("metadata", ()):
		written = metadata_value(value)
		if (entry.get("link", "") != "") and (written["kind"] in ("link", "mail")):
			written["kind"] = "text"
		found.append(written)
	return found


def _grid_day(moment: datetime, day_start: int) -> date:
	"""Le jour du calendrier où tombe un moment : à 2 h 30, la veille, quand un jour commence à 4 h."""
	return (moment.astimezone() - timedelta(hours=day_start)).date()


def _today_class(day: date, now: datetime, day_start: int) -> str:
	if day == _grid_day(now, day_start):
		return " aujourdhui"
	return ""


def _band_height(found: list[Block]) -> int:
	"""La hauteur de la bande de la journée entière, à son jour le plus chargé."""
	by_day: dict[date, int] = {}
	for block in found:
		if block.whole_day:
			by_day[block.day] = by_day.get(block.day, 0) + 1
	rows = max([1, *by_day.values()])
	return rows * LINE_HEIGHT + GAP


def _band(day: date, found: list[Block], pattern: str) -> list[dict[str, Any]]:
	"""Les blocs de la journée entière d'un jour, l'un sous l'autre, sur toute la largeur de sa colonne."""
	drawn = []
	rank = 0
	for block in found:
		if (block.whole_day) and (block.day == day):
			place = (_percent(0), str(rank * LINE_HEIGHT + 1), _percent(1), str(LINE_HEIGHT - 2))
			drawn.append(_drawn(block, place, pattern))
			rank += 1
	return drawn


def _day_blocks(day: date, found: list[Block], pattern: str) -> list[dict[str, Any]]:
	"""Les blocs des heures d'un jour, côte à côte quand ils se chevauchent, en parts de la largeur de sa colonne."""
	day_blocks = []
	for block in found:
		if (block.day == day) and (not block.whole_day):
			day_blocks.append(block)
	places = columns(day_blocks)
	drawn = []
	for block in day_blocks:
		column, count = places[block]
		share = 1 / count
		if (count == 1) and (block.entry.get("share") is not None):
			share = float(block.entry["share"])
		top = _minutes(day, block.start, block.day_start) / MINUTES
		bottom = _minutes(day, block.end, block.day_start) / MINUTES
		place = (_percent(column / count), _percent(top), _percent(share), _percent(bottom - top))
		drawn.append(_drawn(block, place, pattern))
	return drawn


def _hour_labels(day_start: int = 0) -> list[dict[str, str]]:
	"""La frise des heures, depuis le début d'un jour, « 04:00 » en haut quand il commence à 4 h
	(https://github.com/dascritch/machincast/issues/787) : le milieu de chaque heure sur sa ligne ; la première, au bord
	du haut, pend sous la sienne (https://github.com/dascritch/machincast/issues/717)."""
	found = []
	for value in range(24):
		baseline = "central"
		if value == 0:
			baseline = "hanging"
		clock = f"{(value + day_start) % 24:02d}"
		found.append({"y": _percent(value / 24), "baseline": baseline, "label": f"{clock}:00", "hour": clock})
	return found


def _now_line(day: date, now: datetime, day_start: int = 0) -> str | None:
	"""La place du trait de l'heure actuelle dans la colonne d'un jour, quand c'est son jour du calendrier."""
	if day != _grid_day(now, day_start):
		return None
	return _percent(_minutes(day, now, day_start) / MINUTES)


def _opening_day(days: list[date], now: datetime, day_start: int) -> int:
	"""Le rang du jour que montre d'abord un écran étroit : aujourd'hui, ou à défaut le premier jour."""
	today = _grid_day(now, day_start)
	if today in days:
		return days.index(today)
	return 0


def _links(rank: int, ident: str, before: str | None, after: str | None) -> tuple[str | None, str | None]:
	"""Les liens du jour précédent et du suivant : l'ancre de l'autre jour de la semaine, ou l'adresse que donne la page
	pour le dernier jour de la semaine d'avant, et le premier de celle d'après."""
	previous, following = before, after
	if rank > 0:
		previous = f"#{ident}jour-{rank}"
	if rank < WEEK - 1:
		following = f"#{ident}jour-{rank + 2}"
	return previous, following


def week(
	found: list[dict[str, Any]],
	first: date,
	now: datetime,
	*,
	details: bool = False,
	day_start: int = 0,
	dated: bool = True,
	ident: str = "",
	before: str | None = None,
	after: str | None = None,
) -> str:
	"""La semaine de first en grille horaire, telle qu'elle est à now, à l'heure du poste ; avec details, chaque bloc
	dit aussi ses heures et sa priorité ; ses jours commencent à day_start, minuit par défaut
	(https://github.com/dascritch/machincast/issues/787) ; sans dated, la semaine type, ses jours n'ont que leur nom
	(https://github.com/dascritch/machincast/issues/817). Chaque jour est une colonne à lui, que la feuille de style
	range côte à côte, ou seul (https://github.com/dascritch/machincast/issues/758) ; ident préfixe les identifiants de la
	grille, quand une page en a plusieurs ; before et after sont les liens du jour précédent du premier jour et du suivant
	du dernier, sans eux ces jours n'ont pas ce lien. Du gabarit hour_grid.html.jinja
	(https://github.com/dascritch/machincast/issues/736)."""
	days = []
	for offset in range(WEEK):
		days.append(first + timedelta(days=offset))
	now = now.astimezone()
	found_blocks = blocks(found, first, details=details, day_start=day_start)
	opening_rank = _opening_day(days, now, day_start)
	day_list = []
	for rank, day in enumerate(days):
		previous, following = _links(rank, ident, before, after)
		day_list.append(
			{
				"rank": rank + 1,
				"identifier": f"{ident}jour-{rank + 1}",
				"title": _day_caption(day, dated=dated),
				"short": _day_caption(day, dated=dated, short=True),
				"today": _today_class(day, now, day_start),
				"opening": rank == opening_rank,
				"previous": previous,
				"following": following,
				"band": _band(day, found_blocks, f"{ident}hachures-bande-{rank + 1}"),
				"blocks": _day_blocks(day, found_blocks, f"{ident}hachures-{rank + 1}"),
				"now": _now_line(day, now, day_start),
			}
		)
	lines = []
	for value in range(25):
		lines.append(_percent(value / 24))
	opening_text = _("First day")
	if day_list[opening_rank]["today"] != "":
		opening_text = _("Today")
	band_height = _band_height(found_blocks)
	return rendering.render(
		"hour_grid.html.jinja",
		identifier=f"{ident}semaine",
		prefix=ident,
		texts={
			"previous": _("← Previous day"),
			"week": _("Whole week"),
			"following": _("Next day →"),
			"opening": opening_text,
		},
		opening=day_list[opening_rank],
		band_height=band_height,
		grid_height=24 * HOUR_HEIGHT,
		# La grille s'ouvre toujours sur 07:00, à sa place depuis le début du jour.
		first_hour=(FIRST_HOUR - day_start) % 24,
		days=day_list,
		hours=_hour_labels(day_start),
		lines=lines,
	).rstrip("\n")


EXPORTED = """
/* Un document autonome (https://github.com/dascritch/machincast/issues/715) : la journée entière, sans défilement. */
body { margin: 1rem; }
.calendrier { max-height: none; overflow: visible; }
.semaine { margin: 0 0 1.5rem; }
.bloc .vevent .details { font-size: 0.72rem; overflow-wrap: anywhere; }
.bloc .vevent .details img { max-height: 32px; }
.bloc .vevent .details a { color: inherit; }
/* Le bloc d'une émission qui a une adresse en est le lien (https://github.com/dascritch/machincast/issues/761) : la
main au survol, et son cadre épaissi au survol comme au clavier. */
a.lien { cursor: pointer; }
a.lien:hover .bloc .cadre, a.lien:focus-visible .bloc .cadre { stroke: var(--texte); stroke-width: 4; }
a.lien:focus-visible { outline: none; }
@page { size: A4 landscape; margin: 10mm; }
@media print {
	:root { --fond: #ffffff; --texte: #1f1f1f; --discret: #5f5f5f; --cadre: #d0d0d0; }
	body { margin: 0; }
	h1 { margin: 0 0 3mm; font-size: 14pt; }
	.semaine { break-after: page; break-inside: avoid; margin: 0; }
	.semaine:last-child { break-after: auto; }
	.semaine h2 { margin: 0 0 4mm; }
	.bloc .vevent { font-size: 0.62rem; }
	.bloc .vevent .category, .bloc .vevent .remarque, .bloc .vevent .details { font-size: 0.56rem; }
	.calendrier svg.heures, .calendrier svg.jours { height: 135mm; }
}
"""
"""Ce qu'un document autonome ajoute à la feuille de style de l'intranet."""
OUTSIDE = datetime(1970, 1, 1, tzinfo=UTC)
"""L'heure d'un document autonome : hors de toute semaine, sans jour en gras ni trait de l'heure actuelle."""


@dataclass(frozen=True)
class Exported:
	"""Une session d'un document autonome : son événement, son nom tel qu'écrit (avec ses mentions), sa priorité, son
	début et sa fin, avec leur fuseau ; sa couleur, ou None ; annulée, hachurée ; les valeurs de métadonnées à écrire
	sous son nom (https://github.com/dascritch/machincast/issues/649), chacune un lien, une adresse e-mail, une image du
	poste ou un texte (metadata_value) ; l'adresse de sa page, dont son bloc entier est le lien
	(https://github.com/dascritch/machincast/issues/761), vide sans elle, et ignorée si ce n'en est pas une (web_address)."""

	event: int
	name: str
	priority: str
	start: datetime
	end: datetime
	colour: str | None = None
	skipped: bool = False
	metadata: tuple[str, ...] = ()
	link: str = ""
	share: float | None = None
	"""La part de la largeur de son créneau que prend son bloc quand il y est seul, 0.5 pour la moitié ; None, toute
	(https://github.com/dascritch/machincast/issues/856)."""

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
			"metadata": self.metadata,
			"link": web_address(self.link),
			"share": self.share,
		}


def weeks(
	sessions: list[Exported],
	first: date,
	last: date,
	heading: Callable[[date], str],
	*,
	details: bool = False,
	day_start: int | None = None,
) -> list[tuple[str, str]]:
	"""Les semaines qui touchent les jours du premier au dernier, du premier jour de la semaine réglé au dernier
	(https://github.com/dascritch/machincast/issues/762), chacune son titre (heading(premier jour)) et sa grille, avec
	les sessions de ces jours seulement : celles qui touchent la période du début du premier jour à celui qui suit le
	dernier. Les jours commencent à day_start, par défaut l'heure réglée par [grid] day_start de ce binaire
	(https://github.com/dascritch/machincast/issues/817)."""
	hour = first_day.day_start()
	if day_start is not None:
		hour = day_start
	period = (opening(first, hour), opening(last + ONE_DAY, hour))
	entries = []
	for session in sessions:
		if (session.end > period[0]) and (session.start < period[1]):
			entries.append(session.entry())
	found: list[tuple[str, str]] = []
	start = first_day.start(first)
	while start <= last:
		grid = week(entries, start, OUTSIDE, details=details, day_start=hour, ident=f"s{len(found) + 1}-")
		found.append((heading(start), grid))
		start += timedelta(days=WEEK)
	return found


def typical_week(
	sessions: list[Exported], first: date, heading: str, *, details: bool = False, day_start: int | None = None
) -> list[tuple[str, str]]:
	"""La semaine type, en une seule grille : les sessions sur les sept jours de la semaine de first, que seuls les noms
	des jours distinguent, sous ce titre (https://github.com/dascritch/machincast/issues/817). Les jours commencent à
	day_start, par défaut l'heure réglée par [grid] day_start de ce binaire."""
	hour = first_day.day_start()
	if day_start is not None:
		hour = day_start
	entries = []
	for session in sessions:
		entries.append(session.entry())
	return [(heading, week(entries, first_day.start(first), OUTSIDE, details=details, day_start=hour, dated=False))]


IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg")
IMAGE_HEIGHT = 32
"""La hauteur, en pixels, d'une image de métadonnées sous un nom."""


WEB_ADDRESS = re.compile(r"^https?://[^\s\"'<>]+$")
"""Une adresse web, http:// ou https://, sans espace ni caractère qui la couperait."""


def web_address(value: str) -> str:
	"""La valeur, si c'est une adresse web http:// ou https:// ; vide sinon, sans erreur
	(https://github.com/dascritch/machincast/issues/761)."""
	if WEB_ADDRESS.match(value.strip()) is None:
		return ""
	return value.strip()


def metadata_value(value: str) -> dict[str, str]:
	"""Une valeur de métadonnées, pour la macro metadata de metadata.html.jinja : un lien, une adresse e-mail, une image
	du poste, sinon un texte."""
	found = {"kind": "text", "text": value, "uri": "", "height": str(IMAGE_HEIGHT)}
	if (value.startswith("http://")) or (value.startswith("https://")):
		found["kind"] = "link"
		return found
	if ("@" in value) and (" " not in value) and (not value.startswith("/")):
		found["kind"] = "mail"
		return found
	if (value.startswith("/")) and (Path(value).suffix.lower() in IMAGE_SUFFIXES):
		found["kind"] = "image"
		found["uri"] = Path(value).as_uri()
	return found


def metadata_html(value: str) -> Markup:
	"""Une valeur de métadonnées en HTML, de la macro metadata de metadata.html.jinja
	(https://github.com/dascritch/machincast/issues/649) : un lien, une adresse e-mail, une image du poste, sinon un
	texte."""
	macro = rendering.environment().get_template("metadata.html.jinja").module.metadata  # type: ignore[attr-defined]
	return Markup(macro(metadata_value(value)))


def stylesheet() -> str:
	"""La feuille de style de l'intranet, et ce qu'y ajoute un document autonome."""
	css = resources.files("machincast.webserver").joinpath("static", "intranet.css").read_text(encoding="utf-8")
	return css + EXPORTED


def document(title: str, weeks: list[tuple[str, str]], language: str) -> str:
	"""Un document HTML autonome, sans script : le titre, puis chaque semaine, son titre et sa grille horaire
	(week, rendue à OUTSIDE) ; du gabarit hour_grid_document.html.jinja
	(https://github.com/dascritch/machincast/issues/736)."""
	sections = []
	for heading, grid in weeks:
		sections.append((heading, rendering.html(grid)))
	return rendering.render(
		"hour_grid_document.html.jinja",
		title=title,
		weeks=sections,
		document_language=language,
		stylesheet=rendering.html(stylesheet()),
	)

"""Les modèles de documents que propose « Ajouter un document… » (https://github.com/dascritch/machincast/issues/303).

Chacun un document prêt à adapter : son nom de fichier, son type de contenu et son template. Les deux modèles de la grille
rendent les émissions et les spéciaux à venir, grid(), pour une publication déclenchée par la grille : un calendrier
iCalendar, auquel un agenda d'ordiphone, Nextcloud ou Google Agenda s'abonnent par son adresse, et un tableau HTML, chaque
ligne à la couleur de l'émission quand un plugin la donne, comme celui des couleurs des émissions
(https://github.com/dascritch/machincast/issues/628).
"""

from dataclasses import dataclass

from machincast_push.model import Document
from machincast_push.texts import t

ON_AIR_XML = """<?xml version="1.0" encoding="UTF-8"?>
<onair>
	<event>{{ event(0).name | xml }}</event>
	<title>{{ title(0).name | xml }}</title>
	<next>{{ title(-1).name | xml }}</next>
</onair>
"""
GRID_ICS = """BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//MachinCast//push//FR
CALSCALE:GREGORIAN
METHOD:PUBLISH
X-WR-CALNAME:{{ channel | ics }}
{% for show in grid() %}BEGIN:VEVENT
UID:{{ show.uid }}
DTSTAMP:{{ now | ics_date }}
DTSTART:{{ show.start | ics_date }}
DTEND:{{ show.end | ics_date }}
SUMMARY:{{ show.name | ics }}{% if show.rerun %} (rediffusion du {{ show.rerun | short_date }}){% endif %}
END:VEVENT
{% endfor %}END:VCALENDAR
"""
GRID_HTML = """<table class="grille">
	<thead><tr><th>Jour</th><th>Début</th><th>Fin</th><th>Émission</th></tr></thead>
	<tbody>
{% for show in grid() %}		<tr{% if show.colour %} style="background-color: {{ show.colour }}; color: {{ show.text_colour }}"{% endif %}><td>{{ show.start | date }}</td><td>{{ show.start | hour }}</td><td>{{ show.end | hour }}</td><td>{{ show.name | xml }}{% if show.rerun %} (rediffusion du {{ show.rerun | short_date }}){% endif %}</td></tr>
{% endfor %}	</tbody>
</table>
"""


GRID_HOURS = """{{ hour_grid() }}
"""
"""La grille horaire de l'agenda de l'intranet, aux couleurs des émissions (https://github.com/dascritch/machincast/issues/715) :
hour_grid("podcast") écrit sous chaque nom la valeur de ce champ de métadonnées."""


@dataclass(frozen=True)
class Example:
	"""Un modèle : son nom, en anglais, traduit à l'affichage, et le document qu'il ajoute."""

	label: str
	document: Document


EXAMPLES = (
	Example("On air, in XML", Document(filename="onair.xml", template=ON_AIR_XML)),
	Example("Grid, in iCalendar", Document(filename="grille.ics", template=GRID_ICS, content_type="text/calendar")),
	Example(
		"Grid, in HTML",
		Document(filename="grille.html", template=GRID_HTML, content_type="text/html; charset=utf-8"),
	),
	Example(
		"Grid, in hour grid (HTML)",
		Document(filename="grille_horaire.html", template=GRID_HOURS, content_type="text/html; charset=utf-8"),
	),
)


def example(label: str) -> Example | None:
	"""Le modèle de ce nom, en anglais ou traduit ; None s'il n'y en a pas."""
	for found in EXAMPLES:
		if label in (found.label, t(found.label)):
			return found
	return None

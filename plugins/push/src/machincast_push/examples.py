"""Les modèles de documents que propose « Ajouter un document… » (https://github.com/dascritch/machincast/issues/303).

Chacun un document prêt à adapter : son nom de fichier, son type de contenu et son template. Les deux modèles de la grille
rendent les émissions et les spéciaux à venir, grid(), pour une publication déclenchée par la grille : un calendrier
iCalendar, auquel un agenda d'ordiphone, Nextcloud ou Google Agenda s'abonnent par son adresse, et un tableau HTML, chaque
ligne à la couleur de l'émission quand un plugin la donne, comme celui des couleurs des émissions
(https://github.com/dascritch/machincast/issues/628).

Les modèles sont des fichiers, dans document_models/ (https://github.com/dascritch/machincast/issues/736).
"""

from dataclasses import dataclass
from importlib import resources

from machincast_push.model import Document
from machincast_push.texts import t

MODELS = "document_models"
"""Le répertoire des modèles, dans le paquet du plugin : chacun un template, tel que l'utilisateur l'adaptera
(https://github.com/dascritch/machincast/issues/736)."""


def _model(name: str) -> str:
	"""Le template d'un modèle, lu dans MODELS."""
	return resources.files("machincast_push").joinpath(MODELS, name).read_text(encoding="utf-8")


ON_AIR_XML = _model("onair.xml.jinja")
MESSAGE = _model("message.txt.jinja")
"""L'émission à l'antenne et ses heures, pour un e-mail ou un réseau social ; vide, donc jamais publié, sans événement
(https://github.com/dascritch/machincast/issues/1152)."""
INCIDENTS_SUBJECT = _model("incidents_objet.txt.jinja")
INCIDENTS = _model("incidents.txt.jinja")
"""L'objet et le texte d'un message d'incidents (https://github.com/dascritch/machincast/issues/687)."""
END_SUBJECT = _model("fin_objet.txt.jinja")
"""L'objet de celui qui dit leur fin (https://github.com/dascritch/machincast/issues/395) ; son texte est le même."""
REPORT_SUBJECT = _model("bilan_objet.txt.jinja")
REPORT = _model("bilan.txt.jinja")
"""L'objet et le texte du bilan quotidien des incidents (https://github.com/dascritch/machincast/issues/688)."""
GRID_ICS = _model("grille.ics.jinja")
GRID_HTML = _model("grille.html.jinja")
GRID_HOURS = _model("grille_horaire.html.jinja")
"""La grille horaire de l'agenda de l'intranet, aux couleurs des émissions (https://github.com/dascritch/machincast/issues/715) :
hour_grid("podcast") écrit sous chaque nom la valeur de ce champ de métadonnées, et hour_grid(link="site") fait du bloc
d'une émission le lien de l'adresse que donne ce champ (https://github.com/dascritch/machincast/issues/761)."""


@dataclass(frozen=True)
class Example:
	"""Un modèle : son nom, en anglais, traduit à l'affichage, et le document qu'il ajoute."""

	label: str
	document: Document


def _message(filename: str, template: str) -> Document:
	return Document(filename=filename, template=template, content_type="text/plain; charset=utf-8")


SUBJECT_OF_INCIDENTS = _message("subject.txt", INCIDENTS_SUBJECT)
TEXT_OF_INCIDENTS = _message("incidents.txt", INCIDENTS)
SUBJECT_OF_END = _message("subject.txt", END_SUBJECT)
SUBJECT_OF_REPORT = _message("subject.txt", REPORT_SUBJECT)
TEXT_OF_REPORT = _message("bilan.txt", REPORT)
EXAMPLES = (
	Example("On air, in XML", Document(filename="onair.xml", template=ON_AIR_XML)),
	Example("Show on air, in a message", _message("message.txt", MESSAGE)),
	Example("Incidents, the subject of the e-mail", SUBJECT_OF_INCIDENTS),
	Example("Incidents, the text of the message", TEXT_OF_INCIDENTS),
	Example("End of an incident, the subject of the e-mail", SUBJECT_OF_END),
	Example("Report of the incidents, the subject of the e-mail", SUBJECT_OF_REPORT),
	Example("Report of the incidents, the text of the message", TEXT_OF_REPORT),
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

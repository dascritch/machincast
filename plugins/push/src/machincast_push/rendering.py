"""Le rendu des templates des documents d'une publication (https://github.com/dascritch/machincast/issues/123).

Un template Jinja2, rendu dans un bac à sable (jinja2.sandbox) : il ne lit que l'antenne, sans accès aux attributs
internes de Python. Une variable inconnue est une erreur ; un champ vide, ou d'un rang inconnu, se rend vide.

Balises : event(rang) et title(rang), 0 pour celui en cours, -1 pour le suivant, 1 pour le précédent
(machincast_push.antenna), chacun avec name, public_name, internal_name, artist, title, start, end et duration ;
incidents(), ceux d'une publication d'incidents, chacun avec at, level, kind et message (https://github.com/dascritch/machincast/issues/687) ;
now, l'heure du rendu ; channel, le nom de la publication.

Filtres, en plus de ceux de Jinja2 : xml, le texte échappé pour XML et HTML, selon l'échappement du document (aucun ;
minimal, « & », « < », « > » et « " » seuls, par défaut ; étendu, avec « ' » et chaque caractère hors de l'ASCII en entité
numérique, https://github.com/dascritch/machincast/issues/826) ; json, le texte en chaîne JSON, guillemets
compris ; charset("iso-8859-15"), le texte réduit à ce jeu de caractères, chaque caractère absent remplacé par « ? » ;
hour, l'heure « 07:00 » ; iso, l'heure en ISO 8601 ; date, le jour « 2026-12-01 » ; short_date, le jour dans la langue de
MachinCast, « 01/12/2026 » en français.

render_document rend un document d'une publication : le texte du template, encodé dans l'encodage du document, ou, pour
un document « file », le fichier du poste dont le template donne le chemin absolu, lu tel quel, LONGEST_FILE au plus,
par exemple l'image de l'émission en cours : /srv/images/{{ event(0).internal_name }}.jpg.
"""

import codecs
import functools
import json
import traceback
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from jinja2 import StrictUndefined, TemplateError, TemplateSyntaxError
from jinja2.sandbox import SandboxedEnvironment

from machincast.i18n import short_date
from machincast_push import charsets
from machincast_push.antenna import Antenna
from machincast_push.model import EXTENDED_ESCAPING, FILE, MINIMAL_ESCAPING, NO_ESCAPING, Document, Publication
from machincast_push.texts import t

TEMPLATE_NAME = "<template>"
"""Le nom que Jinja2 donne, dans la pile d'une erreur, à un template sans fichier."""


class RenderingError(Exception):
	"""Un template qui ne se rend pas : sa ligne, quand Jinja2 la connaît, et sa raison."""

	def __init__(self, line: int | None, reason: str) -> None:
		self.line = line
		self.reason = reason
		message = reason
		if line is not None:
			message = t("line {line}: {reason}").format(line=line, reason=reason)
		super().__init__(message)


def _finalize(value: object) -> object:
	if value is None:
		return ""
	return value


MINIMAL_ENTITIES = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}
"""Les quatre symboles que XML demande d'échapper dans un texte et dans la valeur d'un attribut."""
EXTENDED_ENTITIES = {**MINIMAL_ENTITIES, "'": "&#39;"}


def xml(value: object, escaping: str = MINIMAL_ESCAPING) -> str:
	"""Le texte échappé pour XML et HTML : aucun, minimal (« & », « < », « > » et « " ») ou étendu (de plus, « ' » et
	chaque caractère hors de l'ASCII en entité numérique)."""
	text = str(_finalize(value))
	if escaping == NO_ESCAPING:
		return text
	entities = MINIMAL_ENTITIES
	if escaping == EXTENDED_ESCAPING:
		entities = EXTENDED_ENTITIES
	text = "".join(entities.get(character, character) for character in text)
	if escaping == EXTENDED_ESCAPING:
		return text.encode("ascii", errors="xmlcharrefreplace").decode("ascii")
	return text


def json_text(value: object) -> str:
	return json.dumps(str(_finalize(value)), ensure_ascii=False)


def charset(value: object, name: str) -> str:
	"""Le texte réduit au jeu de caractères, chaque caractère absent remplacé par « ? » ; un jeu inconnu est une erreur."""
	codecs.lookup(name)
	return str(_finalize(value)).encode(name, errors="replace").decode(name)


def hour(value: object) -> str:
	if isinstance(value, datetime):
		return f"{value.astimezone():%H:%M}"
	return ""


def iso(value: object) -> str:
	if isinstance(value, datetime):
		return value.isoformat()
	return ""


def day(value: object) -> str:
	if isinstance(value, datetime):
		return value.astimezone().date().isoformat()
	return ""


def short(value: object) -> str:
	"""Le jour dans la langue de MachinCast : « 02/12/2026 » en français, « 2026-12-02 » en anglais."""
	if isinstance(value, datetime):
		return short_date(value.astimezone().date())
	return ""


def ics(value: object) -> str:
	"""Le texte échappé pour une valeur iCalendar (RFC 5545) : « \\ », « ; », « , » et les retours à la ligne."""
	text = str(_finalize(value))
	for character, escaped in (("\\", "\\\\"), (";", "\\;"), (",", "\\,"), ("\r\n", "\\n"), ("\n", "\\n")):
		text = text.replace(character, escaped)
	return text


def ics_date(value: object) -> str:
	"""Une heure iCalendar, en UTC : 20261201T060000Z."""
	if isinstance(value, datetime):
		return f"{value.astimezone(UTC):%Y%m%dT%H%M%SZ}"
	return ""


CALENDAR = "text/calendar"
FOLD = 75
"""La plus longue ligne d'un document iCalendar, en octets, avant de la plier (RFC 5545, 3.1)."""


def fold(text: str) -> str:
	"""Un document iCalendar tel que le veut la RFC 5545 : chaque ligne finie par CRLF, et pliée à FOLD octets, sa suite
	commençant par une espace, sans couper un caractère."""
	lines = []
	for line in text.replace("\r\n", "\n").split("\n"):
		if line != "":
			current = ""
			for character in line:
				if len((current + character).encode("utf-8")) > FOLD:
					lines.append(current)
					current = " "
				current += character
			lines.append(current)
	return "\r\n".join(lines) + "\r\n"


def environment(escaping: str = MINIMAL_ESCAPING) -> SandboxedEnvironment:
	found = SandboxedEnvironment(undefined=StrictUndefined, finalize=_finalize, autoescape=False)
	found.filters["xml"] = functools.partial(xml, escaping=escaping)
	found.filters["json"] = json_text
	found.filters["charset"] = charset
	found.filters["hour"] = hour
	found.filters["iso"] = iso
	found.filters["date"] = day
	found.filters["short_date"] = short
	found.filters["ics"] = ics
	found.filters["ics_date"] = ics_date
	return found


def _line(error: BaseException) -> int | None:
	"""La ligne du template où l'erreur s'est produite, d'après sa pile, que Jinja2 récrit avec les lignes du template."""
	found = None
	for frame in traceback.extract_tb(error.__traceback__):
		if frame.filename == TEMPLATE_NAME:
			found = frame.lineno
	return found


def render(template: str, antenna: Antenna, channel: str = "", escaping: str = MINIMAL_ESCAPING) -> str:
	"""Le document que rend le template ; lève RenderingError, avec sa ligne, pour un template fautif."""
	try:
		compiled = environment(escaping).from_string(template)
		return compiled.render(
			event=antenna.event,
			title=antenna.title,
			grid=antenna.grid,
			hour_grid=antenna.hour_grid,
			incidents=antenna.incidents,
			now=antenna.now,
			channel=channel,
		)
	except TemplateSyntaxError as error:
		raise RenderingError(error.lineno, str(error.message)) from None
	except (TemplateError, LookupError, TypeError, ValueError, AttributeError) as error:
		raise RenderingError(_line(error), str(error)) from None


LONGEST_FILE = 10 * 1024 * 1024
"""Le plus gros fichier du poste qu'un document envoie, en octets."""


@dataclass(frozen=True)
class Rendered:
	"""Un document rendu, prêt à partir : son nom de fichier, son type de contenu, son contenu."""

	filename: str
	content_type: str
	content: bytes


def _file(path_text: str) -> bytes:
	"""Le fichier du poste que donne le template, lu tel quel ; jamais écrit."""
	path = Path(path_text.strip())
	if not path.is_absolute():
		raise RenderingError(None, t("not an absolute path: {path}").format(path=path))
	try:
		if path.stat().st_size > LONGEST_FILE:
			raise RenderingError(None, t("file larger than 10 MiB: {path}").format(path=path))
		return path.read_bytes()
	except OSError as error:
		raise RenderingError(None, t("file not readable: {error}").format(error=error)) from None


def render_document(document: Document, antenna: Antenna, publication: str = "") -> Rendered:
	"""Le document rendu : son template, encodé dans son encodage, ou le fichier du poste dont il donne le chemin ; lève
	RenderingError, qui le nomme."""
	try:
		text = render(document.template, antenna, publication, document.escaping)
		if document.content_type.startswith(CALENDAR):
			text = fold(text)
		if document.source == FILE:
			return Rendered(document.filename, document.content_type, _file(text))
		return Rendered(document.filename, document.content_type, charsets.encode(text, document.encoding))
	except RenderingError as error:
		raise RenderingError(None, f"{document.filename}: {error}") from None


def render_all(publication: Publication, antenna: Antenna) -> list[Rendered]:
	"""Tous les documents de la publication, dans leur ordre."""
	return [render_document(document, antenna, publication.name) for document in publication.documents]


def shown(document: Document, content: bytes) -> str:
	"""Un document rendu, tel que l'aperçu le montre : son texte, ou le poids d'un fichier du poste."""
	if document.source == FILE:
		return t("{count} bytes read from the file").format(count=len(content))
	return charsets.decode(content, document.encoding)

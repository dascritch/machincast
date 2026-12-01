"""Le rendu du template d'un canal (https://github.com/dascritch/machincast/issues/123).

Un template Jinja2, rendu dans un bac à sable (jinja2.sandbox) : il ne lit que l'antenne, sans accès aux attributs
internes de Python. Une variable inconnue est une erreur ; un champ vide, ou d'un rang inconnu, se rend vide.

Balises : event(rang) et title(rang), 0 pour celui en cours, -1 pour le suivant, 1 pour le précédent
(machincast_push.antenna), chacun avec name, public_name, internal_name, artist, title, start, end et duration ;
now, l'heure du rendu ; channel, le nom du canal.

Filtres, en plus de ceux de Jinja2 : xml, le texte échappé pour XML et HTML ; json, le texte en chaîne JSON, guillemets
compris ; charset("iso-8859-15"), le texte réduit à ce jeu de caractères, chaque caractère absent remplacé par « ? » ;
hour, l'heure « 07:00 » ; iso, l'heure en ISO 8601 ; date, le jour « 2026-12-01 ».
"""

import codecs
import html
import json
import traceback
from datetime import datetime

from jinja2 import StrictUndefined, TemplateError, TemplateSyntaxError
from jinja2.sandbox import SandboxedEnvironment

from machincast_push.antenna import Antenna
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


def xml(value: object) -> str:
	return html.escape(str(_finalize(value)), quote=True)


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


def environment() -> SandboxedEnvironment:
	found = SandboxedEnvironment(undefined=StrictUndefined, finalize=_finalize, autoescape=False)
	found.filters["xml"] = xml
	found.filters["json"] = json_text
	found.filters["charset"] = charset
	found.filters["hour"] = hour
	found.filters["iso"] = iso
	found.filters["date"] = day
	return found


def _line(error: BaseException) -> int | None:
	"""La ligne du template où l'erreur s'est produite, d'après sa pile, que Jinja2 récrit avec les lignes du template."""
	found = None
	for frame in traceback.extract_tb(error.__traceback__):
		if frame.filename == TEMPLATE_NAME:
			found = frame.lineno
	return found


def render(template: str, antenna: Antenna, channel: str = "") -> str:
	"""Le document que rend le template ; lève RenderingError, avec sa ligne, pour un template fautif."""
	try:
		compiled = environment().from_string(template)
		return compiled.render(event=antenna.event, title=antenna.title, now=antenna.now, channel=channel)
	except TemplateSyntaxError as error:
		raise RenderingError(error.lineno, str(error.message)) from None
	except (TemplateError, LookupError, TypeError, ValueError, AttributeError) as error:
		raise RenderingError(_line(error), str(error)) from None

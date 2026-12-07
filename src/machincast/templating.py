"""Les gabarits Jinja2 de MachinCast (https://github.com/dascritch/machincast/issues/736).

Le code Python prépare les valeurs ; les gabarits écrivent le HTML. Chaque famille de gabarits a son environnement,
réglé de la même façon (environment) :

- l'échappement HTML est automatique ; un fragment déjà écrit en HTML passe par html(), qui le marque sûr ;
- les textes passent par _() et ngettext(), ceux de MachinCast (machincast.i18n) par défaut, ceux d'un plugin sinon ;
  machincast.catalog relève ceux des gabarits de MachinCast, comme dans le code ;
- une variable absente est une erreur (StrictUndefined) : un gabarit qui en attend une le dit aussitôt ;
- les blocs n'ajoutent pas de lignes vides (trim_blocks, lstrip_blocks), et un document finit par son retour à la
  ligne.

Les familles :

- DOCUMENTS, machincast/templates/ : les documents autonomes, page publique de la diffusion, simulation, audit de
  l'indexation, export de l'onglet Airplay ; tous étendent document.html.jinja, et leurs tableaux viennent de la
  macro de tables.html.jinja ;
- les pages de l'intranet, machincast/webserver/templates/, surchargeables par un plugin (machincast.webserver.rendering,
  https://github.com/dascritch/machincast/issues/597), dont la grille horaire du calendrier ;
- celles d'un plugin, dans son paquet, par Templates(<son paquet>, gettext=t).
"""

from collections.abc import Callable
from typing import Any

from jinja2 import Environment, PackageLoader, StrictUndefined
from jinja2.loaders import BaseLoader
from markupsafe import Markup

from machincast.i18n import _, current, ngettext

DIRECTORY = "templates"
"""Le répertoire des gabarits, dans le paquet de MachinCast comme dans celui d'un plugin."""


def _plural(singular: str, plural: str, count: int) -> str:
	"""Le pluriel d'un plugin sans ngettext : le texte qui convient au nombre, sans traduction propre."""
	if count == 1:
		return singular
	return plural


def environment(
	loader: BaseLoader,
	*,
	gettext: Callable[[str], str] = _,
	plural: Callable[[str, str, int], str] = ngettext,
) -> Environment:
	"""Un environnement Jinja2 réglé comme tous ceux de MachinCast, sur ce chargeur et avec ces textes."""
	built = Environment(
		loader=loader,
		autoescape=True,
		undefined=StrictUndefined,
		trim_blocks=True,
		lstrip_blocks=True,
		keep_trailing_newline=True,
		extensions=["jinja2.ext.i18n", "jinja2.ext.do"],
	)
	built.install_gettext_callables(gettext=gettext, ngettext=plural, newstyle=True)  # type: ignore[attr-defined]
	built.globals["language"] = current
	return built


def html(text: str) -> Markup:
	"""Un fragment déjà écrit en HTML, et échappé là où il le faut : Jinja2 le garde tel quel."""
	return Markup(text)


class Templates:
	"""Les gabarits du répertoire templates/ d'un paquet, rendus dans un environnement construit au premier usage."""

	def __init__(
		self,
		package: str,
		directory: str = DIRECTORY,
		*,
		gettext: Callable[[str], str] = _,
		plural: Callable[[str, str, int], str] | None = None,
	) -> None:
		self.package = package
		self.directory = directory
		self.gettext = gettext
		if plural is None:
			if gettext is _:
				plural = ngettext
			else:
				plural = _plural
		self.plural = plural
		self._environment: Environment | None = None

	def environment(self) -> Environment:
		if self._environment is None:
			self._environment = environment(
				PackageLoader(self.package, self.directory), gettext=self.gettext, plural=self.plural
			)
		return self._environment

	def render(self, name: str, /, **context: Any) -> str:
		"""Le gabarit name, rendu avec context."""
		return self.environment().get_template(name).render(**context)


DOCUMENTS = Templates("machincast")
"""Les documents autonomes de MachinCast, dans machincast/templates/."""

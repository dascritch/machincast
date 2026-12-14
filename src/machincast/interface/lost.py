"""Les menus et les entrées de la fenêtre que Qt a détruits sans que l'interface le demande
(https://github.com/dascritch/machincast/issues/658) : sur un poste, des menus entiers de la barre de menus,
« Diffusion », « Plugins », ou une entrée de « Maintenance », disparaissaient, et chaque état de Machin player ou chaque
ouverture de menu levait une RuntimeError. L'interface ne s'en sert plus, et le journal consigne, une fois par menu ou
entrée, la pile des appels qui l'a trouvé détruit, pour en trouver la cause."""

import logging
import traceback

from PySide6.QtCore import QObject
from shiboken6 import isValid

from machincast.i18n import _

log = logging.getLogger(__name__)

_reported: set[str] = set()
"""Les menus et les entrées déjà signalés détruits."""


def alive(element: QObject, name: str) -> bool:
	"""L'élément existe encore pour Qt ; sinon, la première fois, le journal le dit, avec la pile des appels."""
	if isValid(element):
		return True
	if name not in _reported:
		_reported.add(name)
		log.warning(
			_("“{name}” of the window destroyed outside the interface, left aside:\n{stack}").format(
				name=name, stack="".join(traceback.format_stack())
			)
		)
	return False


def forget() -> None:
	"""Pour une nouvelle fenêtre : ses menus se signalent de nouveau."""
	_reported.clear()

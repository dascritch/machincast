"""Lire la base pour un écran, sans qu'une base qui ne répond pas l'arrête
(https://github.com/dascritch/machincast/issues/1243)."""

import logging
from collections.abc import Callable

from machincast.i18n import _
from machincast.plugins.repository import Unreachable

log = logging.getLogger(__name__)


def read_or[Found](unreadable: Found, read: Callable[[], Found], plural: str) -> Found:
	"""Ce que lit read ; unreadable si la base ne répond pas, ce que dit le journal avec plural, ce qui devait se lire."""
	try:
		return read()
	except Unreachable as error:
		log.error(_("unreadable list of {plural}: {error}").format(plural=plural, error=error))
		return unreadable

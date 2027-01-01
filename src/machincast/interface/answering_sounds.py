"""Les sonores d'un tableau déjà en mémoire, l'Airplay ou une simulation, qui répondent à un critère que seule la base
connaît (https://github.com/dascritch/machincast/issues/827) : ses diffusions, sa création, ses étiquettes."""

import logging
import threading
from collections.abc import Iterable, Sequence
from dataclasses import replace

from machincast.i18n import _
from machincast.interface.filters import OF_SOUNDS, Filter, Sieve
from machincast.interface.search_repository import Criteria, SearchRepository
from machincast.shared.result import Err

log = logging.getLogger(__name__)


def sieve(searches: SearchRepository, filters: tuple[Filter, ...], sounds: Iterable[int | None]) -> Sieve:
	"""Les filtres, et ce que la base en dit pour ces sonores ; elle n'est pas lue si aucun filtre ne la demande."""
	among = sorted({sound for sound in sounds if sound is not None})
	asked = [filter_ for filter_ in filters if filter_.operator in OF_SOUNDS]
	return Sieve(filters, {filter_: _answering(searches, filter_, among) for filter_ in asked})


def _answering(searches: SearchRepository, filter_: Filter, among: Sequence[int]) -> frozenset[int]:
	"""Une base injoignable est consignée, et aucun sonore ne répond."""
	criteria = Criteria(category="sound", among=among, filters=(replace(filter_, keeps=True),))
	page = searches.page(criteria, None, None, threading.Event())
	if isinstance(page, Err):
		log.error(_("unreadable sounds: {error}").format(error=page.error))
		return frozenset()
	return frozenset(found.identifier for found in page.value.results)

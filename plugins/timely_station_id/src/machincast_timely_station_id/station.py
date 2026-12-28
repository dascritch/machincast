"""La réponse du station ID régulier au point « player.before_choice »
(https://github.com/dascritch/machincast/issues/460, https://github.com/dascritch/machincast/issues/640).

Dans un événement coché, avant chaque sonore choisi dans sa liste : si la règle (machincast_timely_station_id.rule)
le demande, d'après le dernier passage de la banque des station ID ou d'un autre identifiant de la station, prévus compris, la
banque des station ID ; sinon rien. Un candidat fourni par l'une de ces banques passe tel quel : il est lui-même un
station ID. Une banque introuvable est consignée une fois.

Le point donne tout ce qu'il faut (machincast.plugins.on_air.Candidate, https://github.com/dascritch/machincast/issues/1155) : les
propriétés de l'événement, dont sa case, et le dernier passage des banques que le plugin suit (Plugin.watch_banks).
"""

import logging
from collections.abc import Mapping
from datetime import datetime, timedelta

from machincast.plugins.on_air import Candidate, WatchedBank
from machincast_timely_station_id.rule import KEY, Current, due
from machincast_timely_station_id.texts import t

log = logging.getLogger(__name__)


class Station:
	def __init__(self, current: Current) -> None:
		self.current = current
		self.missing: set[str] = set()
		"""Les banques introuvables déjà consignées."""

	def answer(self, candidate: Candidate) -> int | None:
		settings = self.current.settings
		if (settings is None) or (candidate.event_properties.get(KEY) is not True):
			return None
		self._note_missing(settings.banks(), candidate.banks)
		station = candidate.banks.get(settings.bank)
		if station is None:
			return None
		known = [candidate.banks[name] for name in settings.banks() if name in candidate.banks]
		if candidate.bank in [bank.identifier for bank in known]:
			return None
		if due(settings, _elapsed(known, candidate.instant), candidate.duration):
			return station.identifier
		return None

	def _note_missing(self, names: tuple[str, ...], found: Mapping[str, WatchedBank]) -> None:
		for name in names:
			if (name not in found) and (name not in self.missing):
				self.missing.add(name)
				log.warning(t("timely_station_id: no bank “{name}”").format(name=name))


def _elapsed(known: list[WatchedBank], instant: datetime) -> timedelta | None:
	"""Depuis le dernier passage de l'une de ces banques ; None si aucune n'a joué."""
	plays = [bank.last_play for bank in known if bank.last_play is not None]
	if plays == []:
		return None
	return instant - max(plays)

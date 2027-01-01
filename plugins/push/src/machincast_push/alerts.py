"""Qui prévenir d'un incident de diffusion, et quand (https://github.com/dascritch/machincast/issues/395).

Un contact est une destination qui écrit à une personne ou à une équipe ; le prévenir à un moment, au début d'un incident, à sa
fin ou dans le bilan quotidien, c'est le cocher dans une publication active de ce déclencheur. Rien de plus en base : tout se
règle encore dans les onglets « Destinations » et « Publications ».
"""

from collections.abc import Collection, Iterable, Mapping
from dataclasses import dataclass, replace
from typing import Any

from machincast.plugins.repository import Opener, Unreachable
from machincast_push import examples, model
from machincast_push.model import Destination, Document, Publication
from machincast_push.push_repository import PushRepository
from machincast_push.texts import t


@dataclass(frozen=True)
class Moment:
	"""Un moment où prévenir : son déclencheur, son titre, et la publication que crée sa première coche."""

	trigger: str
	title: str
	publication: str
	documents: tuple[Document, ...]


MOMENTS = (
	Moment(
		model.INCIDENT,
		"Start",
		"alert",
		(examples.SUBJECT_OF_INCIDENTS, examples.TEXT_OF_INCIDENTS),
	),
	Moment(
		model.INCIDENT_END,
		"End",
		"end",
		(examples.SUBJECT_OF_END, examples.TEXT_OF_INCIDENTS),
	),
	Moment(
		model.DAILY,
		"Daily report",
		"report",
		(examples.SUBJECT_OF_REPORT, examples.TEXT_OF_REPORT),
	),
)


def followed(publications: Mapping[str, Publication], moment: Moment) -> list[Publication]:
	"""Les publications actives de ce moment : une désactivée ne prévient personne."""
	return [one for one in publications.values() if (one.enabled) and (one.trigger == moment.trigger)]


def warned(publications: Mapping[str, Publication], moment: Moment) -> set[str]:
	"""Les destinations prévenues à ce moment, par leur clé."""
	return set().union(*(one.destinations for one in followed(publications, moment)))


def contacts(
	destinations: Mapping[str, Destination], told: Iterable[set[str]], channels: Collection[str]
) -> list[Destination]:
	"""Les contacts, par leur nom : les destinations de ces modes d'envoi, et toute autre déjà prévenue, pour la voir. told :
	celles que prévient chaque moment (warned)."""
	already = set().union(*told)
	found = [one for one in destinations.values() if (one.transport in channels) or (one.name in already)]
	return sorted(found, key=Destination.display)


def ticked(publications: Mapping[str, Publication], moment: Moment, name: str) -> list[Publication]:
	"""La publication à enregistrer pour prévenir aussi cette destination : la première du moment, sinon une nouvelle."""
	new = Publication(
		model.slug(t(moment.publication), publications), trigger=moment.trigger, documents=moment.documents
	)
	first, *_others = [*followed(publications, moment), new]
	return [replace(first, destinations=(*first.destinations, name))]


def unticked(publications: Mapping[str, Publication], moment: Moment, name: str) -> list[Publication]:
	"""Les publications à enregistrer pour ne plus prévenir cette destination : toutes celles du moment qui le font."""
	found = [one for one in followed(publications, moment) if name in one.destinations]
	return [replace(one, destinations=_without(one.destinations, name)) for one in found]


def _without(destinations: tuple[str, ...], name: str) -> tuple[str, ...]:
	rank = destinations.index(name)
	return destinations[:rank] + destinations[rank + 1 :]


def awaited(settings: Mapping[str, Any], open_push: Opener[PushRepository]) -> bool:
	"""Vrai si l'installateur a demandé à Machin prepare d'être prévenu ([plugins.push] alerts), et n'a encore réglé aucune
	destination."""
	if settings.get("alerts") is not True:
		return False
	try:
		with open_push() as repository:
			return repository.destinations() == {}
	except Unreachable:
		return False

"""Ce que Machin prepare crée en base (https://github.com/dascritch/machincast/issues/372).

Les banques du scénario, avec leurs réglages, chacune sur le répertoire que l'installateur a choisi quand elle en
demande un ; ses événements, avec leurs éléments dans l'ordre (une banque, ou le stream d'un feed à l'adresse donnée),
et le secours des streams perdus ; puis, si l'installateur le choisit, le fil de nuit. Le station ID régulier se pose
sur les événements qui le demandent, quand le plugin est activé. Les répertoires ne sont que notés : aucun fichier n'y
est lu, ni touché.

Ce module décrit seulement le plan, sans entrée-sortie ; le dépôt (machincast.prepare.prepare_repository) l'écrit.
"""

from machincast.i18n import _
from machincast.prepare.choices import Choices, selected
from machincast.prepare.prepare_repository import BankPlan, EventPlan, Plan, PrepareRepository, StreamPlan
from machincast.prepare.scenarios import NIGHT, NIGHT_BANK, NIGHT_THREAD, TIMELY_STATION_ID, Event, Feed


def _banks(chosen: Choices) -> tuple[BankPlan, ...]:
	"""Les banques, chacune sur son répertoire si elle en demande un."""
	scenario = chosen.scenario
	directories = dict(zip(scenario.asked(chosen.options), chosen.directories, strict=True))
	return tuple(
		BankPlan(name=_(bank.name), bank=bank, directory=directories.get(bank))
		for bank in scenario.banks_for(chosen.options)
	)


def _item(item: str | Feed, addresses: dict[str, str]) -> str | StreamPlan:
	"""Le nom canonique d'une banque, ou le stream du feed."""
	if isinstance(item, Feed):
		return StreamPlan(name=_(item.name), url=addresses[item.name])
	return item


def _event(event: Event, addresses: dict[str, str], *, station_id: bool) -> EventPlan:
	"""L'événement et ses éléments."""
	items = tuple(_item(item, addresses) for item in event.items)
	return EventPlan(
		name=_(event.name),
		created_for=event.name,
		priority=event.priority,
		station_id=(station_id) and (event.station_id),
		items=items,
		fallback=event.fallback,
	)


def plan(chosen: Choices) -> Plan:
	"""Les banques, les événements du scénario et leurs secours, puis le fil de nuit s'il est choisi."""
	scenario = chosen.scenario
	addresses = {feed.name: url for feed, url in zip(scenario.feeds(), chosen.feeds, strict=True)}
	station_id = TIMELY_STATION_ID in selected(chosen)
	events = [_event(event, addresses, station_id=station_id) for event in scenario.events]
	if NIGHT in chosen.options:
		events.append(
			EventPlan(
				name=_(NIGHT_THREAD),
				created_for=NIGHT_THREAD,
				priority="show",
				station_id=station_id,
				items=(NIGHT_BANK.name,),
				night=True,
			)
		)
	return Plan(banks=_banks(chosen), events=tuple(events))


def create(repository: PrepareRepository, chosen: Choices) -> None:
	"""Écrit ce que le scénario demande."""
	repository.create(plan(chosen))

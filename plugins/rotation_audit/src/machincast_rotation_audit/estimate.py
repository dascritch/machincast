"""L'estimation des rotations d'un événement (https://github.com/dascritch/machincast/issues/433).

La liste de l'événement, ses séquences dépliées, est un cycle : il passe en boucle, 24/24 et 7/7. Il dure la somme des
durées de ses éléments : pour un sonore, sa durée ; pour une banque, la durée moyenne de ses sonores jouables. Une
banque sans sonore jouable ne fournit rien, et ne compte pas : l'élément passe au suivant. Un titre d'une banque de n
titres, appelée k fois par cycle, repasse tous les n cycles / k : en séquentiel, la banque reprend après son dernier
sonore ; en aléatoire contrôlé, chaque sonore passe une fois par cycle de la banque. L'estimation ignore les sauts des
banques à ne pas répéter, les maximums de lectures et les fins de liste : c'est un ordre de grandeur, pas une prévision.
Une durée inconnue, celle d'un stream, rend l'intervalle inconnu.
"""

from dataclasses import dataclass

WEEK = 7 * 24 * 3600.0
"""Une semaine, en secondes : la liste diffusée 24/24 et 7/7."""
SHORT = "short"
LONG = "long"
WITHIN = "within"
UNKNOWN = "unknown"


@dataclass(frozen=True)
class Event:
	"""Un événement qui a une liste, et son nom interne."""

	identifier: int
	name: str


@dataclass(frozen=True)
class Slot:
	"""Un élément du cycle : une banque, ou un sonore (bank None)."""

	bank: int | None
	duration: float | None
	"""Sa durée, en secondes : celle du sonore, ou la durée moyenne des sonores jouables de la banque ; None, inconnue."""


@dataclass(frozen=True)
class Bank:
	"""Une banque de la liste : son nom, ses titres jouables, et leur durée moyenne en secondes, None si inconnue."""

	identifier: int
	name: str
	titles: int
	duration: float | None


@dataclass(frozen=True)
class PlayList:
	"""La liste d'un événement, ses séquences dépliées : ses éléments dans leur ordre, et ses banques, par nom."""

	slots: list[Slot]
	banks: list[Bank]


@dataclass(frozen=True)
class Rotation:
	"""La rotation estimée d'une banque dans l'événement."""

	bank: int
	name: str
	titles: int
	slots: int
	"""Ses appels par cycle."""
	interval: float | None
	"""Le temps moyen entre deux passages d'un même titre, en secondes ; None, inconnu."""

	def per_week(self) -> float | None:
		"""Les passages d'un titre par semaine ; None, inconnus."""
		if (self.interval is None) or (self.interval <= 0):
			return None
		return WEEK / self.interval


@dataclass(frozen=True)
class Target:
	"""La rotation visée d'une banque : l'intervalle entre deux passages d'un titre, et la marge, en heures."""

	interval: float
	margin: float


def estimated(events: list[Event], chosen: int | None) -> Event | None:
	"""L'événement estimé : celui choisi, s'il a encore une liste, sinon le premier, un fil musical s'il y en a un ; None
	sans événement qui ait une liste."""
	for event in events:
		if event.identifier == chosen:
			return event
	return next(iter(events), None)


def cycle(slots: list[Slot]) -> float | None:
	"""La durée d'un cycle, en secondes ; None si une durée est inconnue."""
	total = 0.0
	for slot in slots:
		if slot.duration is None:
			return None
		total += slot.duration
	return total


def rotations(play_list: PlayList) -> list[Rotation]:
	"""La rotation de chaque banque de la liste qui a des titres, dans l'ordre des banques ; les éléments d'une
	banque sans titre jouable ne comptent pas."""
	titles = {}
	for bank in play_list.banks:
		titles[bank.identifier] = bank.titles
	kept = []
	for slot in play_list.slots:
		if (slot.bank is None) or (titles.get(slot.bank, 0) > 0):
			kept.append(slot)
	duration = cycle(kept)
	calls: dict[int, int] = {}
	for slot in kept:
		if slot.bank is not None:
			calls[slot.bank] = calls.get(slot.bank, 0) + 1
	found = []
	for bank in play_list.banks:
		called = calls.get(bank.identifier, 0)
		if called > 0:
			found.append(Rotation(bank.identifier, bank.name, bank.titles, called, _interval(bank, duration, called)))
	return found


def _interval(bank: Bank, duration: float | None, called: int) -> float | None:
	if (duration is None) or (duration <= 0):
		return None
	return bank.titles * duration / called


def status(rotation: Rotation, target: Target) -> str:
	"""SHORT si un titre repasse plus tôt que visé, marge comprise, LONG plus tard, WITHIN dans la marge ; UNKNOWN sans
	intervalle estimé."""
	if rotation.interval is None:
		return UNKNOWN
	hours = rotation.interval / 3600
	if hours < target.interval - target.margin:
		return SHORT
	if hours > target.interval + target.margin:
		return LONG
	return WITHIN

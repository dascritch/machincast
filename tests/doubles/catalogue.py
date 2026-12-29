"""Doublure en mémoire du port du catalogue (machincast.webserver.catalogue_repository), pour sa suite de contrat et
les scénarios de l'intranet sans PostgreSQL (https://github.com/dascritch/machincast/issues/1177).

Le faux vit ici, hors de `src/` : le code de production n'en dépend pas.
"""

from machincast.webserver.catalogue_repository import (
	BankCard,
	BankSummary,
	EventCard,
	EventSummary,
	SequenceCard,
	SequenceSummary,
	SoundCard,
	SoundSummary,
)


class InMemoryCatalogue:
	def __init__(self) -> None:
		self.listed_sounds: list[SoundSummary] = []
		self.listed_banks: list[BankSummary] = []
		self.listed_sequences: list[SequenceSummary] = []
		self.listed_events: list[EventSummary] = []
		self.sound_cards: dict[int, SoundCard] = {}
		self.bank_cards: dict[int, BankCard] = {}
		self.sequence_cards: dict[int, SequenceCard] = {}
		self.event_cards: dict[int, EventCard] = {}

	def sounds(self, after: int, limit: int) -> list[SoundSummary]:
		found = [row for row in self.listed_sounds if row.id > after]
		found.sort(key=lambda row: row.id)
		return found[:limit]

	def sound(self, identifier: int) -> SoundCard | None:
		return self.sound_cards.get(identifier)

	def banks(self, after: int, limit: int) -> list[BankSummary]:
		found = [row for row in self.listed_banks if row.id > after]
		found.sort(key=lambda row: row.id)
		return found[:limit]

	def bank(self, identifier: int) -> BankCard | None:
		return self.bank_cards.get(identifier)

	def sequences(self, after: int, limit: int) -> list[SequenceSummary]:
		found = [row for row in self.listed_sequences if row.id > after]
		found.sort(key=lambda row: row.id)
		return found[:limit]

	def sequence(self, identifier: int) -> SequenceCard | None:
		return self.sequence_cards.get(identifier)

	def events(self, after: int, limit: int) -> list[EventSummary]:
		found = [row for row in self.listed_events if row.id > after]
		found.sort(key=lambda row: row.id)
		return found[:limit]

	def event(self, identifier: int) -> EventCard | None:
		return self.event_cards.get(identifier)

"""Doublure en mémoire du port des émissions en alternance (machincast_alternation.alternations_repository), pour tester
la section de la fiche, l'onglet Événements et « Vérifier la grille… » sans PostgreSQL
(https://github.com/dascritch/machincast/issues/908)."""

from dataclasses import replace

from machincast_alternation import rotation

from machincast.interface.sessions import Session
from machincast.shared.grid import Event, Priority, spaced, substitute

INHERITED = ("end_fallback_event", "stream_fallback_event")
"""Les propriétés qu'une émission créée reprend de son créneau."""


class InMemoryAlternations:
	"""Des événements, par identifiant."""

	def __init__(self) -> None:
		self.events: dict[int, Event] = {}

	def add(self, event: Event) -> int:
		"""L'événement, au prochain identifiant libre."""
		identifier = len(self.events) + 1
		self.events[identifier] = replace(event, id=identifier)
		return identifier

	def change(self, event: int, **changes: object) -> None:
		self.events[event] = replace(self.events[event], **changes)  # type: ignore[arg-type]

	def _kept(self) -> list[Event]:
		"""Les événements non supprimés, chacun avec les jours où il joue."""
		kept = [event for event in self.events.values() if event.deleted_at is None]
		return spaced(kept, [rotation.substitution()])

	def event(self, event: int) -> Event | None:
		if event not in self.events:
			return None
		return spaced([self.events[event]], [rotation.substitution()])[0]

	def grid(self) -> list[Event]:
		played = [event for event in self._kept() if event.priority != Priority.FALLBACK]
		return substitute(played, [rotation.substitution()])

	def alternations(self) -> list[Event]:
		return [event for event in self._kept() if rotation.KEY in event.properties]

	def slots_of(self, show: int) -> list[Event]:
		found = []
		for event in self._kept():
			alternation = rotation.read(event.properties)
			if (alternation is not None) and (show in alternation.candidates):
				found.append(event)
		return sorted(found, key=lambda event: (event.name, event.id))

	def candidates(self, event: int | None) -> list[tuple[int, str]]:
		found = []
		for other in self._kept():
			played = other.priority in (Priority.SHOW, Priority.SPECIAL)
			if (played) and (other.id != event) and (rotation.read(other.properties) is None):
				found.append((other.id, other.name))
		return sorted(found, key=lambda offered: (offered[1], offered[0]))

	def write(self, event: int, stored: dict[str, object] | None) -> None:
		properties = dict(self.events[event].properties)
		properties.pop(rotation.KEY, None)
		if stored is not None:
			properties[rotation.KEY] = stored
		self.change(event, properties=properties)

	def name_taken(self, name: str) -> bool:
		return any(event.name == name for event in self._kept())

	def create(self, name: str, meta: int) -> int:
		slot = self.events[meta]
		inherited = {key: value for key, value in slot.properties.items() if key in INHERITED}
		return self._once(replace(slot, name=name, priority=Priority.SHOW, properties=inherited))

	def _once(self, event: Event) -> int:
		"""Cet événement, une seule fois."""
		return self.add(replace(event, days=frozenset(), skipped_list=frozenset()))

	def skip(self, session: Session) -> None:
		event = session.event.id
		self.change(event, skipped_list=self.events[event].skipped_list | {session.start.date()})

	def reinstate(self, session: Session) -> None:
		event = session.event.id
		self.change(event, skipped_list=self.events[event].skipped_list - {session.start.date()})

	def schedule(self, session: Session, name: str) -> int:
		end = None
		if session.end is not None:
			end = session.end.astimezone()
		event = self.events[session.event.id]
		return self._once(replace(event, name=name, start=session.start.astimezone(), end=end))

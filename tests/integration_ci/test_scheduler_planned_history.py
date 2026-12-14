"""L'ordonnanceur branché sur ses ports voit les passages prévus (https://github.com/dascritch/machincast/issues/772).

Ce test tourne en CI sans GStreamer, Qt ni PostgreSQL. Il garde une régression : branché sur le port de l'historique,
l'ordonnanceur lisait le dernier élément joué dans ce seul port, sans les passages prévus que la prévision des sonores
à venir et la réserve superposent à l'historique. La réserve rejouait alors l'élément qui venait de démarrer.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from machincast.player.airplay_repository import InMemoryRepository as InMemoryAirplay
from machincast.player.airplay_repository import Play, PlayStart
from machincast.player.rundown import Item, Scheduler
from machincast.player.schedule_repository import InMemoryRepository as InMemorySchedule
from machincast.player.sound_repository import InMemoryRepository as InMemorySounds
from machincast.randomness import create_randomness
from machincast.shared.grid import Event, Priority

PARIS = ZoneInfo("Europe/Paris")
INSTANT = datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS)


def scheduler_on_ports() -> Scheduler:
	"""Un fil musical de trois éléments, un sonore chacun, et l'ordonnanceur branché sur les trois ports."""
	schedule = InMemorySchedule()
	sounds = InMemorySounds()
	for sound in (1, 2, 3):
		sounds.add_sound(sound, location=f"/path/f{sound}.flac")
	event = Event(
		id=1,
		name="Continue",
		priority=Priority.BACKGROUND_PROGRAMMING,
		start=None,
		end=None,
		days=frozenset(),
		modified_at=INSTANT,
	)
	items = [
		Item(id=1, position=1, sound=1, bank=None),
		Item(id=2, position=2, sound=2, bank=None),
		Item(id=3, position=3, sound=3, bank=None),
	]
	schedule.add_event(event, items=items)
	return Scheduler(
		None,
		create_randomness(0),
		repository=schedule,
		sound_repository=sounds,
		airplay_repository=InMemoryAirplay(),
	)


def test_sans_passage_le_fil_musical_commence_par_son_premier_element() -> None:
	scheduler = scheduler_on_ports()

	decision = scheduler.decide(INSTANT, None)

	assert decision.play is not None
	assert decision.play.item.id == 1


def test_un_passage_prevu_compte_comme_joue_pour_l_element_suivant() -> None:
	"""Le premier élément prévu, la décision suivante passe au deuxième, comme si le premier avait été joué."""
	scheduler = scheduler_on_ports()
	planned = Play.of(PlayStart(sound=1, bank=None, event=1, item=1, instant=INSTANT))

	with scheduler.forecast([planned]):
		decision = scheduler.decide(INSTANT, None)

	assert decision.play is not None
	assert decision.play.item.id == 2

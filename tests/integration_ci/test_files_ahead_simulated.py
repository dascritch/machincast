"""Les fichiers à analyser d'avance, lus par les dépôts (https://github.com/dascritch/machincast/issues/772).

files_ahead ne connaît plus la connexion : il lit la grille par le dépôt de l'ordonnanceur et les fichiers des listes
par le dépôt des sons. Ici, tout tourne en mémoire, comme en simulation.
"""

from datetime import datetime
from zoneinfo import ZoneInfo

from machincast.player.analysis import files_ahead
from machincast.player.schedule_repository import InMemoryRepository as InMemorySchedule
from machincast.player.sound_repository import InMemoryRepository as InMemorySounds
from machincast.shared.grid import Event, Priority

PARIS = ZoneInfo("Europe/Paris")


def test_fichiers_des_evenements_de_la_grille_sont_a_analyser() -> None:
	instant = datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS)
	sounds = InMemorySounds()
	schedule = InMemorySchedule()
	sounds.add_sound(1, location="/path/f1.flac")
	sounds.add_sound(2, location="/path/f2.flac")
	# Un fil permanent est dans la grille ; l'événement 2 n'y est pas : ses fichiers ne sont pas demandés.
	schedule.add_event(
		Event(
			id=1,
			name="Continue",
			priority=Priority.BACKGROUND_PROGRAMMING,
			start=None,
			end=None,
			days=frozenset(),
			modified_at=instant,
		)
	)
	sounds.add_listed_file(1, 1, "/path/f1.flac")
	sounds.add_listed_file(2, 2, "/path/f2.flac")

	found = files_ahead(schedule, sounds, instant)

	assert found == [(1, "/path/f1.flac")]

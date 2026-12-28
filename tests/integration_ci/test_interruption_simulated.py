"""Demandes d'interruption avec un moteur simulé (https://github.com/dascritch/machincast/issues/772).

Ce test tourne en CI sans GStreamer, Qt, PostgreSQL ni attente réelle.
Il vérifie que la demande refusée de l'intranet est consignée dans le journal de l'historique, avec son origine et son
compte, via le port des historiques (airplay_port), et que celle de l'interface ne l'est pas.

Le chemin accepté lit les noms et le feed par les ports (dépôts en mémoire), jamais par une connexion : les annonces
passent par le port de publication.
"""

from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from machincast.clock import FixedClock
from machincast.player.audio import InMemoryAudioStub
from machincast.player.broadcast import Broadcast
from machincast.player.broadcast_types import Parameters
from machincast.player.interruptions import IGNORED, MANUAL_INSERTION, MANUAL_INTERRUPTION
from machincast.player.rundown import Item
from machincast.player.state import INTERFACE, INTERRUPT, INTRANET, Request
from machincast.randomness import create_randomness
from machincast.shared.grid import Event, Priority
from tests.doubles.airplay import InMemoryRepository as InMemoryAirplay
from tests.doubles.publisher import InMemoryPublisherStub
from tests.doubles.schedule import InMemoryRepository as InMemorySchedule
from tests.doubles.sound import InMemoryRepository as InMemorySounds

PARIS = ZoneInfo("Europe/Paris")


def simulated_broadcast() -> tuple[Broadcast, InMemoryAirplay]:
	"""Une diffusion simulée, sans rien à l'antenne : une interruption y est refusée."""
	clock = FixedClock(datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS))
	airplay = InMemoryAirplay()
	broadcast = Broadcast(
		engine=InMemoryAudioStub(clock),
		clock=clock,
		randomness=create_randomness(0),
		schedule_repository=InMemorySchedule(),
		sound_repository=InMemorySounds(),
		airplay_repository=airplay,
		publisher=InMemoryPublisherStub(),
	)
	return broadcast, airplay


def test_demande_refusee_de_l_intranet_est_consignee_avec_son_compte() -> None:
	"""Une interruption refusée, venue de l'intranet, laisse une trace au journal avec son origine et son compte."""
	broadcast, airplay = simulated_broadcast()
	broadcast.interruptions.asked = Request(item="sound", command=INTERRUPT, origin=INTRANET, user="regie")

	accepted = broadcast.interruptions.interrupt("sound")

	assert accepted is False
	assert len(airplay._logs) == 1
	record = airplay._logs[0]
	assert record.kind == IGNORED
	assert record.level == "warning"
	assert record.origin == INTRANET
	assert record.api_user == "regie"


def test_demande_refusee_de_l_interface_n_est_pas_consignee_a_l_historique() -> None:
	"""Une interruption refusée, venue de l'interface, ne va qu'au journal du binaire : pas à l'historique."""
	broadcast, airplay = simulated_broadcast()
	broadcast.interruptions.asked = Request(item="sound", command=INTERRUPT, origin=INTERFACE)

	accepted = broadcast.interruptions.interrupt("sound")

	assert accepted is False
	assert airplay._logs == []


def playing_broadcast() -> tuple[Broadcast, InMemoryAirplay, InMemoryPublisherStub, InMemorySchedule]:
	"""Une diffusion simulée, un fil musical de deux sonores, le premier à l'antenne."""
	clock = FixedClock(datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS))
	schedule = InMemorySchedule()
	sounds = InMemorySounds()
	for identifier in (1, 2):
		path = f"/path/f{identifier}.flac"
		sounds.add_sound(identifier, location=path, title=f"Titre {identifier}")
		sounds.set_play_parameters(
			identifier,
			Parameters(
				duration=timedelta(seconds=60),
				start_crossfade=timedelta(0),
				end_crossfade=timedelta(0),
				location=path,
			),
			path=path,
		)
	event = Event(
		id=1,
		name="Continue",
		priority=Priority.BACKGROUND_PROGRAMMING,
		start=None,
		end=None,
		days=frozenset(),
		modified_at=datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS),
	)
	schedule.add_event(
		event, items=[Item(id=1, position=1, sound=1, bank=None), Item(id=2, position=2, sound=2, bank=None)]
	)
	airplay = InMemoryAirplay()
	publisher = InMemoryPublisherStub()
	broadcast = Broadcast(
		engine=InMemoryAudioStub(clock),
		clock=clock,
		randomness=create_randomness(0),
		schedule_repository=schedule,
		sound_repository=sounds,
		airplay_repository=airplay,
		publisher=publisher,
	)
	broadcast.start()
	broadcast.step()
	return broadcast, airplay, publisher, schedule


def test_interruption_acceptee_annonce_par_le_port_de_publication() -> None:
	"""Sauter le sonore en cours : son nom se lit par le port des sonores, et l'annonce passe par publisher."""
	broadcast, _airplay, publisher, _schedule = playing_broadcast()

	assert broadcast.interruptions.interrupt("sound") is True

	assert (MANUAL_INTERRUPTION, "of the sound “Titre 1”") in publisher.announcements


def test_insertion_acceptee_annonce_par_le_port_de_publication() -> None:
	"""Insérer un sonore après celui en cours : les noms se lisent par les ports, l'annonce passe par publisher."""
	broadcast, _airplay, publisher, _schedule = playing_broadcast()

	assert broadcast.interruptions.insert(None, None, sound=2) is True

	message = "of the sound “Titre 2” after the sound “Titre 1”"
	assert (MANUAL_INSERTION, message) in publisher.announcements


def test_insertion_dune_sequence_inconnue_est_refusee_sans_base() -> None:
	"""Une séquence absente du dépôt refuse l'insertion, sans aucune connexion."""
	broadcast, _airplay, _publisher, _schedule = playing_broadcast()

	assert broadcast.interruptions.insert(999, None) is False
	assert broadcast.interruptions.refusal is not None
	assert "999" in broadcast.interruptions.refusal


def test_coupure_par_un_feed_absent_est_refusee_sans_base() -> None:
	"""Un feed absent du dépôt refuse la coupure, sans aucune connexion."""
	broadcast, _airplay, _publisher, _schedule = playing_broadcast()

	assert broadcast.interruptions.cut_by_feed(999) is False


def test_nom_de_l_evenement_attendu_par_le_port() -> None:
	"""L'événement attendu se nomme par le port de la grille, sans connexion."""
	broadcast, _airplay, _publisher, schedule = playing_broadcast()
	other = Event(
		id=2,
		name="Autre",
		priority=Priority.BACKGROUND_PROGRAMMING,
		start=None,
		end=None,
		days=frozenset(),
		modified_at=datetime(2026, 10, 14, 20, 0, 0, tzinfo=PARIS),
	)
	schedule.add_event(other)

	assert "Autre" in broadcast.interruptions._expected_name(2)
	assert "999" in broadcast.interruptions._expected_name(999)

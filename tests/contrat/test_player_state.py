"""Suite de contrat de ce que publie Machin player (https://github.com/dascritch/machincast/issues/1090).

L'état part du dictionnaire de la diffusion, passe par une vraie socket, et se lit comme le lisent le serveur intranet
et les plugins (machincast.shared.protocol.reading). Ni Qt, ni GStreamer, ni base.
"""

import socket
import threading
from collections.abc import Iterator
from datetime import datetime
from pathlib import Path
from typing import Any

import pytest

from machincast.player.publication import PLANNED_FIELDS, PLAYING_FIELDS, STATE_FIELDS, state_message
from machincast.player.state import StateSocket
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import framed
from machincast.shared.protocol.reading import given, last_state, local, reference, wall, word
from machincast.webserver import live

WAITING = 5.0
SOUND: dict[str, Any] = {
	"sound_id": 12,
	"type": "file",
	"artist": "Les Gaufres",
	"title": "Café à minuit",
	"public_text": "Radio Thune",
	"location": "/srv/musique/minuit.flac",
	"duration": 214.5,
	"event": "Matinale",
	"event_id": 3,
	"event_priority": "show",
	"event_start": "2026-10-14T20:00:00",
	"event_end": None,
	"lender": "Nuit blanche",
	"lender_id": 9,
	"sequence": None,
	"sequence_id": 4,
	"bank": "Musique",
	"bank_id": 5,
	"estimated_end": "2026-10-14T20:03:34.500000+02:00",
}
PLAYING = {
	**SOUND,
	"start": "2026-10-14T20:00:00+02:00",
	"position": 30.0,
	"progress": 0.14,
	"buffer": {"level": 1.2, "target": 2.0},
	"cut_by": "Journal",
	"cut_by_id": 7,
}
PLANNED = {
	**SOUND,
	"artist": None,
	"estimated_start": "2026-10-14T20:03:34.500000+02:00",
	"healthy": False,
	"blank_before": 5.0,
}
STATE = {
	"timestamp": "2026-10-14T20:00:30+02:00",
	"state": "playing",
	"current": PLAYING,
	"outgoing": {**PLAYING, "sound_id": 11},
	"blank": {"end": "2026-10-14T20:00:35+02:00"},
	"next": PLANNED,
	"upcoming": [{**PLANNED, "sound_id": 13}, {**PLANNED, "sound_id": 14}],
	"next_event": {"id": 7, "name": "Journal", "priority": "breaking", "start": "2026-10-14T21:00:00", "end": None},
	"grid_reread": "2026-10-14T19:58:00+02:00",
}


@pytest.fixture
def player(tmp_path: Path) -> Iterator[StateSocket]:
	state = StateSocket(tmp_path / "run" / "etat.sock")
	state.open_()
	yield state
	state.shut_down()


@pytest.fixture
def read(player: StateSocket) -> contract.State:
	"""STATE, publié puis relu par la socket."""
	player.publish(state_message(STATE))
	found = last_state(player.path, WAITING)
	assert found is not None
	return found


def test_l_exemple_a_tous_les_champs_de_la_diffusion() -> None:
	assert (set(STATE), set(PLAYING), set(PLANNED)) == (STATE_FIELDS, PLAYING_FIELDS, PLANNED_FIELDS)


def test_chaque_champ_du_contrat_est_rempli(read: contract.State) -> None:
	"""Un champ ajouté au contrat et que la diffusion ne remplit pas échoue ici ; ceux que l'exemple laisse vides à
	dessein sont nommés."""
	empty = set()
	for message in (read, read.current, read.current.sound, read.current.sound.event, read.next, read.next_event):
		filled = {field.name for field, _value in message.ListFields()}
		empty |= {
			f"{message.DESCRIPTOR.name}.{name}" for name in message.DESCRIPTOR.fields_by_name if name not in filled
		}
	# Les deux occurrences de l'exemple sont sans fin.
	assert empty == {"Occurrence.wall_end"}


def test_l_etat_se_relit_tel_que_la_diffusion_le_dit(read: contract.State) -> None:
	current = read.current

	assert word(contract.Status, read.status) == "playing"
	assert local(read.published_at) == datetime.fromisoformat("2026-10-14T20:00:30+02:00")
	assert local(current.estimated_end) == datetime.fromisoformat("2026-10-14T20:03:34.500000+02:00")
	assert (current.sound.duration_seconds, current.position_seconds, current.progress) == (214.5, 30.0, 0.14)
	assert (current.buffer.level_seconds, current.buffer.target_seconds) == (1.2, 2.0)
	assert reference(current, "cut_by") == (7, "Journal")
	assert reference(current.sound, "lender") == (9, "Nuit blanche")
	assert wall(current.sound.event.wall_start) == datetime(2026, 10, 14, 20)
	assert (read.next.healthy, read.next.blank_before_seconds) == (False, 5.0)
	assert [planned.sound.id for planned in read.upcoming] == [13, 14]
	assert local(read.grid_reread_at) == datetime.fromisoformat("2026-10-14T19:58:00+02:00")
	assert (read.next_event.id, word(contract.Priority, read.next_event.priority)) == (7, "breaking")


def test_ce_qui_est_inconnu_est_absent(read: contract.State) -> None:
	assert given(read.next.sound, "artist") is None
	assert given(read.next_event, "wall_end") is None
	# Une séquence dont le nom n'a pas été lu garde son identifiant.
	assert reference(read.current.sound, "sequence") == (4, None)


@pytest.mark.parametrize(
	"change",
	[
		{"mood": "calme"},
		{"state": "silence"},
		{"current": {**PLAYING, "mood": "calme"}},
		{"current": {**PLAYING, "title": 42}},
		{"current": {**PLAYING, "sound_id": "douze"}},
		{"current": {**PLAYING, "type": "vinyle"}},
		{"next": {**PLANNED, "event_priority": "urgente"}},
		{"next": {**PLANNED, "healthy": "oui"}},
	],
	ids=str,
)
def test_un_etat_que_le_contrat_ne_peut_pas_dire_est_refuse(change: dict[str, Any]) -> None:
	with pytest.raises((TypeError, ValueError)):
		state_message({**STATE, **change})


def test_une_valeur_non_precisee_ne_se_lit_pas() -> None:
	with pytest.raises(ValueError):
		word(contract.Status, contract.STATUS_UNSPECIFIED)


# ─── L'intranet ────────────────────────────────────────────


def test_sans_machin_player_l_intranet_lit_un_arret(tmp_path: Path) -> None:
	assert live.status(live.read_state(tmp_path / "absente.sock")) == "stopped"


def test_des_octets_illisibles_ne_donnent_aucun_etat(tmp_path: Path) -> None:
	assert _served(tmp_path, b"\x02\xff\xff") is None


def test_une_reponse_ne_se_prend_pas_pour_un_etat(tmp_path: Path) -> None:
	reply = framed(contract.Publication(reply=contract.Reply(request_id="a1", done=True)))
	state = framed(contract.Publication(state=contract.State(status=contract.STATUS_DEAD_AIR)))

	assert _served(tmp_path, reply + state) == contract.State(status=contract.STATUS_DEAD_AIR)


def _served(directory: Path, sent: bytes) -> contract.State | None:
	"""Ce que lit un client d'une socket qui envoie ces octets, puis se ferme."""
	path = directory / "imitee.sock"
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as server:
		server.bind(str(path))
		server.listen()

		def serve() -> None:
			client, _address = server.accept()
			with client:
				client.sendall(sent)

		threading.Thread(target=serve, daemon=True).start()
		return last_state(path, WAITING)

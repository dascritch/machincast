"""Suite de contrat des demandes à Machin player (https://github.com/dascritch/machincast/issues/1089).

Chaque demande passe par une vraie socket, envoyée comme le fait l'interface, puis par le serveur intranet
(machincast.webserver.live.ask), et se lit comme Machin player la traitera. Ni Qt, ni GStreamer, ni base.
"""

import logging
import socket
import threading
import time
from collections.abc import Iterator
from dataclasses import replace
from pathlib import Path

import pytest

from machincast.player.state import (
	ADVANCE,
	CUT_BY_FALLBACK,
	CUT_BY_FEED,
	INSERT,
	INTRANET,
	MAXIMAL_SIZE,
	REGENERATE,
	REREAD_GRID,
	Request,
	StateSocket,
	read_request,
)
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import Frames, TooLong, framed
from machincast.webserver import live

WAITING = 5.0
ASKED = {
	"sauter le sonore": (
		contract.Request(interrupt=contract.Interrupt(item=contract.INTERRUPTION_SOUND)),
		Request("sound"),
	),
	"recommencer la séquence": (
		contract.Request(interrupt=contract.Interrupt(item=contract.INTERRUPTION_RESTART_SEQUENCE)),
		Request("restart_sequence"),
	),
	"insérer une séquence": (
		contract.Request(insert=contract.Insert(sequence_id=4)),
		Request(command=INSERT, sequence=4),
	),
	"insérer une banque, un blanc avant et après": (
		contract.Request(insert=contract.Insert(bank_id=5, blank=contract.INSERTION_BLANK_BOTH)),
		Request(command=INSERT, bank=5, blank="both"),
	),
	"insérer un sonore": (
		contract.Request(insert=contract.Insert(sound_id=6)),
		Request(command=INSERT, sound=6),
	),
	"avancer": (contract.Request(advance=contract.Advance(event_id=12)), Request(command=ADVANCE, event=12)),
	"couper par un secours": (
		contract.Request(cut_by_fallback=contract.CutByFallback(event_id=7)),
		Request(command=CUT_BY_FALLBACK, event=7),
	),
	"couper par un feed": (
		contract.Request(cut_by_feed=contract.CutByFeed(feed_id=8)),
		Request(command=CUT_BY_FEED, feed=8),
	),
	"relire la grille": (contract.Request(reread_grid=contract.RereadGrid()), Request(command=REREAD_GRID)),
	"refaire le tirage": (contract.Request(regenerate=contract.Regenerate()), Request(command=REGENERATE)),
}
REFUSED = {
	"sans commande": contract.Request(),
	"interrompre on ne sait quoi": contract.Request(interrupt=contract.Interrupt()),
	"avancer sans dire quoi": contract.Request(advance=contract.Advance()),
	"insérer sans dire quoi": contract.Request(insert=contract.Insert()),
	"insérer avec un blanc inconnu": contract.Request(insert=contract.Insert(bank_id=5, blank=9)),  # type: ignore[arg-type]
}
SKIP = ASKED["sauter le sonore"][0]


@pytest.fixture
def player(tmp_path: Path) -> Iterator[StateSocket]:
	state = StateSocket(tmp_path / "run" / "etat.sock", tmp_path / "run" / "intranet.sock")
	state.open_()
	state.publish({"state": "dead_air"})
	yield state
	state.shut_down()


@pytest.fixture
def client(player: StateSocket) -> Iterator[socket.socket]:
	"""Un client de la socket d'état, comme l'interface."""
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connected:
		connected.settimeout(WAITING)
		connected.connect(str(player.path))
		yield connected


def received(player: StateSocket, count: int = 1) -> list[Request]:
	"""Les demandes que Machin player a reçues, dès qu'il y en a count."""
	found: list[Request] = []
	limit = time.monotonic() + WAITING
	while (len(found) < count) and (time.monotonic() < limit):
		found += player.requests()
		time.sleep(0.005)
	return found


def test_chaque_commande_du_contrat_a_son_cas() -> None:
	commands = {field.name for field in contract.Request.DESCRIPTOR.oneofs_by_name["command"].fields}
	assert {request.WhichOneof("command") for request, _read in ASKED.values()} == commands


@pytest.mark.parametrize("case", ASKED)
def test_une_demande_de_l_interface_se_lit(player: StateSocket, client: socket.socket, case: str) -> None:
	request, expected = ASKED[case]

	client.sendall(framed(request))

	assert received(player) == [expected]


@pytest.mark.parametrize("case", ASKED)
def test_une_demande_de_l_intranet_porte_son_compte_et_recoit_sa_reponse(player: StateSocket, case: str) -> None:
	request, expected = ASKED[case]
	answers: list[live.Answer] = []
	assert player.intranet is not None
	path = player.intranet
	asking = threading.Thread(target=lambda: answers.append(live.ask(path, request, "regie", WAITING)))
	asking.start()

	(read,) = received(player)
	read.respond(None)
	asking.join(WAITING)

	assert read == replace(expected, origin=INTRANET, user="regie", reply=read.reply)
	assert answers == [live.Answer(True)]
	assert not request.HasField("user"), "la demande de l'appelant ne change pas"


@pytest.mark.parametrize("case", REFUSED)
def test_une_demande_incomplete_de_l_intranet_est_refusee(player: StateSocket, case: str) -> None:
	assert player.intranet is not None

	answer = live.ask(player.intranet, REFUSED[case], "regie", WAITING)

	assert (answer.done, player.requests()) == (False, [])
	assert answer.reason not in (None, "")


@pytest.mark.parametrize("sender", [{"user": "regie"}, {"id": "a1"}])
def test_le_compte_et_l_identifiant_ne_viennent_que_de_l_intranet(sender: dict[str, str]) -> None:
	request = contract.Request(reread_grid=contract.RereadGrid(), **sender)  # type: ignore[arg-type]

	with pytest.raises(ValueError):
		read_request(request)


def test_un_champ_ajoute_plus_tard_ne_gene_pas_la_lecture() -> None:
	"""Une interface plus récente que Machin player : le champ 99, un entier, lui est inconnu."""
	later = contract.Request.FromString(SKIP.SerializeToString() + b"\x98\x06\x01")

	assert read_request(later) == Request("sound")


# ─── Le cadrage ────────────────────────────────────────────


def test_des_demandes_decoupees_ou_groupees_se_lisent_toutes(player: StateSocket, client: socket.socket) -> None:
	sent = framed(SKIP) + framed(ASKED["avancer"][0]) + framed(ASKED["relire la grille"][0])

	for byte in sent[:-3]:
		client.sendall(bytes([byte]))
	client.sendall(sent[-3:])

	assert received(player, 3) == [Request("sound"), Request(command=ADVANCE, event=12), Request(command=REREAD_GRID)]


def test_une_demande_illisible_est_ignoree_et_la_suivante_se_lit(
	player: StateSocket, client: socket.socket, caplog: pytest.LogCaptureFixture
) -> None:
	with caplog.at_level(logging.WARNING, logger="machincast"):
		client.sendall(b"\x02\xff\xff" + framed(SKIP))
		assert received(player) == [Request("sound")]

	assert len(caplog.records) == 1


def closed(client: socket.socket) -> bool:
	"""Plus rien à lire ; le système annonce une réinitialisation si Machin player ferme sans avoir tout lu."""
	try:
		return client.recv(4096) == b""
	except ConnectionResetError:
		return True


def test_une_demande_trop_longue_ferme_la_connexion(
	player: StateSocket, client: socket.socket, caplog: pytest.LogCaptureFixture
) -> None:
	limit = time.monotonic() + WAITING
	with caplog.at_level(logging.WARNING, logger="machincast"):
		client.sendall(framed(contract.Request(user="x" * MAXIMAL_SIZE)))
		while not closed(client):
			assert time.monotonic() < limit, "la connexion est restée ouverte"
			player.publish({"state": "dead_air"})

	assert (player.requests(), len(caplog.records)) == ([], 1)


def test_une_longueur_se_lit_sur_plusieurs_octets() -> None:
	message = contract.Request(user="x" * 300)

	assert list(Frames(400).feed(framed(message))) == [message.SerializeToString()]


def test_une_longueur_illisible_se_refuse() -> None:
	with pytest.raises(TooLong):
		list(Frames(400).feed(b"\xff" * 5))


def test_les_messages_d_avant_un_message_trop_long_sont_rendus() -> None:
	found = []

	with pytest.raises(TooLong):
		for frame in Frames(20).feed(framed(SKIP) + framed(contract.Request(user="x" * 30))):
			found.append(frame)

	assert found == [SKIP.SerializeToString()]

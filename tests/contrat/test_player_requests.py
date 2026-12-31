"""Suite de contrat des demandes à Machin player (https://github.com/dascritch/machincast/issues/1089).

Chaque demande passe par une vraie socket, envoyée comme le fait l'interface, puis par le serveur intranet
(machincast.webserver.live.ask), et se lit comme Machin player la traitera. Ni Qt, ni GStreamer, ni base.
"""

import logging
import socket
import threading
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from machincast.clock import FixedClock
from machincast.i18n import _
from machincast.player.state import (
	ADVANCE,
	CHANGE_DEFAULT_CROSSFADES,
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
from machincast.webserver.live import Answer, Outcome

WAITING = 5.0


def _crossfades(start: float | None = None, end: float | None = None, recede: str = "RECEDE_NEVER") -> contract.Request:
	changed = contract.ChangeDefaultCrossfades(start_seconds=start, end_seconds=end, recede=recede)
	return contract.Request(change_default_crossfades=changed)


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
	"changer les crossfades par défaut": (
		_crossfades(start=0, end=2.5),
		Request(command=CHANGE_DEFAULT_CROSSFADES, start_crossfade=timedelta(0), end_crossfade=timedelta(seconds=2.5)),
	),
	"n'avoir aucun crossfade par défaut": (_crossfades(), Request(command=CHANGE_DEFAULT_CROSSFADES)),
	"reculer les fondus dans le son": (
		_crossfades(recede="RECEDE_UNLESS_EDITED"),
		Request(command=CHANGE_DEFAULT_CROSSFADES, recede="unless_edited"),
	),
}
REFUSED = {
	"sans commande": contract.Request(),
	"interrompre on ne sait quoi": contract.Request(interrupt=contract.Interrupt()),
	"avancer sans dire quoi": contract.Request(advance=contract.Advance()),
	"insérer sans dire quoi": contract.Request(insert=contract.Insert()),
	"un crossfade par défaut négatif": _crossfades(start=-1),
	"un crossfade par défaut trop long": _crossfades(end=10.5),
	"un crossfade par défaut sans valeur": _crossfades(end=float("nan")),
	"des crossfades sans dire quand ils reculent": _crossfades(recede="RECEDE_UNSPECIFIED"),
	"insérer avec un blanc inconnu": contract.Request(insert=contract.Insert(bank_id=5, blank=9)),  # type: ignore[arg-type]
}
SKIP = ASKED["sauter le sonore"][0]


@pytest.fixture
def clock() -> FixedClock:
	return FixedClock(datetime(2026, 10, 14, 20, 0, tzinfo=UTC))


@pytest.fixture
def player(tmp_path: Path, clock: FixedClock) -> Iterator[StateSocket]:
	state = StateSocket(tmp_path / "run" / "etat.sock", tmp_path / "run" / "intranet.sock", clock)
	state.open_()
	state.publish(contract.State(status=contract.STATUS_DEAD_AIR))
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


def identified(request: contract.Request, identifier: str = "a1") -> contract.Request:
	"""La demande, avec son identifiant, celui que fournit l'appelant HTTP."""
	sent = contract.Request()
	sent.CopyFrom(request)
	sent.id = identifier
	return sent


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
	asking = threading.Thread(
		target=lambda: answers.append(live.ask(path, identified(request, "demande-1"), "regie", WAITING))
	)
	asking.start()

	(read,) = received(player)
	read.respond(None)
	asking.join(WAITING)

	assert read == replace(expected, origin=INTRANET, user="regie", reply="demande-1")
	assert answers == [live.Answer(Outcome.DONE)]
	assert not request.HasField("user"), "la demande de l'appelant ne change pas"


@pytest.mark.parametrize("case", REFUSED)
def test_une_demande_incomplete_de_l_intranet_est_refusee(player: StateSocket, case: str) -> None:
	assert player.intranet is not None

	answer = live.ask(player.intranet, identified(REFUSED[case]), "regie", WAITING)

	assert (answer.outcome, player.requests()) == (Outcome.REFUSED, [])
	assert answer.reason not in (None, "")


def test_sans_machin_player_la_demande_est_refusee(tmp_path: Path) -> None:
	request = identified(contract.Request(reread_grid=contract.RereadGrid()))

	answer = live.ask(tmp_path / "absente.sock", request, "regie", WAITING)

	assert answer == Answer(Outcome.REFUSED, _("Machin player is not broadcasting"))


def test_une_demande_envoyee_sans_reponse_est_d_issue_inconnue(player: StateSocket) -> None:
	"""La demande est arrivée, mais la diffusion ne l'a pas traitée avant le délai : elle a pu être faite."""
	assert player.intranet is not None
	request = identified(contract.Request(reread_grid=contract.RereadGrid()))

	answer = live.ask(player.intranet, request, "regie", 0.2)

	assert answer == Answer(Outcome.UNKNOWN, _("Machin player did not answer"))
	assert received(player) == [Request(command=REREAD_GRID, origin=INTRANET, user="regie", reply="a1")]


class Broadcast:
	"""La diffusion : à chaque pas, elle fait les demandes qu'elle prend, et y répond."""

	def __init__(self, player: StateSocket) -> None:
		self.player = player
		self.done: list[Request] = []
		self.refusal: str | None = None

	def step(self) -> None:
		for request in self.player.requests():
			self.done.append(request)
			request.respond(self.refusal)

	def answers(self, *asked: tuple[contract.Request, str]) -> list[live.Answer]:
		"""Les réponses à ces demandes, chacune d'un compte, envoyées ensemble par le serveur intranet."""
		assert self.player.intranet is not None
		path = self.player.intranet
		with ThreadPoolExecutor(len(asked)) as clients:
			waiting = [clients.submit(live.ask, path, request, user, WAITING) for request, user in asked]
			while not all(answer.done() for answer in waiting):
				self.step()
				time.sleep(0.005)
		return [answer.result() for answer in waiting]


@pytest.fixture
def broadcast(player: StateSocket) -> Broadcast:
	return Broadcast(player)


JINGLE = identified(contract.Request(insert=contract.Insert(sound_id=6)), "appui")
DONE = Answer(Outcome.DONE)


@pytest.mark.parametrize("refusal", [None, "no sequence on air"])
def test_une_demande_deja_recue_n_est_pas_rejouee(broadcast: Broadcast, refusal: str | None) -> None:
	"""Le même compte et le même identifiant reçoivent la réponse d'origine, sans nouvelle demande au player."""
	broadcast.refusal = refusal
	first = broadcast.answers((JINGLE, "regie"))
	broadcast.refusal = "autre réponse"

	assert broadcast.answers((JINGLE, "regie")) == first
	assert len(broadcast.done) == 1


def test_une_demande_renvoyee_avant_sa_reponse_attend_la_meme(broadcast: Broadcast) -> None:
	assert broadcast.answers((JINGLE, "regie"), (JINGLE, "regie"), (JINGLE, "regie")) == [DONE] * 3
	assert len(broadcast.done) == 1


def test_le_meme_identifiant_d_un_autre_compte_est_une_autre_demande(broadcast: Broadcast) -> None:
	assert broadcast.answers((JINGLE, "regie"), (JINGLE, "invite")) == [DONE, DONE]
	assert {request.user for request in broadcast.done} == {"regie", "invite"}


def test_une_reponse_s_oublie_au_bout_d_une_minute(broadcast: Broadcast, clock: FixedClock) -> None:
	"""L'animateur qui rappuie plus tard sur son bouton veut jouer de nouveau : lui répondre « faite » sans rien jouer
	serait faux."""
	broadcast.answers((JINGLE, "regie"))
	clock.advance(timedelta(seconds=59))
	assert (broadcast.answers((JINGLE, "regie")), len(broadcast.done)) == ([DONE], 1)

	clock.advance(timedelta(seconds=1))

	assert (broadcast.answers((JINGLE, "regie")), len(broadcast.done)) == ([DONE], 2)


def test_un_identifiant_deja_pris_refuse_une_autre_demande(broadcast: Broadcast) -> None:
	"""Un outil qui donne toujours le même identifiant l'apprend, au lieu de croire sa demande faite."""
	other = identified(contract.Request(insert=contract.Insert(sound_id=7)), "appui")
	broadcast.answers((JINGLE, "regie"))

	(answer,) = broadcast.answers((other, "regie"))

	assert answer == Answer(Outcome.REFUSED, "cet identifiant est déjà celui d'une autre demande")
	assert [request.sound for request in broadcast.done] == [6]


def test_une_demande_sans_identifiant_en_recoit_un(broadcast: Broadcast) -> None:
	"""Un plugin qui n'en donne pas a tout de même la réponse à sa demande, et chacune est jouée."""
	anonymous = contract.Request(insert=contract.Insert(sound_id=6))

	assert broadcast.answers((anonymous, "regie"), (anonymous, "regie")) == [DONE, DONE]
	assert len({request.reply for request in broadcast.done}) == 2


def test_chaque_demande_est_notee_au_journal_d_audit(player: StateSocket, caplog: pytest.LogCaptureFixture) -> None:
	assert player.intranet is not None
	request = identified(contract.Request(reread_grid=contract.RereadGrid()), "audit-1")
	with caplog.at_level(logging.INFO, logger="machincast.webserver.live"):
		asking = threading.Thread(target=lambda: live.ask(player.intranet, request, "regie", WAITING))
		asking.start()
		(read,) = received(player)
		read.respond(None)
		asking.join(WAITING)

	lines = [record.getMessage() for record in caplog.records if record.name == "machincast.webserver.live"]
	assert len(lines) == 1
	assert ("regie" in lines[0]) and ("audit-1" in lines[0])
	assert ("reread_grid" in lines[0]) and ("done" in lines[0])


@pytest.mark.parametrize("sender", [{"user": "regie"}, {"id": "a1"}])
def test_le_compte_et_l_identifiant_ne_viennent_que_de_l_intranet(sender: dict[str, str]) -> None:
	request = contract.Request(reread_grid=contract.RereadGrid(), **sender)  # type: ignore[arg-type]

	with pytest.raises(ValueError):
		read_request(request)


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
			player.publish(contract.State(status=contract.STATUS_DEAD_AIR))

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

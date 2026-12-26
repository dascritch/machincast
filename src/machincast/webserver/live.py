"""L'antenne en direct, pour l'API de l'intranet (https://github.com/dascritch/machincast/issues/540).

- Les sonores : celui en cours, et les 5 suivants, prochain compris, viennent de la socket d'état de Machin player
  (spec § 5.4), avec leur séquence, leur banque et leur événement, leur durée, et leur début et leur fin prévus ; les 5
  derniers diffusés, de l'airplay.
- Les événements : le précédent, celui en cours et le suivant, avec leurs heures de début et de fin, viennent de la
  grille (machincast.shared.grid.plan), sur la semaine d'avant et la semaine d'après ; un événement avancé ou terminé
  à la main, que seul Machin player connaît, ne l'est pas ici.

Avec le service, le serveur intranet tourne sous son propre compte, et lit la socket que Machin player lui réserve
(player.intranet_socket, https://github.com/dascritch/machincast/issues/549). Sans Machin player, l'état est
« stopped », sans sonore à venir. Par la même socket, ask envoie une demande à Machin player, au nom du compte de la
session, et attend sa réponse (https://github.com/dascritch/machincast/issues/593).
"""

import json
import secrets
import socket
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from machincast.clock import SystemClock
from machincast.i18n import _, logged
from machincast.shared.grid import Planned, plan, wall_hour
from machincast.shared.grid_repository import GridRepository
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import framed
from machincast.webserver import queries
from machincast.webserver.queries import Connection

FOLLOWING = 5
"""Sonores à venir, le prochain compris."""
HORIZON = timedelta(days=7)
"""Jusqu'où chercher, avant et après maintenant, l'événement précédent et le suivant."""
TIMEOUT = 1.0
"""Secondes pour lire le dernier état de Machin player."""
MAXIMUM_LINE = 1024 * 1024
STOPPED: dict[str, Any] = {"state": "stopped", "current": None, "next": None, "upcoming": []}


def read_state(path: Path, timeout: float = TIMEOUT) -> dict[str, Any]:
	"""Le dernier état que publie Machin player sur sa socket ; STOPPED sans lui."""
	received = b""
	try:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
			client.settimeout(timeout)
			client.connect(str(path))
			while (b"\n" not in received) and (len(received) < MAXIMUM_LINE):
				chunk = client.recv(65536)
				if chunk == b"":
					break
				received += chunk
		state = json.loads(received.split(b"\n", 1)[0])
	except (OSError, ValueError):
		return dict(STOPPED)
	if not isinstance(state, dict):
		return dict(STOPPED)
	return state


def _segments(planned: list[Planned]) -> list[tuple[datetime, datetime, Planned]]:
	"""Chaque moment où une occurrence est à l'antenne, dans l'ordre."""
	found = []
	for one in planned:
		for begins, ends in one.plays:
			found.append((begins, ends, one))
	found.sort(key=lambda segment: segment[0])
	return found


def _event(segment: tuple[datetime, datetime, Planned] | None, now: datetime) -> dict[str, Any] | None:
	"""Un événement et ses heures, avec leur décalage horaire ; None pour celle qui sort de la période cherchée : un fil musical à l'antenne
	depuis plus d'une semaine, ou qui le restera plus d'une semaine."""
	if segment is None:
		return None
	begins, ends, one = segment
	event = one.occurrence.event
	# La grille est en heure murale du poste ; l'API la donne avec son décalage.
	start: datetime | None = begins.astimezone()
	end: datetime | None = ends.astimezone()
	if begins <= now - HORIZON:
		start = None
	if ends >= now + HORIZON:
		end = None
	return {"id": event.id, "name": event.name, "priority": str(event.priority), "start": start, "end": end}


def events(repository: GridRepository, instant: datetime) -> dict[str, dict[str, Any] | None]:
	"""L'événement précédent, celui en cours et le suivant, d'après la grille, en heure murale du poste."""
	grid = repository.grid()
	now = wall_hour(instant)
	segments = _segments(plan(grid, now - HORIZON, now + HORIZON))
	current = None
	previous = None
	following = None
	for segment in segments:
		begins, ends, _one = segment
		if begins <= now < ends:
			current = segment
		if ends <= now:
			previous = segment
		if (begins > now) and (following is None):
			following = segment
	if (current is not None) and (previous is not None) and (previous[2] is current[2]):
		previous = None
	return {"previous": _event(previous, now), "current": _event(current, now), "next": _event(following, now)}


SOUND_FIELDS = (
	"sound_id",
	"type",
	"artist",
	"title",
	"location",
	"duration",
	"estimated_start",
	"start",
	"estimated_end",
	"event",
	"event_id",
	"event_start",
	"event_end",
	"sequence",
	"sequence_id",
	"bank",
	"bank_id",
)


def _sound(published: Any) -> dict[str, Any] | None:
	if not isinstance(published, dict):
		return None
	kept = {}
	for name in SOUND_FIELDS:
		if name in published:
			kept[name] = published[name]
	return kept


def live(connection: Connection, repository: GridRepository, state_socket: Path, instant: datetime) -> dict[str, Any]:
	"""L'antenne : l'heure, l'état, le texte public, le sonore en cours et sa position, les 5 suivants, les 5
	derniers, et les événements précédent, en cours et suivant."""
	state = read_state(state_socket)
	current = state.get("current")
	current_sound = _sound(current)
	public_text = None
	if isinstance(current, dict):
		public_text = current.get("public_text")
		if current_sound is not None:
			current_sound["position"] = current.get("position")
	following = []
	if state.get("next") is not None:
		following.append(_sound(state.get("next")))
	upcoming = state.get("upcoming")
	if isinstance(upcoming, list):
		for planned in upcoming:
			following.append(_sound(planned))
	return {
		"time": instant,
		"state": state.get("state", "stopped"),
		"public_text": public_text,
		"current": current_sound,
		"next": following[:FOLLOWING],
		"previous": queries.previous_plays(connection),
		"events": events(repository, instant),
	}


# ─── Les demandes à Machin player (https://github.com/dascritch/machincast/issues/593) ───

ANSWER = 5.0
"""Secondes pour recevoir la réponse de Machin player à une demande."""


@dataclass(frozen=True)
class Answer:
	"""La réponse de Machin player à une demande : faite, ou refusée avec sa raison, traduite."""

	done: bool
	reason: str | None = None


def ask(path: Path, request: contract.Request, user: str, timeout: float = ANSWER) -> Answer:
	"""Envoie une demande à Machin player, par la socket de l'intranet, au nom du compte de la session, et attend sa
	réponse : les états qu'il publie entre-temps sont passés. Sans Machin player, ou sans réponse à temps, la demande
	est refusée, avec sa raison."""
	identifier = secrets.token_hex(8)
	sent = contract.Request()
	sent.CopyFrom(request)
	sent.user = user
	sent.id = identifier
	clock = SystemClock()
	deadline = clock.now() + timedelta(seconds=timeout)
	received = b""
	try:
		with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
			client.settimeout(timeout)
			client.connect(str(path))
			client.sendall(framed(sent))
			while clock.now() < deadline:
				client.settimeout(max(0.01, (deadline - clock.now()).total_seconds()))
				chunk = client.recv(65536)
				if chunk == b"":
					break
				received += chunk
				answer = _answer(received, identifier)
				if answer is not None:
					return answer
				received = received[received.rfind(b"\n") + 1 :]
	except (FileNotFoundError, ConnectionRefusedError):
		return Answer(False, _("Machin player is not broadcasting"))
	except OSError:
		pass
	return Answer(False, _("Machin player did not answer"))


def _answer(received: bytes, identifier: str) -> Answer | None:
	"""La réponse à la demande, parmi les lignes complètes reçues ; None si elle n'y est pas encore."""
	for line in received.split(b"\n")[:-1]:
		try:
			message = json.loads(line)
		except ValueError:
			message = None
		if (isinstance(message, dict)) and (message.get("reply") == identifier):
			if message.get("done") is True:
				return Answer(True)
			return Answer(False, logged(str(message.get("reason", ""))))
	return None

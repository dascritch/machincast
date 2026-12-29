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

import contextlib
import logging
import secrets
import socket
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any

from google.protobuf.message import DecodeError

from machincast.clock import SystemClock
from machincast.i18n import _, logged
from machincast.shared.grid import Planned, plan, wall_hour
from machincast.shared.grid_repository import GridRepository
from machincast.shared.protocol import player_pb2 as contract
from machincast.shared.protocol.framing import TooLong, framed, received
from machincast.shared.protocol.reading import LONGEST_PUBLICATION, given, last_state, local, reference, word
from machincast.webserver.antenna_repository import AntennaRepository

log = logging.getLogger(__name__)

FOLLOWING = 5
"""Sonores à venir, le prochain compris."""
HORIZON = timedelta(days=7)
"""Jusqu'où chercher, avant et après maintenant, l'événement précédent et le suivant."""
TIMEOUT = 1.0
"""Secondes pour lire le dernier état de Machin player."""


def read_state(path: Path, timeout: float = TIMEOUT) -> contract.State:
	"""Le dernier état que publie Machin player sur sa socket ; à l'arrêt sans lui."""
	return (last_state(path, timeout)) or (contract.State(status=contract.STATUS_STOPPED))


def status(state: contract.State) -> str:
	"""« playing », « dead_air » ou « stopped »."""
	return word(contract.Status, state.status)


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


def _iso(instant: datetime | None) -> str | None:
	if instant is None:
		return None
	return instant.isoformat()


def _sound(sound: contract.Sound) -> dict[str, Any]:
	"""Ce que l'API dit d'un sonore, à l'antenne ou à venir."""
	sequence_id, sequence = reference(sound, "sequence")
	bank_id, bank = reference(sound, "bank")
	return {
		"sound_id": sound.id,
		"type": word(contract.SoundType, sound.type),
		"artist": given(sound, "artist"),
		"title": given(sound, "title"),
		"location": given(sound, "location"),
		"duration": given(sound, "duration_seconds"),
		"event": sound.event.name,
		"event_id": sound.event.id,
		"event_start": given(sound.event, "wall_start"),
		"event_end": given(sound.event, "wall_end"),
		"sequence": sequence,
		"sequence_id": sequence_id,
		"bank": bank,
		"bank_id": bank_id,
	}


def _playing(playing: contract.PlayingSound) -> dict[str, Any]:
	return {
		**_sound(playing.sound),
		"start": _iso(local(playing.start)),
		"estimated_end": _iso(local(given(playing, "estimated_end"))),
		"position": playing.position_seconds,
	}


def _planned(planned: contract.PlannedSound) -> dict[str, Any]:
	return {
		**_sound(planned.sound),
		"estimated_start": _iso(local(given(planned, "estimated_start"))),
		"estimated_end": _iso(local(given(planned, "estimated_end"))),
	}


def live(
	antenna: AntennaRepository, repository: GridRepository, state_socket: Path, instant: datetime
) -> dict[str, Any]:
	"""L'antenne : l'heure, l'état, le texte public, le sonore en cours et sa position, les 5 suivants, les 5
	derniers, et les événements précédent, en cours et suivant."""
	state = read_state(state_socket)
	current = None
	public_text = None
	if state.HasField("current"):
		current = _playing(state.current)
		public_text = given(state.current.sound, "public_text")
	following = [_planned(planned) for planned in state.upcoming]
	if state.HasField("next"):
		following.insert(0, _planned(state.next))
	previous = [asdict(play) for play in antenna.previous_plays()]
	return {
		"time": instant,
		"state": status(state),
		"public_text": public_text,
		"current": current,
		"next": following[:FOLLOWING],
		"previous": previous,
		"events": events(repository, instant),
	}


# ─── Les demandes à Machin player (https://github.com/dascritch/machincast/issues/593) ───

ANSWER = 5.0
"""Secondes pour recevoir la réponse de Machin player à une demande."""


class Outcome(StrEnum):
	"""L'issue d'une demande à Machin player : faite, refusée, ou inconnue (envoyée sans réponse reçue)."""

	DONE = "done"
	REFUSED = "refused"
	UNKNOWN = "unknown"


@dataclass(frozen=True)
class Answer:
	"""La réponse de Machin player à une demande : faite, refusée avec sa raison traduite, ou d'issue inconnue."""

	outcome: Outcome
	reason: str | None = None


NO_ANSWER = Answer(Outcome.UNKNOWN, _("Machin player did not answer"))
"""La demande est partie, sans réponse à temps : elle a pu être faite."""


def ask(path: Path, request: contract.Request, user: str, timeout: float = ANSWER) -> Answer:
	"""Envoie à Machin player, par la socket de l'intranet, la demande, au nom du compte de la session, et attend sa
	réponse : les états qu'il publie entre-temps sont passés. L'appelant qui veut pouvoir la renvoyer sans qu'elle soit
	rejouée lui donne un identifiant, Request.id ; sans lui, elle en reçoit un, qui ne sert qu'à sa réponse. Une
	connexion refusée avant tout envoi est un échec certain, refusé ; une absence de réponse après envoi est d'issue
	inconnue. Chaque demande laisse une ligne d'audit : le compte, l'identifiant, la commande et l'issue, sans donnée
	sensible."""
	sent = contract.Request()
	sent.CopyFrom(request)
	sent.user = user
	if sent.id == "":
		sent.id = secrets.token_hex(8)
	answer = _exchange(path, sent, timeout)
	command = request.WhichOneof("command")
	log.info(
		_("request to Machin player from “{user}”, identifier “{identifier}”, command “{command}”: {outcome}").format(
			user=user, identifier=sent.id, command=command, outcome=answer.outcome.value
		)
	)
	return answer


def _exchange(path: Path, sent: contract.Request, timeout: float) -> Answer:
	"""Envoie la demande déjà identifiée et attend la réponse qui porte son identifiant."""
	with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as client:
		client.settimeout(timeout)
		try:
			client.connect(str(path))
		except OSError:
			# Aucun octet n'est parti : l'échec est certain.
			return Answer(Outcome.REFUSED, _("Machin player is not broadcasting"))
		with contextlib.suppress(OSError, DecodeError, TooLong):
			client.sendall(framed(sent))
			return _awaited(client, sent.id, timeout)
	return NO_ANSWER


def _awaited(client: socket.socket, identifier: str, timeout: float) -> Answer:
	"""La réponse à cette demande, partie : sans elle à temps, son issue est inconnue."""
	clock = SystemClock()
	deadline = clock.now() + timedelta(seconds=timeout)
	for frame in received(client, LONGEST_PUBLICATION):
		reply = contract.Publication.FromString(frame).reply
		if reply.request_id == identifier:
			return _reply(reply)
		client.settimeout(max(0.01, (deadline - clock.now()).total_seconds()))
	return NO_ANSWER


def _reply(reply: contract.Reply) -> Answer:
	if reply.done:
		return Answer(Outcome.DONE)
	return Answer(Outcome.REFUSED, logged(reply.reason))

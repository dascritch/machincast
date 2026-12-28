"""Ce que Machin player a répondu aux demandes identifiées de l'intranet (https://github.com/dascritch/machincast/issues/1174).

Sans réponse à temps, un client ne sait pas si sa demande est faite : il la renvoie avec le même identifiant, et reçoit la
réponse de la première, sans qu'elle soit rejouée. Une réponse s'oublie au bout de REMEMBERED : l'animateur qui rappuie plus
tard sur son bouton veut jouer de nouveau.

Seul le fil de la diffusion s'en sert, quand il prend les demandes dans la file (StateSocket.requests) : rien n'est partagé
avec les fils des clients.
"""

import dataclasses
import functools
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING

from machincast.clock import Clock
from machincast.i18n import N_
from machincast.shared.protocol import player_pb2 as contract

if TYPE_CHECKING:
	from machincast.player.state import Request

REMEMBERED = timedelta(minutes=1)
TAKEN = N_("this identifier is already that of another request")


@dataclass
class _Known:
	"""Une demande reçue, et sa réponse, une fois donnée."""

	request: "Request"
	waiting: list[Callable[[contract.Reply], None]] = field(default_factory=list)
	"""Les clients qui l'ont faite avant sa réponse, et qui l'attendent."""
	reply: contract.Reply | None = None
	until: datetime | None = None
	"""Quand sa réponse s'oublie."""


class Replies:
	def __init__(self, clock: Clock) -> None:
		self.clock = clock
		self._known: dict[tuple[str | None, str], _Known] = {}
		"""Par compte et identifiant."""

	def to_do(self, request: "Request") -> "Request | None":
		"""La demande à faire, dont la réponse sera retenue ; None pour une demande déjà reçue, qui a la réponse de la
		première, ou pour un identifiant déjà pris, refusé."""
		if (request.reply is None) or (request.answer is None):
			return request
		self._forget()
		known = self._known.setdefault((request.user, request.reply), _Known(request))
		if known.request != request:
			request.respond(TAKEN)
			return None
		if known.reply is not None:
			request.answer(known.reply)
			return None
		known.waiting.append(request.answer)
		if known.request is not request:
			return None
		return dataclasses.replace(request, answer=functools.partial(self._settle, known))

	def _settle(self, known: _Known, reply: contract.Reply) -> None:
		known.reply = reply
		known.until = self.clock.now() + REMEMBERED
		for answer in known.waiting:
			answer(reply)

	def _forget(self) -> None:
		now = self.clock.now()
		self._known = {key: known for key, known in self._known.items() if (known.until is None) or (known.until > now)}

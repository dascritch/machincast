"""Les modes d'envoi disponibles (https://github.com/dascritch/machincast/issues/1138) : celui du plugin, HTTP,
et ceux que d'autres plugins donnent au point « push.transports »."""

from collections.abc import Iterable, Sequence
from typing import TYPE_CHECKING

from machincast.plugins.points import Points
from machincast_push.http_transport import Http
from machincast_push.messages import Messenger, Social
from machincast_push.model import Destination
from machincast_push.rendering import Rendered
from machincast_push.texts import t
from machincast_push.transport import POINT, Outcome, Transport

if TYPE_CHECKING:
	from machincast_push.panel import Editor, Panel


class Missing(Transport):
	"""Le mode d'envoi d'une destination dont le plugin n'est pas activé : rien ne part, et la destination le dit."""

	def __init__(self, name: str) -> None:
		self.name = name

	def label(self) -> str:
		return t("{mode} (plugin not enabled)").format(mode=self.name)

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		return Outcome(success=False, reason=self._reason())

	def panel(self, editor: "Editor") -> "Panel":
		from machincast_push.panel import NotePanel

		return NotePanel(editor, f"missing_{self.name}", self._reason)

	def notice(self, destinations: Sequence[Destination]) -> str:
		names = ", ".join(destination.display() for destination in destinations)
		return t("{destinations}: {reason}").format(destinations=names, reason=self._reason())

	def _reason(self) -> str:
		return t("the plugin of the sending mode “{mode}” is not enabled").format(mode=self.name)


class Transports:
	"""Les modes d'envoi, demandés aux plugins à chaque usage : ils se chargent après « push »."""

	def __init__(self, points: Points) -> None:
		self.points = points

	def offered(self) -> dict[str, Transport]:
		"""Chaque mode par son nom, HTTP d'abord."""
		answers = self.points.collect(POINT)
		others = {answer.name: answer for _plugin, answer in answers if isinstance(answer, Transport)}
		return {Http.name: Http(), **others}

	def channels(self) -> dict[str, Transport]:
		"""Les modes qui écrivent à une personne ou à une équipe, et non en public."""
		found = self.offered().items()
		return {name: one for name, one in found if (isinstance(one, Messenger)) and (not isinstance(one, Social))}

	def of(self, destination: Destination) -> Transport:
		return self.offered().get(destination.transport, Missing(destination.transport))

	def attempt(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		return self.of(destination).attempt(destination, documents)

	def trial(self, destination: Destination, documents: Sequence[Rendered]) -> Outcome:
		return self.of(destination).trial(destination, documents)

	def is_message(self, destination: Destination) -> bool:
		return self.of(destination).message

	def notices(self, destinations: Iterable[Destination]) -> list[str]:
		"""Ce que chaque mode signale de ses destinations, prises par leur nom."""
		by_mode: dict[str, list[Destination]] = {}
		for destination in sorted(destinations, key=Destination.display):
			by_mode.setdefault(destination.transport, []).append(destination)
		notices = [self.of(theirs[0]).notice(theirs) for theirs in by_mode.values()]
		return list(filter(None, notices))

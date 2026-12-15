"""L'état de chaque flux, que Machin player écrit et que Machin interface lit
(https://github.com/dascritch/machincast/issues/822).

Un paramètre de la table parameters du cœur par destination, de portée SCOPE, de même nom : ses réglages en clair disent
où en est le flux, LIVE, CONNECTING, RETRY (la connexion a échoué, une autre est prévue), FAILED (le nombre maximum de
tentatives est atteint) ou STOPPED. Machin player l'écrit à chaque changement, et le redonne toutes les HEARTBEAT
secondes : un état plus ancien que STALE secondes est celui d'un Machin player qui ne tourne plus, et ne compte pas.
L'interface en tire la colonne « live » du tableau, avec le témoin du titre de sa fenêtre, et les messages de son bandeau.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from machincast.shared import parameters
from machincast_streaming.destinations import Connection
from machincast_streaming.texts import t

SCOPE = "streaming-state"
LIVE = "live"
CONNECTING = "connecting"
RETRY = "retry"
FAILED = "failed"
STOPPED = "stopped"
HEARTBEAT = 30.0
"""Secondes entre deux écritures d'un état inchangé."""
STALE = 90.0
"""Secondes après lesquelles un état n'est plus celui d'un Machin player qui tourne."""
WARNING = "⚠"
"""Le témoin d'un flux en incident."""


@dataclass(frozen=True)
class State:
	name: str
	state: str
	attempt: int = 0
	maximum: int = 0
	reason: str = ""
	until: datetime | None = None
	"""Pour RETRY, l'instant de la prochaine tentative."""
	alert: bool = True
	at: datetime | None = None
	"""L'instant où Machin player a écrit cet état."""

	def public(self) -> dict[str, Any]:
		until = ""
		if self.until is not None:
			until = self.until.isoformat()
		at = ""
		if self.at is not None:
			at = self.at.isoformat()
		return {
			"state": self.state,
			"attempt": self.attempt,
			"maximum": self.maximum,
			"reason": self.reason,
			"until": until,
			"alert": self.alert,
			"at": at,
		}

	def fresh(self, now: datetime) -> bool:
		return (self.at is not None) and (now - self.at < timedelta(seconds=STALE))


def _instant(value: object) -> datetime | None:
	if (not isinstance(value, str)) or (value == ""):
		return None
	try:
		return datetime.fromisoformat(value)
	except ValueError:
		return None


def _integer(value: object) -> int:
	if (isinstance(value, bool)) or (not isinstance(value, int)):
		return 0
	return value


def _from(parameter: parameters.Parameter) -> State:
	public = parameter.public
	reason = public.get("reason")
	state = public.get("state")
	return State(
		parameter.name,
		(state) if (isinstance(state, str)) else (STOPPED),
		_integer(public.get("attempt")),
		_integer(public.get("maximum")),
		(reason) if (isinstance(reason, str)) else (""),
		_instant(public.get("until")),
		public.get("alert") is not False,
		_instant(public.get("at")),
	)


def write_state(connection: Connection, state: State) -> None:
	"""Machin player, au rôle de la lecture."""
	with connection.transaction():
		parameters.write(connection, (SCOPE, state.name), state.public(), {}, None)


def read_states(connection: Connection) -> dict[str, State]:
	"""Les états, par nom de destination."""
	found = {}
	for parameter in parameters.read_scope(connection, SCOPE, None):
		found[parameter.name] = _from(parameter)
	return found


def countdown(seconds: float) -> str:
	"""« 0:07 », « 1:05 » : les secondes qui restent, au format X:XX."""
	remaining = max(int(seconds + 0.999), 0)
	return f"{remaining // 60}:{remaining % 60:02d}"


def message(state: State, now: datetime) -> str | None:
	"""Le message du bandeau de l'interface, ou None : un flux sans échec, ou qui n'alerte pas, n'en a pas."""
	if not state.alert:
		return None
	if state.state == RETRY:
		left = 0.0
		if state.until is not None:
			left = (state.until - now).total_seconds()
		return t("Connection to the streaming server for {name} refused: {reason}. Reconnecting in {delay}").format(
			name=state.name, reason=state.reason, delay=countdown(left)
		)
	if (state.state == CONNECTING) and (state.attempt > 1):
		return t("Trying to connect to the streaming server for {name}").format(name=state.name)
	if state.state == FAILED:
		return t("Unable to connect to the streaming server for {name}: {reason}").format(
			name=state.name, reason=state.reason
		)
	return None

"""Les états que les tests publient à la place de Machin player (https://github.com/dascritch/machincast/issues/1090).

Un scénario ne dit que ce qui lui importe : published complète chaque sonore de ce que le contrat exige, puis le traduit
comme le fait Machin player.
"""

from typing import Any

from machincast.player.publication import state_message
from machincast.shared.protocol import player_pb2 as contract

SOUND = {
	"type": "file",
	"event": "Continue",
	"event_id": 1,
	"event_priority": "background_programming",
}
PLAYING = {**SOUND, "start": "2026-10-21T09:00:00+02:00", "position": 0.0}


def published(message: dict[str, Any]) -> contract.State:
	"""L'état que dit ce message, chaque sonore complété."""
	complete = dict(message)
	for place in ("current", "outgoing"):
		if message.get(place) is not None:
			complete[place] = {**PLAYING, **message[place]}
	if message.get("next") is not None:
		complete["next"] = {**SOUND, **message["next"]}
	complete["upcoming"] = [{**SOUND, **sound} for sound in message.get("upcoming", ())]
	return state_message(complete)

"""L'enregistrement du direct : un feed ou une entrée audio s'enregistre pendant sa diffusion, à sa source, pour le remonter ou
le rediffuser sans les traitements de l'antenne (https://github.com/dascritch/machincast/issues/733).

- Dans Machin cast, « cast.sound_start » commence l'enregistrement d'un sonore qui suit un feed choisi, et finit le
  précédent ; « cast.air_stop » le finit aussi (machincast_live_recording.recorder). Machin cast ouvre lui-même la source
  (machincast_live_recording.live_source) : une panne de l'enregistrement ne peut pas atteindre la diffusion.
- Dans Machin interface, la fenêtre du plugin, menu « Plugins », choisit les feeds, le répertoire et le format
  (machincast_live_recording.window) ; « cast.order » y vérifie que Machin cast peut écrire dans le répertoire.

Les réglages sont un paramètre de la table parameters du cœur (machincast_live_recording.recordings).
"""

import functools
import json
from collections.abc import Mapping
from datetime import datetime
from typing import Any

from machincast.plugins import Plugin
from machincast.shared import cast_orders
from machincast.shared.protocol import player_pb2 as contract
from machincast_live_recording.recordings_postgres import PostgresRecordings


def on_air(plugin: Plugin) -> str | None:
	"""L'adresse du stream à l'antenne, vide pour un fichier ou un blanc ; None sans nouvelle de Machin player."""
	playing = plugin.context.playing
	if playing is None:
		return None
	if playing.current.sound.type != contract.SOUND_TYPE_STREAM:
		return ""
	return str(playing.current.sound.location)


def register(plugin: Plugin) -> None:
	"""S'abonne aux points du binaire qui le charge ; seul Machin interface importe Qt, seul Machin cast GStreamer."""
	configuration = plugin.context.configuration
	open_recordings = plugin.repository(functools.partial(PostgresRecordings, key=configuration.parameters.key))
	if plugin.context.executable == "Machin_cast":
		from machincast_live_recording.live_source import LiveSource
		from machincast_live_recording.recorder import Recorder, unwritable

		def order(data: Mapping[str, Any]) -> dict[str, str]:
			return {"problem": unwritable(json.loads(data["content"])["directory"])}

		recorder = Recorder(
			open_recordings,
			functools.partial(on_air, plugin),
			lambda address, authentication: LiveSource(address, configuration.audio, authentication),
			lambda: datetime.now().astimezone(),
		)
		plugin.on("cast.sound_start", recorder.sound_start)
		plugin.on("cast.air_stop", recorder.air_stop)
		plugin.on("cast.order", order)
		return
	from machincast_live_recording.window import RecordingSettings

	ask = functools.partial(cast_orders.ask, configuration.player.state_socket, plugin.manifest.name)
	plugin.on("interface.plugin_window", lambda data: RecordingSettings(open_recordings, ask, data.get("parent")))

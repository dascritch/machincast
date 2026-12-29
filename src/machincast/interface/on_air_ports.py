"""Ce que l'onglet Antenne reçoit de la fenêtre principale pour lire la base et interroger les plugins
(https://github.com/dascritch/machincast/issues/1159), comme machincast.interface.sound_ports pour le son."""

from dataclasses import dataclass

from machincast.interface.cuts_repository import CutsRepository
from machincast.interface.insertions_repository import InsertionsRepository
from machincast.interface.on_air_repository import OnAirRepository
from machincast.interface.plugin_questions import AskPlugins


@dataclass(frozen=True)
class OnAirPorts:
	on_air: OnAirRepository
	cuts: CutsRepository
	insertions: InsertionsRepository
	ask_plugins: AskPlugins

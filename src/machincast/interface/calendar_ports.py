"""Ce que le calendrier reçoit de la fenêtre principale pour lire la base et interroger les plugins
(https://github.com/dascritch/machincast/issues/1159), comme machincast.interface.on_air_ports pour l'onglet Antenne."""

from dataclasses import dataclass

from machincast.interface.calendar_repository import CalendarRepository
from machincast.interface.event_sessions_repository import EventSessionsRepository
from machincast.interface.plugin_questions import AskPlugins
from machincast.shared.grid_repository import GridRepository


@dataclass(frozen=True)
class CalendarPorts:
	calendar: CalendarRepository
	grid: GridRepository
	"""La grille en vigueur, qu'une session rétablie ou décalée ne doit pas chevaucher."""
	sessions: EventSessionsRepository
	ask_plugins: AskPlugins

"""Les documents d'une suite de passages qu'écrivent Machin player et, réduits aux passages montrés, l'onglet Simulation
de l'interface (https://github.com/dascritch/machincast/issues/827)."""

from collections.abc import Sequence
from datetime import datetime

from machincast import templating
from machincast.i18n import _

YES_NO = {True: "yes", False: "no"}
"""Les valeurs d'un oui ou non dans les CSV."""

type Entry = tuple[str, str, int]
"""L'emplacement, l'artiste et le titre, et la durée en secondes, -1 si elle n'est pas connue."""


def pls(played: Sequence[Entry]) -> str:
	"""Une playlist .pls, dans l'ordre donné."""
	entries = []
	for number, (location, title, duration) in enumerate(played, start=1):
		entries += [f"File{number}={location}", f"Title{number}={(title) or (location)}", f"Length{number}={duration}"]
	return "\n".join(["[playlist]", *entries, f"NumberOfEntries={len(played)}", "Version=2", ""])


def simulation_page(
	rows: Sequence[Sequence[str]], anomalies: Sequence[tuple[str, str]], start: datetime, end: datetime
) -> str:
	"""La page HTML d'une simulation : la période, le tableau de ses passages, du début à la banque, ses alertes et
	incidents, chacun avec son niveau ; du gabarit simulation.html.jinja
	(https://github.com/dascritch/machincast/issues/736)."""
	period = _("from {start:%Y-%m-%d %H:%M} to {end:%Y-%m-%d %H:%M}").format(
		start=start.astimezone(), end=end.astimezone()
	)
	return templating.DOCUMENTS.render(
		"simulation.html.jinja", period=period, count=len(rows), anomalies=anomalies, rows=rows
	)

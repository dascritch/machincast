"""Ce que le plugin dit des rediffusions dans l'onglet Événements de Machin interface, par le point
« interface.events_list » (https://github.com/dascritch/machincast/issues/664) : sa récurrence, « Rediffusion de
« Matinale », J+1 », et sa liste vide, qui n'est pas une anomalie : elle rejoue la session de sa source."""

from machincast.interface.lists import EventNote
from machincast_rerun import queries, replay
from machincast_rerun.queries import Connection
from machincast_rerun.section import offset_label
from machincast_rerun.texts import t


def notes(connection: Connection) -> dict[int, EventNote]:
	"""Les notes du plugin, par identifiant d'événement."""
	found: dict[int, EventNote] = {}
	with connection.transaction():
		lines = queries.all_reruns(connection)
	for identifier, stored, name in lines:
		rerun = replay.read({replay.KEY: stored})
		if rerun is not None:
			text = t("Rerun of “{name}”, {offset}").format(
				name=(name) or ("?"), offset=offset_label(rerun.offset, None)
			)
			found[int(str(identifier))] = EventNote(recurrence=text, replaces_items=True)
	return found

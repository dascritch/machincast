"""Ce que le plugin dit des rediffusions dans l'onglet Événements de Machin interface, par le point
« interface.events_list » (https://github.com/dascritch/machincast/issues/664) : sa récurrence, « Rediffusion de
« Matinale », J+1 », et sa liste vide, qui n'est pas une anomalie : elle rejoue la session de sa source."""

from machincast.interface.lists import EventNote
from machincast_rerun.reruns_repository import RerunsRepository
from machincast_rerun.section import offset_label
from machincast_rerun.texts import t


def notes(repository: RerunsRepository) -> dict[int, EventNote]:
	"""Les notes du plugin, par identifiant d'événement."""
	found: dict[int, EventNote] = {}
	for event, rerun, name in repository.all_reruns():
		text = t("Rerun of “{name}”, {offset}").format(name=(name) or ("?"), offset=offset_label(rerun.offset, None))
		found[event] = EventNote(recurrence=text, replaces_items=True)
	return found

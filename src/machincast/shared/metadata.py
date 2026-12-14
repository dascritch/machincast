"""Les métadonnées d'un événement, qu'un plugin peut donner (https://github.com/dascritch/machincast/issues/649) :
ses liens, ses textes, ses adresses et ses images, que le push et les calendriers exportés publient.

Le point du cœur « grid.event_metadata » est demandé avec « event », l'identifiant de l'événement, ou None pour les
champs eux-mêmes, chacun avec la valeur de la radio, vide sans elle. Le plugin répond un objet, la valeur de chaque
champ par son nom, en texte ; un champ sans valeur n'y est pas. Le premier plugin qui donne un champ l'emporte ; une
réponse qui n'est pas un objet, ou une valeur qui n'est pas un texte, est ignorée.
"""

from collections.abc import Mapping

from machincast import plugins

EVENT_METADATA = "grid.event_metadata"
"""Le point d'extension des métadonnées d'un événement (machincast.plugins.points.CORE)."""


class Values(dict[str, str]):
	"""Les métadonnées d'un événement, par nom de champ : un champ sans valeur est vide, pour qu'un modèle du push
	l'écrive sans erreur, event(0).metadata.podcast."""

	def __missing__(self, _name: str) -> str:
		return ""


def _collected(event: int | None) -> Values:
	found = Values()
	for _plugin, answer in plugins.active().points.collect(EVENT_METADATA, {"event": event}):
		if isinstance(answer, Mapping):
			for name, value in answer.items():
				if (isinstance(name, str)) and (isinstance(value, str)) and (name not in found):
					found[name] = value
	return found


def event_metadata(event: int) -> Values:
	"""Les métadonnées de l'événement, par nom de champ ; vide sans plugin qui en donne."""
	return _collected(event)


def fields() -> Values:
	"""Les champs de métadonnées, chacun avec la valeur de la radio, vide sans elle."""
	return _collected(None)

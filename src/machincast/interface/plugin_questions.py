"""Ce qu'un écran demande aux plugins (https://github.com/dascritch/machincast/issues/1159).

Un point peut donner à chaque plugin son dépôt, construit sur la connexion de l'interface : l'écran reçoit de quoi poser
sa question, et ne voit pas cette connexion."""

import logging
from collections.abc import Callable, Iterable

log = logging.getLogger(__name__)

type AskPlugins = Callable[[str, dict[str, object]], list[tuple[str, object]]]
"""Pose cette question, avec ces données, à chaque plugin abonné : son nom et sa réponse, comme
machincast.plugins.points.Points.collect."""
type TellPlugins = Callable[[str, dict[str, object]], None]
"""Prévient chaque plugin abonné, sans attendre de réponse, comme machincast.plugins.points.Points.notify."""


def of_kind[Answer](
	answers: Iterable[tuple[str, object]], kind: type[Answer], expected: str
) -> list[tuple[str, Answer]]:
	"""Les réponses de ce type, chacune avec son plugin ; une autre est consignée, et laissée. expected : ce que dit alors
	le journal, avec le champ {plugin}."""
	found = []
	for plugin, answer in answers:
		if isinstance(answer, kind):
			found.append((plugin, answer))
		else:
			log.warning(expected.format(plugin=plugin))
	return found

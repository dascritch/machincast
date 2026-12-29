"""Ce qu'un écran demande aux plugins (https://github.com/dascritch/machincast/issues/1159).

Un point peut donner à chaque plugin son dépôt, construit sur la connexion de l'interface : l'écran reçoit de quoi poser
sa question, et ne voit pas cette connexion."""

from collections.abc import Callable

type AskPlugins = Callable[[str, dict[str, object]], list[tuple[str, object]]]
"""Pose cette question, avec ces données, à chaque plugin abonné : son nom et sa réponse, comme
machincast.plugins.points.Points.collect."""
type TellPlugins = Callable[[str, dict[str, object]], None]
"""Prévient chaque plugin abonné, sans attendre de réponse, comme machincast.plugins.points.Points.notify."""

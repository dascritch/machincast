"""Une photographie que personne ne change (https://github.com/dascritch/machincast/issues/1155) : ce que le cœur donne
aux plugins, à chacun la même valeur, sans qu'un plugin change ce que reçoit le suivant, ni ce que garde le cœur.

Les collections sont figées jusqu'aux feuilles. Une feuille reste telle quelle : un nombre, un texte, une date, un type
déjà figé, ou, dans l'interface, un objet de Qt, que le plugin complète, comme un menu.
"""

from collections.abc import Mapping
from types import MappingProxyType
from typing import Any


def frozen(value: Any) -> Any:
	"""La même valeur, en collections immuables : un dictionnaire en lecture seule, un tuple, un frozenset. Pour
	l'écrire en JSON : json.dumps(value, default=dict)."""
	if isinstance(value, Mapping):
		return MappingProxyType({key: frozen(item) for key, item in value.items()})
	if type(value) in (list, tuple):
		return tuple(frozen(item) for item in value)
	if isinstance(value, set):
		return frozenset(value)
	return value

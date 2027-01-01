"""Les filtres d'un tableau dans une requête (https://github.com/dascritch/machincast/issues/827,
machincast.interface.filters) : la recherche, les listes et le journal des incidents."""

from collections.abc import Mapping, Sequence

from machincast.interface.filters import Filter, Operator

CONDITIONS = {Operator.IS: "{column} = %s", Operator.INSIDE: "starts_with({column}, %s)"}
KEPT = {True: "IS TRUE", False: "IS NOT TRUE"}
"""Cacher ce qui répond garde aussi les lignes où la colonne n'a pas d'objet, NULL."""


def conditions(filters: Sequence[Filter], columns: Mapping[str, str]) -> str:
	"""Chaque filtre, après un AND. columns : ce que la requête compare, par clé de colonne, une constante du code. Les
	valeurs, dans le même ordre, sont celles de values."""
	return "".join(f" AND ({_compared(filter_, columns)}) {KEPT[filter_.keeps]}" for filter_ in filters)


def _compared(filter_: Filter, columns: Mapping[str, str]) -> str:
	return CONDITIONS[filter_.operator].format(column=columns[filter_.column])


def values(filters: Sequence[Filter]) -> list[str]:
	return [filter_.value for filter_ in filters]

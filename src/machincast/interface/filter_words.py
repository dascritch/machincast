"""Ce que disent les filtres d'un tableau (https://github.com/dascritch/machincast/issues/827) : les entrées du clic droit,
et les pilules."""

from collections.abc import Mapping
from dataclasses import dataclass, replace

from machincast.i18n import _
from machincast.interface.filters import Filter, Operator

LONGEST = 48
"""Les caractères d'une valeur, au plus, dans une entrée de menu."""


@dataclass(frozen=True)
class Words:
	"""Les textes d'une colonne ; vide, elle n'offre pas ce filtre."""

	only: str = ""
	hide: str = ""
	pill: str = ""
	pill_hidden: str = ""
	only_empty: str = ""
	hide_empty: str = ""
	"""Pour une colonne qui n'est pas renseignée."""
	pill_empty: str = ""
	pill_filled: str = ""

	def entry(self, filter_: Filter) -> str:
		"""L'entrée du menu qui pose ce filtre, sans sa valeur."""
		return {
			(True, True): self.only_empty,
			(True, False): self.hide_empty,
			(False, True): self.only,
			(False, False): self.hide,
		}[(filter_.value == "", filter_.keeps)]

	def said(self, filter_: Filter) -> str:
		"""Sa pilule, sans sa valeur."""
		return {
			(True, True): self.pill_empty,
			(True, False): self.pill_filled,
			(False, True): self.pill,
			(False, False): self.pill_hidden,
		}[(filter_.value == "", filter_.keeps)]


WORDS: Mapping[str, Words] = {
	"artist": Words(
		_("Only the artist “{value}”"),
		_("Hide the artist “{value}”"),
		_("Artist: {value}"),
		_("Except artist: {value}"),
		_("Only the sounds without an artist"),
		_("Hide the sounds without an artist"),
		_("Without an artist"),
		_("With an artist"),
	),
	"title": Words(
		_("Only the title “{value}”"),
		_("Hide the title “{value}”"),
		_("Title: {value}"),
		_("Except title: {value}"),
		_("Only the sounds without a title"),
		_("Hide the sounds without a title"),
		_("Without a title"),
		_("With a title"),
	),
	"location": Words(
		_("Only the directory “{value}”"),
		_("Hide the directory “{value}”"),
		_("Directory: {value}"),
		_("Except directory: {value}"),
	),
	"event": Words(
		_("Only the event “{value}”"),
		_("Hide the event “{value}”"),
		_("Event: {value}"),
		_("Except event: {value}"),
	),
	"sequence": Words(
		_("Only the sequence “{value}”"),
		_("Hide the sequence “{value}”"),
		_("Sequence: {value}"),
		_("Except sequence: {value}"),
	),
	"bank": Words(
		_("Only the bank “{value}”"),
		_("Hide the bank “{value}”"),
		_("Bank: {value}"),
		_("Except bank: {value}"),
	),
	"category": Words(
		_("Only the type “{value}”"),
		_("Hide the type “{value}”"),
		_("Type: {value}"),
		_("Except type: {value}"),
	),
	"type": Words(
		_("Only the type “{value}”"),
		_("Hide the type “{value}”"),
		_("Type: {value}"),
		_("Except type: {value}"),
	),
	"state": Words(
		_("Only the status “{value}”"),
		_("Hide the status “{value}”"),
		_("Status: {value}"),
		_("Except status: {value}"),
	),
	"mode": Words(
		_("Only the mode “{value}”"),
		_("Hide the mode “{value}”"),
		_("Mode: {value}"),
		_("Except mode: {value}"),
	),
	"priority": Words(
		_("Only the priority “{value}”"),
		_("Hide the priority “{value}”"),
		_("Priority: {value}"),
		_("Except priority: {value}"),
	),
	"public_name": Words(
		only_empty=_("Only those without a public name"),
		hide_empty=_("Hide those without a public name"),
		pill_empty=_("Without a public name"),
		pill_filled=_("With a public name"),
	),
	"level": Words(
		_("Only the level “{value}”"),
		_("Hide the level “{value}”"),
		_("Level: {value}"),
		_("Except level: {value}"),
	),
	"kind": Words(
		_("Only the kind “{value}”"),
		_("Hide the kind “{value}”"),
		_("Kind: {value}"),
		_("Except kind: {value}"),
	),
	"message": Words(
		_("Only this message"),
		_("Hide this message"),
		_("Message: {value}"),
		_("Except message: {value}"),
	),
	"hidden": Words(
		_("Only the sounds hidden from the public"),
		_("Hide the sounds hidden from the public"),
		_("Hidden from the public"),
		_("Except hidden from the public"),
	),
	"tag": Words(
		pill="{value}",
		pill_hidden=_("Except {value}"),
		pill_empty=_("Without any tag"),
		pill_filled=_("With a tag"),
	),
	"plays more": Words(
		pill=_("Played more than {value} times"), pill_hidden=_("Except played more than {value} times")
	),
	"plays less": Words(
		pill=_("Played fewer than {value} times"), pill_hidden=_("Except played fewer than {value} times")
	),
	"created more": Words(pill=_("Created after {value}"), pill_hidden=_("Except created after {value}")),
	"created less": Words(pill=_("Created before {value}"), pill_hidden=_("Except created before {value}")),
}
"""Les textes de chaque colonne ; d'une comparaison, ceux de la colonne et de l'opérateur."""


def _words(filter_: Filter) -> Words:
	return WORDS.get(f"{filter_.column} {filter_.operator}", WORDS.get(filter_.column, Words()))


def _value(filter_: Filter) -> str:
	return (filter_.label) or (filter_.value)


def said(filter_: Filter) -> str:
	"""Ce que dit sa pilule : « Banque : Pubs », « Sauf banque : Pubs », « Sans artiste »."""
	return _words(filter_).said(filter_).format(value=_value(filter_))


def in_full(filter_: Filter) -> str:
	"""Ce que dit l'infobulle de sa pilule : le chemin d'un dossier, et non son seul nom."""
	return said({Operator.INSIDE: replace(filter_, label="")}.get(filter_.operator, filter_))


def entries(cell: Filter) -> list[tuple[str, Filter]]:
	"""Les entrées du clic droit sur une cellule de cette valeur, et le filtre que pose chacune : seulement elle, la
	cacher, et seulement les lignes où la colonne n'est pas renseignée."""
	empty = replace(cell, value="", label="")
	offered = [cell, replace(cell, keeps=False), empty]
	if cell.value == "":
		offered = [empty, replace(empty, keeps=False)]
	words = _words(cell)
	return [(_entry(words, filter_), filter_) for filter_ in offered if words.entry(filter_) != ""]


def _entry(words: Words, filter_: Filter) -> str:
	"""Une esperluette se double : seule, un menu la prendrait pour le soulignement d'une touche."""
	value = _value(filter_)
	if len(value) > LONGEST:
		value = f"{value[: LONGEST - 1]}…"
	return words.entry(filter_).format(value=value.replace("&", "&&"))

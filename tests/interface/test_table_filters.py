"""Scénarios du modèle des filtres d'un tableau, sans Qt ni base (https://github.com/dascritch/machincast/issues/827)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface.filter_words import entries
from machincast.interface.filters import Filter, Operator, Sieve, added, directory

scenarios("table_filters.feature")

COLUMNS = {"artiste": "artist", "titre": "title", "banque": "bank", "dossier": "location"}


def _filter(text: str) -> Filter:
	"""« seul artiste A », « sauf dossier /sons/ », « seul banque vide »."""
	kept, column, value = text.split(" ", 2)
	operator = {"dossier": Operator.INSIDE}.get(column, Operator.IS)
	return Filter(COLUMNS[column], {"vide": ""}.get(value, value), kept == "seul", operator)


def _filters(text: str) -> tuple[Filter, ...]:
	if text == "aucun":
		return ()
	return tuple(_filter(one) for one in text.split(", "))


@pytest.fixture
def after() -> list[tuple[Filter, ...]]:
	return []


@given(parsers.parse("les filtres {text}"), target_fixture="filters")
def filters(text: str) -> tuple[Filter, ...]:
	return _filters(text)


@when(parsers.parse("j'ajoute le filtre {text}"))
def add(filters: tuple[Filter, ...], after: list[tuple[Filter, ...]], text: str) -> None:
	after.append(added(filters, _filter(text)))


@then(parsers.parse("les filtres sont {text}"))
def filters_are(after: list[tuple[Filter, ...]], text: str) -> None:
	assert after == [_filters(text)]


@then(parsers.parse("la ligne d'artiste « {artist} », de banque vide et d'emplacement « {location} » est {state}"))
def kept(filters: tuple[Filter, ...], artist: str, location: str, state: str) -> None:
	values = {"artist": artist, "bank": None, "location": location}
	assert Sieve(filters).keeps(values) == (state == "montrée")


@then(
	parsers.re(
		r"l'emplacement « (?P<location>.*?) ?» se filtre par le dossier « (?P<path>.*?) ?», qui se lit « (?P<name>.*?) ?»"
	)
)
def directory_of(location: str, path: str, name: str) -> None:
	assert [(found.value, found.label) for found in directory(location)] == [(path, name)] * (path != "")


@then(parsers.re(r"la première entrée pour l'artiste « (?P<artist>[^»]+) » est « (?P<entry>.+) »$"))
def first_entry(artist: str, entry: str) -> None:
	assert entries(Filter("artist", artist))[0][0] == entry

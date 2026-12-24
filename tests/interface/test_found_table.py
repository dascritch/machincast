"""Scénarios du tableau d'une recherche, sur la doublure du port (https://github.com/dascritch/machincast/issues/1005)."""

import threading
from dataclasses import dataclass, field, replace

import pytest
from PySide6.QtCore import QModelIndex, Qt
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.found_table import FoundTable
from machincast.interface.lists import SOUND_WORDS
from machincast.interface.search import LAYOUT
from machincast.interface.search_repository import After, Criteria, Found, FoundPage
from machincast.shared.result import Result
from tests.doubles.search import InMemorySearch
from tests.interface_steps import NAME
from tests.waiting import searched, settle

scenarios("found_table.feature")


@dataclass
class Bench:
	"""Un tableau dans son widget, la doublure qu'il interroge, et ce qu'il a montré."""

	widget: QWidget
	table: FoundTable
	repository: InMemorySearch
	shown: list[list[str]] = field(default_factory=list)

	def names(self) -> list[str]:
		return [row.found.name for row in self.table.rows]


@given(
	parsers.parse("un tableau de recherche sur {count:d} sonores, de « Spot 0001 » à « Spot {last} »"),
	target_fixture="bench",
)
def bench(qtbot: QtBot, count: int, last: str) -> Bench:
	assert last == f"{count:04d}"
	repository = InMemorySearch(SOUND_WORDS)
	for number in range(1, count + 1):
		name = f"Spot {number:04d}"
		repository.elements.append(Found("sound", number, name, title=name, sound_type="file", state="active"))
	widget = QWidget()
	qtbot.addWidget(widget)
	opened = Bench(widget, FoundTable(repository, LAYOUT, widget), repository)
	opened.table.modelReset.connect(lambda: opened.shown.append(opened.names()))
	return opened


@given("la doublure fait attendre ses réponses")
def held(bench: Bench) -> None:
	bench.repository.free.clear()


@given("la doublure fait attendre ses réponses, même à une recherche arrêtée")
def deaf(bench: Bench) -> None:
	bench.repository.free.clear()
	bench.repository.obedient = False


@when("la doublure répond")
def free(bench: Bench, qtbot: QtBot) -> None:
	bench.repository.free.set()
	searched(bench.widget)
	settle(qtbot, lambda: bench.repository.ongoing == 0)


@when(parsers.parse("la doublure échoue avec « {reason} »"))
def failing(bench: Bench, reason: str) -> None:
	bench.repository.error = reason


@when("la doublure a un défaut")
def faulty(bench: Bench, monkeypatch: pytest.MonkeyPatch) -> None:
	def page(
		criteria: Criteria, limit: int | None, after: After | None, stop: threading.Event
	) -> Result[FoundPage, str]:
		raise RuntimeError(f"défaut en cherchant {criteria.text}")

	monkeypatch.setattr(bench.repository, "page", page)


@when(parsers.re(r"le tableau cherche coup sur coup (?P<texts>«.+)"))
def search_in_a_row(bench: Bench, qtbot: QtBot, texts: str) -> None:
	"""Les suivantes partent dès que la doublure a reçu la première, qu'elle fait attendre."""
	first, *others = NAME.findall(texts)
	bench.table.search(first)
	settle(qtbot, lambda: bench.repository.asked != [])
	for text in others:
		bench.table.search(text)


@when(parsers.parse("le tableau cherche « {text} »"))
def search(bench: Bench, text: str) -> None:
	bench.table.search(text)
	searched(bench.widget)


@when(parsers.parse("le tableau se trie par sa colonne {column:d}, à l'envers"))
def sort(bench: Bench, column: int) -> None:
	bench.table.sort(column, Qt.SortOrder.DescendingOrder)


@when("le tableau se ferme")
def close(bench: Bench) -> None:
	bench.table.halt()


@when(parsers.parse("« {name} » est renommé « {other} »"))
def rename(bench: Bench, name: str, other: str) -> None:
	elements = bench.repository.elements
	(rank,) = [rank for rank, found in enumerate(elements) if found.name == name]
	elements[rank] = replace(elements[rank], name=other, title=other)


@when(parsers.parse("les sonores après « {name} » sont retirés"))
def remove_after(bench: Bench, name: str) -> None:
	bench.repository.elements = [found for found in bench.repository.elements if found.name <= name]


@when("le tableau se lit jusqu'au bout")
def read_to_the_end(bench: Bench) -> None:
	"""La vue réclame la page suivante tant qu'il y en a une."""
	while bench.table.canFetchMore(QModelIndex()):
		bench.table.fetchMore(QModelIndex())
		searched(bench.widget)


@then(parsers.parse("le tableau montre « {name} »"))
def shows(bench: Bench, name: str) -> None:
	assert bench.names() == [name]


@then("il n'a rien montré d'autre")
def shown_once(bench: Bench) -> None:
	assert bench.shown == [bench.names()]


@then("la doublure n'a jamais eu deux recherches à la fois")
def one_at_a_time(bench: Bench) -> None:
	assert bench.repository.most == 1


@then(parsers.re(r"la doublure n'a reçu que (?P<texts>«.+)"))
def asked_only(bench: Bench, texts: str) -> None:
	assert [criteria.text for criteria in bench.repository.asked] == NAME.findall(texts)


@then("la doublure n'a reçu aucune recherche")
def nothing_asked(bench: Bench) -> None:
	assert bench.repository.asked == []


@then(parsers.parse("le tableau a {count:d} ligne"))
def lines(bench: Bench, count: int) -> None:
	assert bench.names() == [""] * count


@then(parsers.parse("le tableau a {count:d} lignes, la première « {name} »"))
def lines_and_first(bench: Bench, count: int, name: str) -> None:
	names = bench.names()
	assert (len(names), len(set(names)), names[0]) == (count, count, name)
	assert not bench.table.searching()


@then(parsers.parse("tout lire échoue avec « {reason} »"))
def cannot_read_all(bench: Bench, reason: str) -> None:
	with pytest.raises(OSError, match=reason):
		bench.table.read_all()


@then(parsers.parse("chercher « {text} » lève son erreur dans le fil de l'interface"))
def raised(bench: Bench, qtbot: QtBot, text: str) -> None:
	with qtbot.captureExceptions() as exceptions:
		bench.table.search(text)
		settle(qtbot, lambda: len(exceptions) == 1)
	assert str(exceptions[0][1]) == f"défaut en cherchant {text}"
	assert not bench.table.searching()

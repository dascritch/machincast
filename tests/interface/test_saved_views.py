"""Scénarios des vues enregistrées d'un tableau, sur la doublure de leur port
(https://github.com/dascritch/machincast/issues/827)."""

from dataclasses import dataclass, field

import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QStandardItemModel
from PySide6.QtWidgets import QLineEdit, QTableView, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import dialogs
from machincast.interface.columns import Columns
from machincast.interface.filters import Filter
from machincast.interface.saved_views import SavedViews, ViewsWindow
from machincast.interface.saved_views_repository import SavedView
from machincast.interface.table_filters import TableFilters
from tests.doubles.saved_views import InMemorySavedViews
from tests.interface_steps import NAME

scenarios("saved_views.feature")

ORDERS = {"montant": Qt.SortOrder.AscendingOrder, "descendant": Qt.SortOrder.DescendingOrder}
WARNING = Filter("level", "warning", label="alerte")


@dataclass
class Bench:
	repository: InMemorySavedViews = field(default_factory=InMemorySavedViews)
	window: QWidget | None = None
	table: QTableView | None = None
	filters: TableFilters | None = None
	opened: ViewsWindow | None = None
	said: list[str] = field(default_factory=list)
	"""Ce qu'a dit la barre d'état."""
	questions: list[tuple[str, str | None]] = field(default_factory=list)
	"""Chaque question, et le texte du bouton qui la refuse, quand l'écran le donne."""
	named: list[tuple[str, str, str]] = field(default_factory=list)
	"""Le nom que proposait chaque fenêtre, et ses deux boutons."""
	name: str | None = None
	answer: bool = True

	@property
	def put(self) -> TableFilters:
		assert self.filters is not None
		return self.filters

	@property
	def sorted(self) -> QTableView:
		assert self.table is not None
		return self.table

	@property
	def views(self) -> ViewsWindow:
		assert self.opened is not None
		return self.opened

	def entry(self, text: str) -> QAction:
		"""Son entrée dans l'entonnoir ; le menu reste à la fenêtre."""
		(found,) = [action for action in self.put.menu().actions() if action.text() == text]
		return found


@pytest.fixture
def bench(monkeypatch: pytest.MonkeyPatch) -> Bench:
	made = Bench()

	def ask(
		_parent: QWidget, _title: str, _question: str, cancel: str, proposed: str = "", *, accept: str = ""
	) -> str | None:
		made.named.append((proposed, accept, cancel))
		return made.name

	def confirm(_parent: QWidget, _title: str, text: str, *, cancel: str | None = None) -> bool:
		made.questions.append((text, cancel))
		return made.answer

	monkeypatch.setattr(dialogs, "ask_text", ask)
	monkeypatch.setattr(dialogs, "confirm_action", confirm)
	monkeypatch.setattr(dialogs, "confirm_deletion", confirm)
	monkeypatch.setattr(dialogs, "inform", lambda _parent, _title, text: made.questions.append((text, None)))
	return made


@given("un tableau de colonnes « Horaire », « Niveau », « Message », qui se trie, et la station sans aucune vue")
def table(bench: Bench, qtbot: QtBot) -> None:
	bench.window = QWidget()
	qtbot.addWidget(bench.window)
	SavedViews(bench.repository, bench.window).said.connect(bench.said.append)
	bench.table = QTableView(bench.window)
	model = QStandardItemModel(0, 3, bench.table)
	model.setHorizontalHeaderLabels(["Horaire", "Niveau", "Message"])
	bench.table.setModel(model)
	bench.table.setSortingEnabled(True)
	bench.table.horizontalHeader().setSortIndicator(-1, Qt.SortOrder.AscendingOrder)
	columns = Columns(bench.table, "essai")
	bench.filters = TableFilters(QLineEdit(bench.window), columns, lambda _index: [], bench.window, "incidents")


@given(parsers.re(r"les vues (?P<names>« .+ ») de ce tableau, et « (?P<other>[^»]+) » d'un autre"))
def stored(bench: Bench, names: str, other: str) -> None:
	for name in NAME.findall(names):
		bench.repository.save(SavedView("incidents", name))
	bench.repository.save(SavedView("airplay", other))


def _sort(bench: Bench, column: str, order: str) -> None:
	columns = ["Horaire", "Niveau", "Message"]
	bench.sorted.horizontalHeader().setSortIndicator(columns.index(column), ORDERS[order])


@when(
	parsers.parse("je filtre le niveau « warning », tape « {text} », et trie par « {column} », en {order}"),
)
def restrict(bench: Bench, text: str, column: str, order: str) -> None:
	bench.put.add(WARNING)
	bench.put.field.setText(text)
	_sort(bench, column, order)


@when("je filtre le niveau « warning », sans trier")
def restrict_only(bench: Bench) -> None:
	bench.put.add(WARNING)


@when(parsers.parse("je retire tout, et trie par « {column} », en {order}"))
def release(bench: Bench, column: str, order: str) -> None:
	bench.put.clear()
	bench.put.field.clear()
	_sort(bench, column, order)


@when(parsers.parse("je réponds {answer} au remplacement"))
def answer(bench: Bench, answer: str) -> None:
	bench.answer = answer == "oui"


@when(parsers.re(r"j'enregistre la vue « ?(?P<name>.*) »$"))
def save(bench: Bench, name: str) -> None:
	bench.name = name
	bench.entry("Enregistrer cette vue…").trigger()


@when("j'annule l'enregistrement")
def give_up(bench: Bench) -> None:
	bench.name = None
	bench.entry("Enregistrer cette vue…").trigger()


@when(parsers.parse("la base devient injoignable pendant que j'enregistre la vue « {name} »"))
def lose(bench: Bench, name: str) -> None:
	bench.name = name
	entry = bench.entry("Enregistrer cette vue…")
	bench.repository.error = "connexion perdue"
	entry.trigger()
	bench.repository.error = ""


@when(parsers.parse("je choisis la vue « {name} »"))
def choose(bench: Bench, name: str) -> None:
	bench.entry(name).trigger()


@then(parsers.re(r"l'entonnoir offre (?P<entries>« .+)"))
def offers(bench: Bench, entries: str) -> None:
	shown = []
	for action in bench.put.menu().actions():
		if not action.isSeparator():
			text = action.text().replace("&&", "&")
			shown.append(f"« {text} »{ {True: '', False: ' inactif'}[action.isEnabled()] }")
	assert ", ".join(shown) == entries


@then(
	parsers.re(
		r"le tableau filtre le niveau « warning », a le texte « ?(?P<text>.*) », et se trie par « (?P<column>\w+) »,"
		r" en (?P<order>\w+)"
	)
)
def shows(bench: Bench, text: str, column: str, order: str) -> None:
	header = bench.sorted.horizontalHeader()
	assert (bench.put.filters, bench.put.field.text()) == ((WARNING,), text)
	assert [pill.caption.text() for pill in bench.put.bar.pills if not pill.isHidden()] == ["Niveau : alerte"]
	assert bench.sorted.model().headerData(header.sortIndicatorSection(), Qt.Orientation.Horizontal) == column
	assert header.sortIndicatorOrder() == ORDERS[order]


@then(parsers.re(r"la barre d'état dit « (?P<text>.+) »$"))
def status(bench: Bench, text: str) -> None:
	assert bench.said == [text]


@then(parsers.re(r"la question était « (?P<text>.+ \?) »(, et se refusait par « (?P<cancel>[^»]+) »)?$"))
def asked(bench: Bench, text: str, cancel: str | None) -> None:
	assert bench.questions == [(text, cancel)]


@then(parsers.re(r"une information dit « (?P<text>.+) »$"))
def informed(bench: Bench, text: str) -> None:
	assert bench.questions == [(text, None)]


@then(parsers.re(r"la vue « Alertes » (?P<content>filtre le niveau « warning »|ne filtre rien)"))
def content(bench: Bench, content: str) -> None:
	(view,) = bench.repository.views("incidents")
	assert view.filters == {"ne filtre rien": ()}.get(content, (WARNING,))


@then("la station n'a aucune vue")
def no_view(bench: Bench) -> None:
	assert bench.repository.views("incidents") == []


@then(parsers.parse("la fenêtre du nom proposait « {name} », entre « {accept} » et « {cancel} »"))
def proposed(bench: Bench, name: str, accept: str, cancel: str) -> None:
	assert bench.named == [(name, accept, cancel)]


# ─── La fenêtre des vues ───────────────────────────────────


@when("la fenêtre des vues s'ouvre")
def open_window(bench: Bench) -> None:
	bench.entry("Renommer ou supprimer une vue…").trigger()
	(bench.opened,) = bench.put.field.findChildren(ViewsWindow)


def _select(bench: Bench, name: str) -> None:
	(found,) = bench.views.names.findItems(name, Qt.MatchFlag.MatchExactly)
	bench.views.names.setCurrentItem(found)


@when(parsers.parse("j'y renomme « {name} » en « {new} »"))
def rename(bench: Bench, name: str, new: str) -> None:
	_select(bench, name)
	bench.name = new
	bench.views.renaming.click()


@when(parsers.parse("j'y supprime « {name} », et réponds {answer}"))
def delete(bench: Bench, name: str, answer: str) -> None:
	_select(bench, name)
	bench.answer = answer == "oui"
	bench.views.deletion.click()


def _names(bench: Bench) -> list[str]:
	names = bench.views.names
	return [names.item(row).text() for row in range(names.count())]


@then(parsers.re(r"la fenêtre des vues montre (?P<names>« .+ »)$"))
def window_shows(bench: Bench, names: str) -> None:
	assert _names(bench) == NAME.findall(names)
	assert bench.views.renaming.isEnabled()


@then("la fenêtre des vues est vide, et ses boutons sont inactifs")
def window_empty(bench: Bench) -> None:
	assert _names(bench) == []
	assert (bench.views.renaming.isEnabled(), bench.views.deletion.isEnabled()) == (False, False)

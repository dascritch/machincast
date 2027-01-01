"""Scénarios de l'onglet « Alertes » du plugin « push » (https://github.com/dascritch/machincast/issues/395) ; les autres étapes
de sa fenêtre sont dans push_steps.py."""

import re
from pathlib import Path

from machincast_push import alerts, model
from machincast_push.model import Destination, Document, Publication
from machincast_push.transport import POINT, Transport
from machincast_push.window import PushWindow, alone
from pigeon import Crier, Postman
from push_steps import Context, opens, save_parameter, stored_parameter, window
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from tests.modals import click_modal, when_modal

from conftest import PLUGIN

scenarios(str(PLUGIN / "tests" / "features" / "alerts.feature"))

NAMES = re.compile(r"« ([^»]*) »")
TRIGGERS = {
	"à chaque incident": model.INCIDENT,
	"à la fin d'un incident": model.INCIDENT_END,
	"chaque jour": model.DAILY,
}
STATES = {"oui": Qt.CheckState.Checked, "non": Qt.CheckState.Unchecked}


@given("les modes d'envoi « Courrier », à une personne, et « Crieur », en public", target_fixture="modes")
def modes(context: Context) -> list[Transport]:
	"""Les modes qu'ajoutent des plugins : la liste se vide pour les désactiver."""
	found: list[Transport] = [Postman(), Crier()]
	for rank, mode in enumerate(tuple(found)):
		context.points.subscribe(f"mode_{rank}", POINT, lambda _data, mode=mode: {True: mode}.get(mode in found))
	return found


@given("aucun mode d'envoi en plus")
def no_mode(modes: list[Transport]) -> None:
	modes.clear()


@given(parsers.parse("la destination « {name} », nommée « {label} », du mode « {mode} »"))
def named_destination(context: Context, name: str, label: str, mode: str) -> None:
	destination = Destination(name, label=label, transport=mode, attempts=1, delay=0.0)
	save_parameter(context, model.DESTINATIONS, name, model.destination_public(destination), {})


@given("trois destinations")
def three_destinations(context: Context) -> None:
	assert len(context.memory.destinations()) == 3


@given("aucune destination")
def no_destination(context: Context) -> None:
	for name in context.memory.destinations():
		context.memory.delete_destination(name)


@given("la base est injoignable")
def unreachable(context: Context) -> None:
	context.memory.reachable = False


PUBLICATION = (
	r"la publication (?P<state>désactivée )?« (?P<name>[^»]+) », vers (?P<destinations>« [^»]+ »(?: et « [^»]+ »)?),"
	r" (?P<moment>[^,]+)"
)


@given(parsers.re(PUBLICATION + "$"))
@when(parsers.re(PUBLICATION + ", est enregistrée ailleurs$"))
def publication(context: Context, state: str | None, name: str, destinations: str, moment: str) -> None:
	context.memory.save_publication(
		Publication(
			name,
			enabled=state is None,
			trigger=TRIGGERS[moment],
			destinations=tuple(NAMES.findall(destinations)),
			documents=(Document("message.txt", "réglé", content_type="text/plain"),),
		)
	)


# ─── La liste ──────────────────────────────────────────────


def _row(context: Context, contact: str) -> int:
	(item,) = window(context).alerts.table.findItems(contact, Qt.MatchFlag.MatchExactly)
	return item.row()


@then("les alertes sont :")
def alerts_shown(context: Context, datatable: list[list[str]]) -> None:
	table = window(context).alerts.table
	titles = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
	assert titles == datatable[0]
	assert table.rowCount() == len(datatable) - 1
	for row, (contact, mode, *ticks) in enumerate(datatable[1:]):
		assert [table.item(row, column).text() for column in range(2)] == [contact, mode]
		states = [table.item(row, column).checkState() for column in range(2, table.columnCount())]
		assert states == [STATES[tick] for tick in ticks], contact


@when(parsers.re(r"je (?P<gesture>coche|décoche) « (?P<title>[^»]+) » pour « (?P<contact>[^»]+) »$"))
def ticks(context: Context, gesture: str, title: str, contact: str) -> None:
	table = window(context).alerts.table
	titles = [table.horizontalHeaderItem(column).text() for column in range(table.columnCount())]
	box = table.item(_row(context, contact), titles.index(title))
	box.setCheckState({"coche": STATES["oui"], "décoche": STATES["non"]}[gesture])


@then(
	parsers.re(
		r"la publication « (?P<name>[^»]+) » envoie « (?P<documents>[^»]+) » à « ?(?P<destinations>[^»]*?) ?»,"
		r" (?P<moment>.+)$"
	)
)
def publication_stored(context: Context, name: str, documents: str, destinations: str, moment: str) -> None:
	found = context.memory.publications()[name]
	assert (found.enabled, found.trigger) == (True, TRIGGERS[moment])
	assert ", ".join(document.filename for document in found.documents) == documents
	assert ", ".join(found.destinations) == destinations


@then(parsers.parse("l'onglet des publications montre « {name} »"))
def publication_listed(context: Context, name: str) -> None:
	found = window(context).publications.publication_list
	assert name in [found.item(row).text() for row in range(found.count())]


@when(parsers.parse("je règle l'intervalle sur {minutes:d} minutes"))
def sets_gap(context: Context, minutes: int) -> None:
	window(context).publications.gap.setValue(minutes)


@then(
	parsers.parse(
		"la publication « {name} » est enregistrée, à chaque incident, au plus toutes les {minutes:d} minutes"
	)
)
def gap_saved(context: Context, name: str, minutes: int) -> None:
	assert stored_parameter(context, model.PUBLICATIONS, name).public["gap"] == minutes


# ─── Les contacts, et les autres onglets ───────────────────


@when(parsers.parse("l'onglet « {title} » s'ouvre"))
def opens_tab(context: Context, title: str) -> None:
	tabs = window(context).tabs
	(index,) = [index for index in range(tabs.count()) if tabs.tabText(index) == title]
	tabs.setCurrentIndex(index)


@then(parsers.parse("l'onglet « {title} » est ouvert"))
def tab_open(context: Context, title: str) -> None:
	shown = window(context)
	assert shown.tabs.tabText(shown.tabs.currentIndex()) == title
	assert shown.explanation.isHidden() == (title == "Alertes")


@then(parsers.parse("« Nouveau contact » propose « {mode} »"))
def channels_offered(context: Context, mode: str) -> None:
	assert [action.text() for action in window(context).alerts.new.menu().actions()] == [mode]


def _asks(context: Context, mode: str) -> None:
	(action,) = [found for found in window(context).alerts.new.menu().actions() if found.text() == mode]
	action.trigger()


@when(parsers.parse("je demande un nouveau contact « {mode} », nommé « {name} »"))
def new_contact(context: Context, mode: str, name: str) -> None:
	def types(modal: QWidget) -> None:
		modal.setTextValue(name)  # type: ignore[attr-defined]
		modal.accept()  # type: ignore[attr-defined]

	when_modal(types)
	_asks(context, mode)


@when(parsers.parse("je demande un nouveau contact « {mode} », puis j'abandonne par « {text} »"))
def abandoned_contact(context: Context, mode: str, text: str) -> None:
	click_modal(text)
	_asks(context, mode)


@then(parsers.parse("le mode d'envoi choisi est « {mode} »"))
def mode_chosen(context: Context, mode: str) -> None:
	assert window(context).destinations.transport.currentText() == mode


@when(parsers.parse("je choisis le contact « {contact} »"))
def chooses_contact(context: Context, contact: str) -> None:
	window(context).alerts.table.selectRow(_row(context, contact))


@then(parsers.parse("le contact choisi est « {contact} »"))
def contact_chosen(context: Context, contact: str) -> None:
	assert window(context).alerts.table.currentRow() == _row(context, contact)


@then(parsers.parse("la destination choisie est « {name} »"))
def destination_chosen(context: Context, name: str) -> None:
	assert window(context).destinations.current_name() == name


@then(parsers.re(r"l'onglet des alertes dit « (?P<text>.+) »$"))
def hint(context: Context, text: str) -> None:
	assert window(context).alerts.hint.text() == text


@then("le bouton « Nouveau contact » est indisponible")
def no_new_contact(context: Context) -> None:
	assert not window(context).alerts.new.isEnabled()


# ─── Le premier lancement ──────────────────────────────────


@when(
	parsers.re(r"l'interface se lance, les alertes (?P<asked>demandées|non demandées) par Machin prepare"),
	target_fixture="opened_alone",
)
def launched(context: Context, parent: QWidget, tmp_path: Path, asked: str) -> list[PushWindow]:
	settings = {"demandées": {"alerts": True}, "non demandées": {}}[asked]
	if not alerts.awaited(settings, context.memory.opened):
		return []
	opens(context, parent, tmp_path)
	alone(window(context), parent).open()
	return [window(context)]


@then(parsers.re(r"la fenêtre des alertes (?P<state>est|n'est pas) ouverte"))
def alone_open(opened_alone: list[PushWindow], state: str) -> None:
	assert len(opened_alone) == {"est": 1, "n'est pas": 0}[state]
	for found in opened_alone:
		assert found.isVisible()
		assert found.tabs.currentWidget() is found.alerts
		found.window().close()

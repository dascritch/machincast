"""Scénarios du socle des fiches sur les doublures de ses ports (https://github.com/dascritch/machincast/issues/1159)."""

from datetime import datetime

import pytest
from PySide6.QtWidgets import QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import dialogs
from machincast.interface.card import Card, CardSection, Refusal, card_point, presave_point, save_point
from machincast.interface.card_ports import CardPorts
from machincast.interface.deletion_repository import Container, StoredDeletion
from tests.doubles.card import InMemoryCard
from tests.doubles.deletion import InMemoryDeletion

scenarios("card_ports.feature")

ELEMENT = 4
NOW = datetime(2026, 12, 29, 10).astimezone()


class Bench:
	"""Les doublures, ce que les plugins répondent, et ce qu'ils apprennent."""

	def __init__(self) -> None:
		self.card = InMemoryCard()
		self.deletion = InMemoryDeletion()
		self.answers: dict[str, object] = {}
		self.told: list[tuple[str, dict[str, object]]] = []
		self.questions: list[str] = []
		self.closed = 0

	def ask_plugins(self, point: str, _data: dict[str, object]) -> list[tuple[str, object]]:
		if point not in self.answers:
			return []
		return [("essai", self.answers[point])]

	def tell_plugins(self, point: str, data: dict[str, object]) -> None:
		self.told.append((point, data))

	def ports(self) -> CardPorts:
		return CardPorts(self.card, self.deletion, self.ask_plugins, self.tell_plugins, lambda *_asked: [])

	def confirm(self, _parent: QWidget, _title: str, text: str) -> bool:
		self.questions.append(text)
		return True

	def close(self) -> None:
		self.closed += 1


class Trial(Card):
	"""Une fiche qui n'a qu'un nom, rangé dans la doublure."""

	category = "sequence"

	def __init__(self, bench: Bench) -> None:
		super().__init__(bench.ports(), ELEMENT, FixedClock(NOW))
		self.bench = bench
		self.name = QLineEdit()
		save, cancel, delete = QPushButton(), QPushButton(), QPushButton()
		message = QLabel()
		arrangement = QVBoxLayout(self)
		arrangement.addWidget(self.name)
		arrangement.addWidget(message)
		foot = QHBoxLayout()
		arrangement.addLayout(foot)
		for button in (save, cancel, delete):
			foot.addWidget(button)
		self.plug(save, cancel, delete, message)
		self.name.textChanged.connect(self._modify)

	def title(self) -> str:
		return "Essai"

	def _read(self) -> None:
		self.name.setText(self.bench.card.names[ELEMENT])

	def _write(self) -> int:
		self.bench.card.names[ELEMENT] = self.name.text()
		return ELEMENT


class Failing(CardSection):
	"""La section d'un plugin qui ne s'écrit pas."""

	def __init__(self, reason: str) -> None:
		super().__init__()
		self.reason = reason

	def read(self, identifier: int | None) -> None:
		assert identifier == ELEMENT

	def write(self, identifier: int) -> None:
		raise Refusal(self.reason)


@pytest.fixture
def bench(monkeypatch: pytest.MonkeyPatch) -> Bench:
	made = Bench()
	monkeypatch.setattr(dialogs, "confirm_deletion", made.confirm)
	return made


@pytest.fixture
def card(bench: Bench, qtbot: QtBot) -> Trial:
	made = Trial(bench)
	made.deleted.connect(bench.close)
	qtbot.addWidget(made)
	return made


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("« {name} » dans la base de la fiche d'essai"))
def element(bench: Bench, name: str) -> None:
	bench.card.names[ELEMENT] = name
	bench.deletion.elements[ELEMENT] = StoredDeletion(name)


@given(parsers.parse("un plugin qui refuse l'enregistrement de la fiche d'essai : « {reason} »"))
def refusing(bench: Bench, reason: str) -> None:
	bench.answers[presave_point("sequence")] = reason


@given(parsers.parse("la section d'un plugin qui échoue à s'écrire dans la fiche d'essai : « {reason} »"))
def failing(bench: Bench, reason: str) -> None:
	bench.answers[card_point("sequence")] = Failing(reason)


@given(parsers.parse("la base de la fiche d'essai a aussi « {name} »"))
def also(bench: Bench, name: str) -> None:
	bench.card.names[ELEMENT + 1] = name


@given(parsers.parse("« {name} » supprimé dans la base de la fiche d'essai, et son nom repris"))
def taken(bench: Bench, name: str) -> None:
	bench.deletion.instants[ELEMENT] = NOW
	bench.deletion.taken[ELEMENT] = name


@given(parsers.parse("« {name} » dans l'événement « {event} », seul, pour la fiche d'essai"))
def contained(bench: Bench, name: str, event: str) -> None:
	bench.deletion.elements[ELEMENT] = StoredDeletion(name, containers=[Container("event", event, emptied=True)])


# ─── Quand ─────────────────────────────────────────────────


@when("la fiche d'essai s'ouvre")
def opened(card: Trial) -> None:
	card.load()


@when(parsers.parse("je nomme l'élément « {name} » dans la fiche d'essai"))
def named(card: Trial, name: str) -> None:
	card.name.setText(name)


@when("j'enregistre la fiche d'essai")
def saved(card: Trial) -> None:
	card.button_save.click()


@when("la base ne répond plus à la fiche d'essai")
def unreachable(bench: Bench) -> None:
	bench.card.error = "connexion perdue"


@when(parsers.parse("je clique sur « {text} » dans la fiche d'essai, et confirme"))
@when(parsers.parse("je clique sur « {text} » dans la fiche d'essai"))
def clicked(card: Trial, text: str) -> None:
	assert card.button_delete.text() == text
	card.button_delete.click()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la base de la fiche d'essai a « {name} »"))
def stored(bench: Bench, name: str) -> None:
	assert bench.card.names[ELEMENT] == name


def _saved(bench: Bench) -> list[dict[str, object]]:
	return [data for point, data in bench.told if point == save_point("sequence")]


@then(parsers.parse("les plugins sont prévenus de l'enregistrement de « {name} »"))
def told(bench: Bench, name: str) -> None:
	row = {"id": ELEMENT, "internal_name": name}
	assert _saved(bench) == [{"category": "sequence", "identifier": ELEMENT, "row": row}]


@then("les plugins ne sont prévenus d'aucun enregistrement")
def untold(bench: Bench) -> None:
	assert _saved(bench) == []


@then(parsers.re(r"la fiche d'essai dit en erreur « (?P<text>.+) », et garde le nom « (?P<name>[^»]+) »"))
def error(card: Trial, text: str, name: str) -> None:
	assert not card.error.isHidden()
	assert card.error.text() == text
	assert card.name.text() == name


@then(parsers.parse("la copie de la fiche d'essai s'appelle « {name} »"))
def copy(card: Trial, name: str) -> None:
	assert card.name_of_copy(card.name.text()) == name


@then("l'élément de la fiche d'essai est toujours supprimé")
def still_deleted(bench: Bench) -> None:
	assert bench.deletion.instants[ELEMENT] == NOW


@then(parsers.re(r"la question de la fiche d'essai dit « (?P<line>.+) »$"))
def question(bench: Bench, line: str) -> None:
	(text,) = bench.questions
	assert line in text.splitlines()


@then("l'élément de la fiche d'essai est supprimé, et la fiche demande à se fermer")
def deleted(bench: Bench) -> None:
	assert (bench.deletion.instants[ELEMENT], bench.closed) == (NOW, 1)

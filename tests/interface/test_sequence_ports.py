"""Scénarios de la fiche d'une séquence sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime

import pytest
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import clipboard, preferences
from machincast.interface.card_ports import CardPorts
from machincast.interface.elements_repository import ListedBank, ListedFeed, ListedSound
from machincast.interface.items_repository import ListItem
from machincast.interface.list_ports import ListPorts
from machincast.interface.sequence_card import SequenceCard
from machincast.interface.sequence_ports import SequencePorts
from machincast.interface.sequences_repository import StoredSequence
from tests.doubles.card import InMemoryCard
from tests.doubles.deletion import InMemoryDeletion
from tests.doubles.elements import InMemoryElements
from tests.doubles.items import InMemoryItems
from tests.doubles.public_format import InMemoryPublicFormat
from tests.doubles.sequences import InMemorySequences
from tests.interface_steps import NAME

scenarios("sequence_ports.feature")

NOW = datetime(2026, 12, 29, 10).astimezone()
FEED = 6


class Counted(InMemoryItems):
	"""La liste, et le nombre de fois où elle se réécrit."""

	written = 0

	def replace(self, parent: int, items: list[ListItem]) -> None:
		self.written += 1
		super().replace(parent, items)


class Written(InMemoryCard):
	"""La ligne donnée aux plugins, sans l'aller chercher dans la doublure des séquences."""

	def row(self, identifier: int) -> dict[str, object]:
		return {"id": identifier}


class Bench:
	def __init__(self) -> None:
		self.card = Written()
		self.sequences = InMemorySequences()
		self.items = Counted()
		self.elements = InMemoryElements()
		self.chosen: list[int] = []
		self.original: list[ListItem] = []
		"""Les lignes de la première séquence, avant toute modification."""

	def choose(self, _parent: QWidget, _category: str, _remark: str) -> list[int]:
		return self.chosen

	def ports(self) -> SequencePorts:
		card = CardPorts(self.card, InMemoryDeletion(), lambda *_asked: [], lambda *_told: None, self.choose)
		return SequencePorts(card, self.sequences, ListPorts(self.items, self.elements), InMemoryPublicFormat())

	def element(self, name: str) -> ListItem:
		"""Une ligne neuve pour l'élément de ce nom."""
		for bank in self.elements.banks:
			if bank.name == name:
				return ListItem(None, "bank", bank.identifier)
		(sound,) = [sound.identifier for sound in self.elements.sounds if sound.title == name]
		assert sound is not None
		return ListItem(None, "sound", sound)

	def sequence(self, name: str) -> int:
		(found,) = [number for number, sequence in self.sequences.sequences.items() if sequence.name == name]
		return found

	def names(self, items: list[ListItem]) -> list[str | None]:
		names: dict[tuple[str, int | None], str | None] = {
			("bank", bank.identifier): bank.name for bank in self.elements.banks
		}
		names |= {("sound", sound.identifier): sound.title for sound in self.elements.sounds}
		return [names[item.category, item.element] for item in items]


@pytest.fixture
def bench() -> Bench:
	return Bench()


@pytest.fixture(autouse=True)
def rows() -> Iterator[None]:
	before = preferences.table_rows()
	yield
	preferences.define_table_rows(before)


def _opened(bench: Bench, qtbot: QtBot, identifier: int | None) -> SequenceCard:
	card = SequenceCard(bench.ports(), identifier, FixedClock(NOW))
	qtbot.addWidget(card)
	return card


# ─── Étant donné ───────────────────────────────────────────


@given(
	parsers.parse(
		"en mémoire, les sonores « {first} » et « {second} », la banque « {bank} », et la banque « {marked} »,"
		" « ne pas répéter »"
	)
)
def elements(bench: Bench, first: str, second: str, bank: str, marked: str) -> None:
	for number, title in enumerate((first, second), start=1):
		bench.elements.sounds.append(ListedSound(number, None, title, f"/srv/{title}.flac", f"/srv/{title}.flac"))
	bench.elements.banks = [
		ListedBank(1, bank, "random", no_repeat=False),
		ListedBank(2, marked, "random", no_repeat=True),
	]


@given(parsers.re(r"en mémoire, la séquence « (?P<name>[^»]+) », de (?P<names>«.+)"))
def stored(bench: Bench, name: str, names: str) -> None:
	identifier = bench.sequences.insert(StoredSequence(name, None, None))
	bench.card.names[identifier] = name
	bench.items.lists[identifier] = [
		replace(bench.element(found), line=100 * identifier + rank) for rank, found in enumerate(NAME.findall(names))
	]
	bench.original = (bench.original) or (bench.items.lists[identifier])


@given(parsers.parse("en mémoire, le feed « {name} », que ne suit aucun stream"))
def feed(bench: Bench, name: str) -> None:
	bench.elements.feeds[FEED] = ListedFeed(name, "https://flux.example", None)


@given(parsers.parse("la fiche lit {count:d} lignes à la fois"))
def by_pages(count: int) -> None:
	preferences.define_table_rows(count)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("la fiche en mémoire de « {name} » s'ouvre"), target_fixture="card")
def opened(bench: Bench, qtbot: QtBot, name: str) -> SequenceCard:
	return _opened(bench, qtbot, bench.sequence(name))


@when(parsers.parse("la fiche en mémoire copie « {name} »"), target_fixture="card")
def copied(bench: Bench, qtbot: QtBot, name: str) -> SequenceCard:
	card = _opened(bench, qtbot, None)
	card.copy(bench.sequence(name))
	return card


@when(parsers.parse("je nomme la séquence « {name} » dans la fiche en mémoire"))
def named(card: SequenceCard, name: str) -> None:
	card.ui.internal_name.setText(name)


@when(parsers.parse("je retire « {name} » de la fiche en mémoire"))
def removed(card: SequenceCard, name: str) -> None:
	(line,) = [line for line in card.items.lines() if line.text(1) == name]
	card.ui.items.setCurrentItem(line)
	card.ui.remove_item.click()


@when(parsers.parse("j'ajoute la banque « {name} » à la fiche en mémoire"))
def bank_added(bench: Bench, card: SequenceCard, name: str) -> None:
	bench.chosen = [bench.element(name).element]
	card.ui.add_banks.click()


@when(parsers.parse("je colle dans la fiche en mémoire le feed « {name} », copié d'un événement"))
def feed_pasted(card: SequenceCard, name: str) -> None:
	clipboard.put([clipboard.entry("sound", None, None, FEED, name)], [name])
	card.items.paste()


@when(parsers.parse("la banque « {name} » est effacée en mémoire"))
def bank_gone(bench: Bench, name: str) -> None:
	bench.elements.banks = [bank for bank in bench.elements.banks if bank.name != name]


@when("j'enregistre la fiche en mémoire")
def saved(card: SequenceCard) -> None:
	card.save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"la séquence « (?P<name>[^»]+) » a en mémoire (?P<names>«.+)"))
def in_memory(bench: Bench, name: str, names: str) -> None:
	assert bench.names(bench.items.lists[bench.sequence(name)]) == NAME.findall(names)


@then(parsers.re(r"(?P<names>«.+») ont gardé leur ligne en mémoire"))
def kept(bench: Bench, names: str) -> None:
	wanted = NAME.findall(names)
	(first, *_others) = bench.items.lists.values()
	assert [item for item in bench.original if item in first] == [
		item for item in bench.original if bench.names([item])[0] in wanted
	]


@then("la liste n'a pas été réécrite en mémoire")
def untouched(bench: Bench) -> None:
	assert bench.items.written == 0


@then(parsers.parse("aucun stream ne suit le feed « {name} » en mémoire"))
def without_stream(bench: Bench, name: str) -> None:
	assert bench.elements.feeds[FEED] == ListedFeed(name, "https://flux.example", None)


@then(parsers.re(r"la fiche en mémoire dit en erreur « (?P<text>.+) »$"))
def error(card: SequenceCard, text: str) -> None:
	assert not card.error.isHidden()
	assert card.error.text() == text


@then(parsers.parse("la fiche en mémoire avertit de la ligne {number:d} et de « {bank} »"))
def warned(card: SequenceCard, number: int, bank: str) -> None:
	text = card.ui.warning.text()
	assert text.startswith(f"Ligne {number} : ")
	assert f"« {bank} »" in text


@then(parsers.re(r"la fiche en mémoire montre (?P<names>«.+)"))
def shown(card: SequenceCard, names: str) -> None:
	assert [line.text(1) for line in card.items.lines()] == NAME.findall(names)

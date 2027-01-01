"""Scénarios de la fiche d'une banque sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from collections.abc import Iterator
from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from PySide6.QtWidgets import QWidget
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import dialogs, preferences
from machincast.interface.bank_card import BankCard
from machincast.interface.bank_ports import BankPorts
from machincast.interface.bank_sounds_repository import BankSound
from machincast.interface.banks_repository import StoredBank
from machincast.interface.card_ports import CardPorts
from machincast.interface.lists import bank_to_sounds_in_anomaly
from tests.doubles.bank_sounds import InMemoryBankSounds
from tests.doubles.banks import InMemoryBanks
from tests.doubles.card import InMemoryCard
from tests.doubles.deletion import InMemoryDeletion
from tests.doubles.public_format import InMemoryPublicFormat
from tests.doubles.sound_states import InMemorySoundStates
from tests.interface_steps import NAME

scenarios("bank_card_ports.feature")

NOW = datetime(2026, 12, 29, 14).astimezone()
SETTINGS = StoredBank(
	"",
	"Radio Tisane",
	"sequential",
	hides=True,
	no_repeat=True,
	crossfade_start_rule="forced",
	crossfade_start=timedelta(seconds=1),
	min_duration=timedelta(seconds=30),
	max_duration=timedelta(minutes=5),
	silence_detection=True,
	fade_in_rule="force",
	directories=["/srv/nouveautés", "/srv/titres"],
)


class Counted(InMemoryBankSounds):
	"""Les sonores des banques, et le nombre de fois où une liste se réécrit."""

	written = 0

	def keep(self, bank: int, sounds: list[int]) -> None:
		super().keep(bank, sounds)
		self.written += 1


class Written(InMemoryCard):
	"""La fiche commune, sur les banques du scénario."""

	def __init__(self, banks: InMemoryBanks) -> None:
		super().__init__()
		self.banks = banks

	def exists(self, identifier: int) -> bool:
		return identifier in self.banks.banks

	def name_taken(self, name: str) -> bool:
		return self.banks.name_taken(name, None)

	def row(self, identifier: int) -> dict[str, object]:
		return {"id": identifier}


class Bench:
	def __init__(self) -> None:
		self.banks = InMemoryBanks()
		self.sounds = Counted()
		self.states = InMemorySoundStates()
		self.chosen: list[int] = []

	def choose(self, _parent: QWidget, _category: str, _remark: str) -> list[int]:
		return self.chosen

	def open(self, qtbot: QtBot, identifier: int | None) -> BankCard:
		card = CardPorts(Written(self.banks), InMemoryDeletion(), lambda *_asked: [], lambda *_told: None, self.choose)
		opened = BankCard(
			BankPorts(card, self.banks, self.sounds, self.states, InMemoryPublicFormat()), identifier, FixedClock(NOW)
		)
		qtbot.addWidget(opened)
		return opened

	def sound(self, title: str) -> int:
		"""Le sonore de ce titre, créé s'il n'est pas encore en base."""
		for identifier, sound in self.sounds.sounds.items():
			if sound.title == title:
				return identifier
		identifier = len(self.sounds.sounds) + 1
		file = f"/ailleurs/{title}.flac"
		self.sounds.sounds[identifier] = BankSound(identifier, None, title, None, file, file, "active")
		self.states.stored[identifier] = "active"
		return identifier

	def put_in_state(self, title: str, state: str) -> None:
		identifier = self.sound(title)
		self.sounds.sounds[identifier] = replace(self.sounds.sounds[identifier], state=state)
		self.states.stored[identifier] = state

	def bank(self, name: str) -> int:
		(found,) = [identifier for identifier, bank in self.banks.banks.items() if bank.name == name]
		return found


@pytest.fixture
def bench() -> Bench:
	return Bench()


@pytest.fixture(autouse=True)
def rows() -> Iterator[None]:
	before = preferences.table_rows()
	yield
	preferences.define_table_rows(before)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.re(r"en mémoire, la banque « (?P<name>[^»]+) », de (?P<titles>«.+)"))
def stored(bench: Bench, name: str, titles: str) -> None:
	identifier = bench.banks.insert(replace(SETTINGS, name=name))
	bench.sounds.place(identifier, [bench.sound(title) for title in NAME.findall(titles)], 0)


@given(parsers.parse("en mémoire, le sonore « {title} », dans aucune banque"))
def alone(bench: Bench, title: str) -> None:
	bench.sound(title)


@given(parsers.parse("la fiche d'une banque lit {count:d} sonores à la fois"))
def by_pages(count: int) -> None:
	preferences.define_table_rows(count)


@given(parsers.parse("en mémoire, « {title} » est défectueux"))
def faulty(bench: Bench, title: str) -> None:
	bench.put_in_state(title, "corrupt")


@given(parsers.re(r"en mémoire, « (?P<title>[^»]+) » est désactivé(?P<later>, et ne commence que demain)?$"))
def disabled(bench: Bench, title: str, later: str | None) -> None:
	bench.put_in_state(title, "disabled")
	if later is not None:
		bench.states.starts[bench.sound(title)] = NOW + timedelta(days=1)


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("la fiche en mémoire de la banque « {name} » s'ouvre"), target_fixture="card")
def opened(bench: Bench, qtbot: QtBot, name: str) -> BankCard:
	return bench.open(qtbot, bench.bank(name))


@when(parsers.parse("la fiche en mémoire copie la banque « {name} »"), target_fixture="card")
def copied(bench: Bench, qtbot: QtBot, name: str) -> BankCard:
	card = bench.open(qtbot, None)
	card.copy(bench.bank(name))
	return card


@when(parsers.parse("je nomme la banque « {name} » dans la fiche en mémoire"))
def named(card: BankCard, name: str) -> None:
	card.ui.internal_name.setText(name)


@when(parsers.parse("une indexation ajoute en mémoire « {title} » à la banque « {name} »"))
def indexed(bench: Bench, title: str, name: str) -> None:
	bank = bench.bank(name)
	bench.sounds.place(bank, [bench.sound(title)], len(bench.sounds.locked(bank)))


@when(parsers.parse("« {title} » est effacé en mémoire"))
def erased(bench: Bench, title: str) -> None:
	identifier = bench.sound(title)
	del bench.sounds.sounds[identifier]
	for places in bench.sounds.banks.values():
		places.pop(identifier, None)


def _choose(card: BankCard, *titles: str) -> None:
	card.ui.sounds.clearSelection()
	for line in card._lines():
		line.setSelected((titles == ()) or (line.text(0) in titles))


@when(parsers.parse("je retire « {title} » de la fiche en mémoire de la banque"))
def removed(card: BankCard, title: str) -> None:
	_choose(card, title)
	card.ui.remove_sound.click()


@when(parsers.re(r"j'ajoute (?P<titles>«.+») à la fiche en mémoire de la banque$"))
def added(bench: Bench, card: BankCard, titles: str) -> None:
	bench.chosen = [bench.sound(title) for title in NAME.findall(titles)]
	card.ui.add_sounds.click()


def _click(card: BankCard, *titles: str, action: str) -> None:
	"""Le clic droit sur ces sonores, ou sur tous."""
	_choose(card, *titles)
	menu = card.sound_menu(card.ui.sounds.selectedItems()[0])
	(entry,) = [entry for entry in menu.actions() if entry.text() == action]
	entry.trigger()


@when(parsers.parse("je désactive « {title} » depuis la fiche en mémoire de la banque"))
def disabling(card: BankCard, title: str) -> None:
	_click(card, title, action="Désactiver")


@when("j'active maintenant tous les sonores depuis la fiche en mémoire de la banque")
def enabling(card: BankCard) -> None:
	_click(card, action="Activer maintenant")


@when(
	"j'active maintenant tous les sonores depuis la fiche en mémoire de la banque, en laissant attendre ceux de plus tard"
)
def waiting(card: BankCard, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(dialogs, "ask_enabling", lambda _parent, later: later)
	_click(card, action="Activer maintenant")


@when(parsers.parse("la base en mémoire des banques ne répond plus, « {error} »"))
def lost(bench: Bench, error: str) -> None:
	bench.banks.error = error


@when("j'enregistre la fiche en mémoire de la banque")
def saved(card: BankCard) -> None:
	card.save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"la banque « (?P<name>[^»]+) » a en mémoire (?P<titles>«.+)"))
def in_memory(bench: Bench, name: str, titles: str) -> None:
	assert bench.sounds.locked(bench.bank(name)) == [bench.sound(title) for title in NAME.findall(titles)]


@then("les sonores de la banque n'ont pas été réécrits en mémoire")
def untouched(bench: Bench) -> None:
	assert bench.sounds.written == 0


@then(parsers.re(r"la fiche en mémoire de la banque montre (?P<titles>«.+)"))
def shown(card: BankCard, titles: str) -> None:
	assert [line.text(0) for line in card._lines()] == NAME.findall(titles)


@then("la fiche en mémoire de la banque avertit d'un sonore en anomalie")
def warned(card: BankCard) -> None:
	assert bank_to_sounds_in_anomaly(1) in card.warning.text()


@then(parsers.parse("la banque « {copy} » a en mémoire les réglages de « {name} »"))
def same_settings(bench: Bench, copy: str, name: str) -> None:
	banks = bench.banks.banks
	assert banks[bench.bank(copy)] == replace(banks[bench.bank(name)], name=copy)


@then(parsers.parse("la banque « {name} » n'a en mémoire aucun sonore"))
def without_sound(bench: Bench, name: str) -> None:
	assert bench.sounds.locked(bench.bank(name)) == []


@then(parsers.parse("« {title} » est « {state} » en mémoire"))
def in_state(bench: Bench, title: str, state: str) -> None:
	assert bench.states.stored[bench.sound(title)] == state


@then(parsers.parse("la fiche en mémoire de la banque demande de revérifier « {title} »"))
def rechecked(bench: Bench, card: BankCard, title: str) -> None:
	assert card.reenabled == [bench.sound(title)]


@then(parsers.re(r"la fiche en mémoire de la banque dit en erreur « (?P<text>.+) »$"))
def error(card: BankCard, text: str) -> None:
	assert not card.error.isHidden()
	assert card.error.text() == text


@then(parsers.parse("la fiche en mémoire de la banque a toujours le nom « {name} »"))
def still_named(card: BankCard, name: str) -> None:
	assert card.ui.internal_name.text() == name

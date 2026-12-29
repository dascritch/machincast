"""Scénarios de l'ajout de fichiers sonores depuis la liste des sonores
(https://github.com/dascritch/machincast/issues/30).

Les étapes de la fenêtre, des listes et des fenêtres de dialogue sont dans tests/interface_steps.py. La vérification
des fichiers ajoutés décode vraiment les fichiers de test ; ses scénarios peuvent la faire attendre, ou lui retirer ses
décodeurs, en remplaçant le décodage de l'indexeur.
"""

import re
import threading
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.indexer import check as indexer_check
from machincast.indexer.decoding import Check, UnavailableDecoder, check_file
from machincast.interface import check, sound_checks_postgres
from machincast.interface.card import Refusal
from machincast.interface.event_card import EventCard
from machincast.interface.lists import List
from machincast.interface.sound_card import SoundCard
from tests.interface_steps import WAITING, Connection, Context, list_, open_line, slide, tab_title, window
from tests.menu_steps import wait_check

scenarios("adding_files.feature")


@pytest.fixture
def resumption() -> Iterator[threading.Event]:
	"""Ce qu'attend une vérification qui attend ; la fin du scénario la libère."""
	event = threading.Event()
	yield event
	event.set()


@dataclass
class Decodings:
	"""Décodages en cours, et le plus grand nombre qui l'ont été à la fois."""

	ongoing: int = 0
	maximum: int = 0
	done: int = 0
	started: threading.Event = field(default_factory=threading.Event)
	lock: threading.Lock = field(default_factory=threading.Lock)


@pytest.fixture
def decodings() -> Decodings:
	return Decodings()


# ─── Étant donné ───────────────────────────────────────────


@given("une vérification des fichiers ajoutés qui attend")
def check_who_waiting(monkeypatch: pytest.MonkeyPatch, resumption: threading.Event, decodings: Decodings) -> None:
	def decode(path: Path, *, silence_threshold: float | None = None) -> Check:
		with decodings.lock:
			decodings.ongoing += 1
			decodings.done += 1
			decodings.maximum = max(decodings.maximum, decodings.ongoing)
		decodings.started.set()
		try:
			assert resumption.wait(WAITING / 1000), "la vérification attendue n'a jamais repris"
			return check_file(path, silence_threshold=silence_threshold)
		finally:
			with decodings.lock:
				decodings.ongoing -= 1

	monkeypatch.setattr(sound_checks_postgres, "check_file", decode)


@given("un disque des banques qui ne répond plus")
def stuck_disk(monkeypatch: pytest.MonkeyPatch, resumption: threading.Event, decodings: Decodings) -> None:
	def absent(_connection: Connection) -> list[Path]:
		decodings.started.set()
		resumption.wait(WAITING / 1000)
		return []

	monkeypatch.setattr(indexer_check, "absent_directories", absent)


@dataclass
class Late:
	"""La demande qui arrive quand le fil de la vérification se termine, et les vérifications faites."""

	identifiers: list[int] = field(default_factory=list)
	asked: bool = False
	done: int = 0


@pytest.fixture
def late() -> Late:
	return Late()


@given("une vérification demandée juste quand le fil de la précédente se termine")
def asked_while_ending(monkeypatch: pytest.MonkeyPatch, late: Late) -> None:
	"""https://github.com/dascritch/machincast/issues/552 : après que le fil a vu sa file vide, et avant qu'il se
	termine, une seconde demande arrive ; jamais l'attente d'un délai."""
	original_check, original_work, original_run = check.Checker.check, check.Checker._work, check.Checker._check

	def asks(self: check.Checker, identifiers: list[int], silence_threshold: float = -40.0) -> None:
		if late.identifiers == []:
			late.identifiers = list(identifiers)
		original_check(self, identifiers, silence_threshold)

	def works(self: check.Checker) -> None:
		original_work(self)
		# Le fil a vu la file vide, et va se terminer : il est encore vivant.
		if not late.asked:
			late.asked = True
			self.check(late.identifiers)

	def runs(self: check.Checker, identifiers: list[int], silence_threshold: float) -> str:
		late.done += 1
		return original_run(self, identifiers, silence_threshold)

	monkeypatch.setattr(check.Checker, "check", asks)
	monkeypatch.setattr(check.Checker, "_work", works)
	monkeypatch.setattr(check.Checker, "_check", runs)


@then("les deux vérifications ont été faites, et annoncées")
def both_done(interface: Context, qtbot: QtBot, late: Late) -> None:
	qtbot.waitUntil(lambda: late.done == 2, timeout=WAITING)
	wait_check(interface, qtbot)
	assert late.asked


@given("un indexeur qui ne sait pas décoder les fichiers")
def without_decoder(monkeypatch: pytest.MonkeyPatch) -> None:
	def decode(_path: Path, *, silence_threshold: float | None = None) -> Check:
		raise UnavailableDecoder("aucun décodeur pour ce format")

	monkeypatch.setattr(sound_checks_postgres, "check_file", decode)


# ─── Quand ─────────────────────────────────────────────────


@when(
	parsers.re(r"je dépose sur la liste des sonores (?P<what>.+?)(?P<relocation>, en ne proposant que le déplacement)?")
)
def drop_in(interface: Context, what: str, relocation: str | None) -> None:
	slide(interface, list_(interface).table, what, True, relocation is not None)


def event_card(interface: Context) -> EventCard:
	card = window(interface).ui.tabs.currentWidget()
	assert isinstance(card, EventCard)
	return card


@when(parsers.re(r"je dépose sur les éléments de la fiche (?P<what>.+)"))
def drop_in_card(interface: Context, what: str) -> None:
	slide(interface, event_card(interface).ui.items, what, True, False)


@when(parsers.parse("j'ouvre la fiche du fichier « {path} »"))
def open_file_card(interface: Context, qtbot: QtBot, path: str) -> None:
	open_line(interface, qtbot, interface.path(path))


@when("l'enregistrement de la fiche est refusé")
def refused(interface: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	def refuse(_card: EventCard, _identifier: int) -> None:
		raise Refusal("refusée")

	monkeypatch.setattr(EventCard, "_check_written", refuse)
	assert not event_card(interface).save()


@when("la vérification attendue reprend, et se termine")
def resume(interface: Context, qtbot: QtBot, resumption: threading.Event) -> None:
	resumption.set()
	wait_check(interface, qtbot)


@when(parsers.re(r"la vérification (?:en est à son premier décodage|attend le disque)"))
def first_decoding(decodings: Decodings) -> None:
	assert decodings.started.wait(WAITING / 1000), "la vérification n'a jamais commencé"


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"la barre d'état a annoncé, dans l'ordre, (?P<texts>.+)"))
def ordinates_announcements(interface: Context, texts: str) -> None:
	expected_list = re.findall(r"« (.+?) »(?:, |$)", texts)
	final_list = []
	for announces in interface.announcements:
		if announces.startswith("Vérification"):
			final_list.append(announces)
	assert final_list == expected_list


@then(parsers.parse("la fiche ouverte montre l'état « {state} »"))
def shown_state(interface: Context, state: str) -> None:
	card = window(interface).ui.tabs.currentWidget()
	assert isinstance(card, SoundCard)
	assert card.ui.state.currentText().casefold() == state


@then(parsers.parse("la fiche montre encore ses {count:d} éléments, sans rien demander"))
def untouched(interface: Context, count: int) -> None:
	card = event_card(interface)
	assert (card.modified, card.ui.items.model().rowCount()) == (True, count)


@then("les vérifications ont décodé un fichier à la fois")
def a_has_times(decodings: Decodings) -> None:
	assert decodings.maximum == 1


@then("aucun autre fichier n'a été décodé")
def single_decoding(decodings: Decodings) -> None:
	assert decodings.done == 1


@then("le journal ne parle d'aucune vérification abandonnée")
def nothing_abandoned(caplog: pytest.LogCaptureFixture) -> None:
	assert "abandonnée" not in caplog.text


@then("la vérification des fichiers ajoutés est terminée")
def finished(interface: Context) -> None:
	assert not window(interface).checker.ongoing()


@then("les sonores ajoutés sont en base :")
def in_database(interface: Context, empty_database: Connection, datatable: list[list[str]]) -> None:
	"""Les sonores dont le fichier est dans le répertoire du scénario, par emplacement ; la durée à la seconde."""
	headers, *rows = datatable
	expected_list = []
	for row_values in rows:
		cells = []
		for v in row_values:
			cells.append(interface.path(v.strip()))
		expected_list.append(dict(zip(headers, cells, strict=True)))
	fetched_list = empty_database.execute(
		"SELECT location, type::text, state::text, artist, title, duration FROM sounds"
		" WHERE location LIKE %s || '/%%' ORDER BY location",
		(str(interface.directory),),
	).fetchall()
	found_list = []
	for location, sound_type, state, artist, title, duration in fetched_list:
		if isinstance(duration, timedelta):
			duration = timedelta(seconds=round(duration.total_seconds()))
		values = (location, sound_type, state, artist, title, duration)
		header_list = []
		for header in headers:
			header_list.append(header.strip())
		found_cells = []
		for v in values:
			found_cells.append(str(v))
		found_list.append(dict(zip(header_list, found_cells, strict=True)))
	assert found_list == sorted(expected_list, key=lambda line: line["location"])


@then(parsers.parse("seule la liste « {title} » propose « ➕ Ajouter des fichiers… » et accepte les dépôts"))
def only_list(interface: Context, title: str) -> None:
	tabs = window(interface).ui.tabs
	with_ = []
	for index in range(tabs.count()):
		opened = tabs.widget(index)
		if isinstance(opened, List):
			button = opened.ui.add_files
			if (not button.isHidden()) or (opened.table.acceptDrops()):
				assert (button.text(), opened.table.acceptDrops()) == ("➕ Ajouter des fichiers…", True)
				with_.append(tab_title(tabs, index))
	assert with_ == [title]

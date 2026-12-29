"""Scénarios des vérifications sur la doublure de leur port (https://github.com/dascritch/machincast/issues/1159)."""

import re

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.check import Checker, FullCheck
from machincast.interface.sound_checks_repository import CheckedSound
from tests.doubles.sound_checks import InMemorySoundChecks
from tests.interface_steps import NAME, WAITING
from tests.waiting import quiet

scenarios("sound_checks.feature")

THRESHOLD = -40.0


@pytest.fixture
def checks() -> InMemorySoundChecks:
	return InMemorySoundChecks()


@pytest.fixture
def checker(checks: InMemorySoundChecks) -> Checker:
	return Checker(checks)


@pytest.fixture
def full_check(checks: InMemorySoundChecks) -> FullCheck:
	return FullCheck(checks)


@pytest.fixture
def announced(checker: Checker) -> list[str]:
	texts: list[str] = []
	checker.finished.connect(texts.append)
	return texts


@pytest.fixture
def audits(full_check: FullCheck) -> list[tuple[int, str]]:
	texts: list[tuple[int, str]] = []
	full_check.finished.connect(lambda sound, text: texts.append((sound, text)))
	return texts


# ─── Étant donné ───────────────────────────────────────────


@given("les sonores à vérifier :")
def sounds(checks: InMemorySoundChecks, datatable: list[list[str]]) -> None:
	for row in datatable[1:]:
		identifier, artist, title, location, found = [cell.strip() for cell in row]
		checks.sounds[int(identifier)] = CheckedSound((artist) or (None), (title) or (None), location, "preview")
		checks.found[int(identifier)] = found


@given(parsers.parse("la vérification impossible : « {reason} »"))
def impossible(checks: InMemorySoundChecks, reason: str) -> None:
	checks.error = reason


@given("une vérification retenue")
def retained(checks: InMemorySoundChecks) -> None:
	checks.resumption.clear()


# ─── Quand ─────────────────────────────────────────────────


@when("la vérification redevient possible")
def possible(checks: InMemorySoundChecks) -> None:
	checks.error = ""


@when(parsers.re(r"je demande la vérification (?:du sonore|des sonores) (?P<identifiers>[\d et]+)"))
def ask(checker: Checker, announced: list[str], identifiers: str) -> None:
	checker.check([int(identifier) for identifier in re.findall(r"\d+", identifiers)])


@when("les vérifications sont arrêtées")
def halted(checks: InMemorySoundChecks, checker: Checker) -> None:
	assert checks.started.wait(WAITING / 1000), "la vérification n'a jamais commencé"
	checker.halt()


@when(parsers.re(r"je (?P<gesture>demande|redemande) l'audit du sonore (?P<sound>\d+)"))
def ask_audit(full_check: FullCheck, audits: list[tuple[int, str]], gesture: str, sound: str) -> None:
	audits.clear()
	full_check.launch(int(sound), THRESHOLD, force=gesture == "redemande")


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"les vérifications annoncent (?P<texts>«.+)"))
def announces(checker: Checker, qtbot: QtBot, announced: list[str], texts: str) -> None:
	qtbot.waitUntil(lambda: not checker.ongoing(), timeout=WAITING)
	assert announced == NAME.findall(texts)


@then(parsers.parse("les vérifications annoncent aussi « {text} »"))
def announces_too(checker: Checker, qtbot: QtBot, announced: list[str], text: str) -> None:
	qtbot.waitUntil(lambda: not checker.ongoing(), timeout=WAITING)
	assert announced[1:] == [text]


@then(parsers.parse("les sonores relus sont {identifiers}"))
def read_again(checks: InMemorySoundChecks, identifiers: str) -> None:
	assert checks.read == [int(identifier) for identifier in identifiers.split(", ")]


@then("aucun sonore n'est relu, et rien n'est annoncé")
def nothing(checks: InMemorySoundChecks, checker: Checker, qtbot: QtBot, announced: list[str]) -> None:
	checks.resumption.set()
	quiet(qtbot, 50, reason="une annonce, qu'un fil mal arrêté enverrait à la boucle de l'interface")
	assert (checks.read, announced, checker.ongoing()) == ([], [], False)


@then(parsers.parse("l'audit du sonore {sound:d} annonce « {text} »"))
def audit_announces(full_check: FullCheck, qtbot: QtBot, audits: list[tuple[int, str]], sound: int, text: str) -> None:
	qtbot.waitUntil(lambda: not full_check.ongoing(), timeout=WAITING)
	assert audits == [(sound, text)]

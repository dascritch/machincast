"""Scénarios de l'écran des comptes de l'intranet sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

import pytest
from PySide6.QtWidgets import QDialogButtonBox
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface.api_tab import ApiScreen, ApiUserDialog
from tests.doubles.account_sessions import InMemoryAccountSessions
from tests.doubles.accounts import InMemoryAccounts
from tests.doubles.authenticators import InMemoryAuthenticators
from tests.interface_steps import NAME

scenarios("api_screen.feature")

PASSWORD = "un mot de passe assez long"


@pytest.fixture
def accounts() -> InMemoryAccounts:
	return InMemoryAccounts()


@pytest.fixture
def account_sessions() -> InMemoryAccountSessions:
	return InMemoryAccountSessions()


@pytest.fixture
def announced() -> list[str]:
	return []


@given(parsers.parse("l'écran des comptes « {first} » et « {second} », « {chosen} » choisi"), target_fixture="screen")
def screen(
	accounts: InMemoryAccounts,
	account_sessions: InMemoryAccountSessions,
	announced: list[str],
	qtbot: QtBot,
	first: str,
	second: str,
	chosen: str,
) -> ApiScreen:
	for name in (first, second):
		accounts.create(name, "scrypt$essai", "consult")
	opened = ApiScreen(accounts, account_sessions, InMemoryAuthenticators())
	opened.announces.connect(announced.append)
	qtbot.addWidget(opened)
	choose(opened, chosen)
	return opened


@given(parsers.parse("{count:d} sessions ouvertes du compte choisi"))
def opened_sessions(accounts: InMemoryAccounts, screen: ApiScreen, count: int) -> None:
	account = screen.chosen()
	assert account is not None
	accounts.opened[account] = count


@given("une session générée pour chaque compte")
def generated(accounts: InMemoryAccounts, account_sessions: InMemoryAccountSessions, screen: ApiScreen) -> None:
	for user in accounts.accounts():
		account_sessions.create(user.identifier, user.name, 1)
	screen.refresh_sessions()


@when(parsers.parse("je choisis le compte « {name} » à l'écran des comptes"))
def choose(screen: ApiScreen, name: str) -> None:
	users = screen.ui.users
	users.setCurrentItem(users.topLevelItem(_names(screen).index(name)))


@when("je désactive ou réactive le compte choisi")
def toggle(screen: ApiScreen) -> None:
	screen.ui.disable.click()


@when("la base ne répond plus à l'écran des comptes")
def unreachable(accounts: InMemoryAccounts, account_sessions: InMemoryAccountSessions) -> None:
	accounts.error = "connexion perdue"
	account_sessions.error = "connexion perdue"


@when("l'écran des comptes se relit")
def refreshed(screen: ApiScreen) -> None:
	screen.refresh()


@when(parsers.parse("je saisis un nouveau compte « {name} »"), target_fixture="dialog")
def fill(accounts: InMemoryAccounts, qtbot: QtBot, name: str) -> ApiUserDialog:
	dialog = ApiUserDialog(None, accounts.name_taken, None)
	qtbot.addWidget(dialog)
	dialog.ui.name.setText(name)
	dialog.ui.password.setText(PASSWORD)
	dialog.ui.confirmation.setText(PASSWORD)
	dialog.ui.buttons.button(QDialogButtonBox.StandardButton.Ok).click()
	return dialog


def _names(screen: ApiScreen) -> list[str]:
	users = screen.ui.users
	return [users.topLevelItem(row).text(0) for row in range(users.topLevelItemCount())]


@then(parsers.re(r"l'écran des comptes montre (?P<names>«.+)"))
def shows(screen: ApiScreen, names: str) -> None:
	assert _names(screen) == NAME.findall(names)


@then(parsers.parse("l'écran des comptes montre {count:d} session"))
def shows_sessions(screen: ApiScreen, count: int) -> None:
	assert screen.ui.sessions.topLevelItemCount() == count


@then(parsers.parse("l'écran des comptes annonce « {text} »"))
def announces(announced: list[str], text: str) -> None:
	assert announced[-1] == text


@then(parsers.parse("la fenêtre du compte dit « {text} »"))
def dialog_says(dialog: ApiUserDialog, text: str) -> None:
	assert dialog.ui.refusal.text() == text

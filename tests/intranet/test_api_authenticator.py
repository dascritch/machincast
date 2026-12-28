"""Scénarios de l'application d'authentification d'un compte, réglée dans l'onglet « API »
(https://github.com/dascritch/machincast/issues/601, https://github.com/dascritch/machincast/issues/1156)."""

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface import api_tab
from tests.database_fixtures import SECRETS_KEY
from tests.interface_steps import Connection, Context
from tests.intranet_steps import screen

scenarios("api_authenticator.feature")


@pytest.fixture(autouse=True)
def shown(monkeypatch: pytest.MonkeyPatch) -> list[str]:
	"""Les clés que l'onglet montre, chacune aussitôt enregistrée."""
	keys: list[str] = []

	def show(_parent: object, _name: str, secret: str, _uri: str) -> bool:
		keys.append(secret)
		return True

	monkeypatch.setattr(api_tab, "show_authenticator", show)
	return keys


@given("une interface sans clé des secrets")
def without_key(interface: Context) -> None:
	interface.secrets_key = None


@when("je règle son application d'authentification")
def set_up(interface: Context) -> None:
	screen(interface).ui.authenticator.click()


@then(parsers.parse("l'onglet API dit que l'application de « {name} » est réglée"))
def is_set(interface: Context, name: str) -> None:
	users = screen(interface).ui.users
	item = users.currentItem()
	assert item is not None
	assert (
		item.text(0),
		api_tab.AUTHENTICATOR_SET in [item.text(column) for column in range(users.columnCount())],
	) == (
		name,
		True,
	)


@then("la clé montrée n'est en base que chiffrée par parameters.key")
def encrypted(empty_database: Connection, shown: list[str]) -> None:
	(key,) = shown
	found = empty_database.execute(
		"SELECT strpos(totp_secret, %s), pgp_sym_decrypt(dearmor(totp_secret), %s) FROM api_users", (key, SECRETS_KEY)
	).fetchall()
	assert found == [(0, key)]


@then(parsers.parse("la fenêtre « {title} » dit « {text} »"))
def informed(interface: Context, title: str, text: str) -> None:
	(said,) = interface.questions
	assert said.startswith(f"information : {title} : {text}"), said


@then("aucune clé n'est montrée")
def no_key(shown: list[str]) -> None:
	assert shown == []

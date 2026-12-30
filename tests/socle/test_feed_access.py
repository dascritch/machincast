"""Le secret d'un flux se lit en Result : Err(WrongSecretKey) pour une clé qui ne le déchiffre pas
(https://github.com/dascritch/machincast/issues/845, https://github.com/dascritch/machincast/issues/804)."""

import contextlib

import psycopg
import pytest

from machincast.shared import feed_access
from machincast.shared.feed_access import BASIC, Authentication, read_authentication, without_key
from machincast.shared.parameters import WrongSecretKey
from machincast.shared.result import Err, Ok

SEALED = {"authentication": {"kind": BASIC, "user": "compte", "secret": "armure"}}


class FakeConnection:
	"""Une connexion sans base : la transaction ne fait rien."""

	def transaction(self) -> contextlib.AbstractContextManager[None]:
		return contextlib.nullcontext()


def test_sans_authentification_le_résultat_est_ok_none() -> None:
	assert read_authentication(FakeConnection(), {}, "clé") == Ok(None)


def test_sans_clé_le_secret_reste_vide() -> None:
	assert read_authentication(FakeConnection(), SEALED, None) == Ok(Authentication(BASIC, "compte", "", ""))


def test_le_secret_déchiffré_entre_dans_lauthentification(monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(feed_access.queries, "unseal", lambda connection, sealed, key: ("mot de passe",))
	assert read_authentication(FakeConnection(), SEALED, "clé") == Ok(
		Authentication(BASIC, "compte", "", "mot de passe")
	)


def test_une_clé_qui_ne_déchiffre_pas_donne_un_err(monkeypatch: pytest.MonkeyPatch) -> None:
	def refused(connection: object, sealed: str, key: str) -> None:
		raise psycopg.Error("clé refusée")

	monkeypatch.setattr(feed_access.queries, "unseal", refused)
	outcome = read_authentication(FakeConnection(), SEALED, "fausse clé")
	assert isinstance(outcome, Err)
	assert isinstance(outcome.error, WrongSecretKey)


def test_sans_clé_on_garde_le_compte_et_le_secret_vide() -> None:
	assert without_key(SEALED) == Authentication(BASIC, "compte", "", "")
	assert without_key({}) is None

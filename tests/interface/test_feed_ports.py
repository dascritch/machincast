"""Scénarios de la fiche d'un feed sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from datetime import datetime, timedelta

import pytest
from PySide6.QtWidgets import QLineEdit
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast import service
from machincast.clock import FixedClock
from machincast.interface.card_ports import CardPorts
from machincast.interface.feed_card import FeedCard
from machincast.interface.feed_ports import FeedPorts
from machincast.interface.feeds_repository import EditedFeed
from machincast.shared.feed_access import BASIC, Authentication
from tests.doubles.card import InMemoryCard
from tests.doubles.deletion import InMemoryDeletion
from tests.doubles.feeds import InMemoryFeeds
from tests.interface_steps import NAME

scenarios("feed_ports.feature")

NOW = datetime(2026, 12, 29, 12).astimezone()
KEY, OTHER_KEY = "une clé de test", "une autre clé"
URL = "https://machin.exemple/live"
BUFFER = timedelta(seconds=2)


class Written(InMemoryCard):
	"""La ligne donnée aux plugins, sans l'aller chercher dans la doublure des feeds."""

	def row(self, identifier: int) -> dict[str, object]:
		return {"id": identifier}


class Counted(InMemoryFeeds):
	"""Les feeds, et le nombre de fois où l'un d'eux s'écrit."""

	written = 0

	def update(self, identifier: int, feed: EditedFeed) -> None:
		super().update(identifier, feed)
		self.written += 1


@pytest.fixture
def feeds() -> Counted:
	return Counted(KEY)


@pytest.fixture(autouse=True)
def without_service(monkeypatch: pytest.MonkeyPatch) -> None:
	"""Sans le service installé, l'œil ne demande rien : ni question, ni polkit."""
	monkeypatch.setattr(service, "read_state", lambda: service.ABSENT)


def _opened(feeds: InMemoryFeeds, qtbot: QtBot, identifier: int | None) -> FeedCard:
	card = CardPorts(Written(), InMemoryDeletion(), lambda *_asked: [], lambda *_told: None, lambda *_chosen: [])
	opened = FeedCard(FeedPorts(card, feeds), identifier, FixedClock(NOW))
	qtbot.addWidget(opened)
	return opened


def _identifier(feeds: InMemoryFeeds, name: str) -> int:
	(found,) = [identifier for identifier, feed in feeds.feeds.items() if feed.name == name]
	return found


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("en mémoire, le feed « {name} », au compte « {user} » et au mot de passe « {secret} »"))
def with_account(feeds: Counted, name: str, user: str, secret: str) -> None:
	feeds.insert(EditedFeed(name, URL, BUFFER, Authentication(BASIC, user=user, secret=secret)))


@given(parsers.parse("en mémoire, le feed « {name} », sans authentification"))
def without_authentication(feeds: Counted, name: str) -> None:
	feeds.insert(EditedFeed(name, URL, BUFFER))


@given(parsers.parse("en mémoire, le feed « {name} » de l'entrée audio « {device} »"))
def audio_input(feeds: Counted, name: str, device: str) -> None:
	feeds.insert(EditedFeed(name, f"input:{device}", BUFFER))
	feeds.written = 0


@given("en mémoire, une autre clé des secrets")
def other_key(feeds: Counted) -> None:
	feeds.key = OTHER_KEY


@given("en mémoire, aucune clé des secrets")
def no_key(feeds: Counted) -> None:
	feeds.key = None


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("la fiche en mémoire du feed « {name} » s'ouvre"), target_fixture="card")
def opened(feeds: Counted, qtbot: QtBot, name: str) -> FeedCard:
	return _opened(feeds, qtbot, _identifier(feeds, name))


@when("une fiche en mémoire s'ouvre pour un nouveau feed", target_fixture="card")
def new(feeds: Counted, qtbot: QtBot) -> FeedCard:
	return _opened(feeds, qtbot, None)


@when(parsers.parse("je nomme le feed « {name} » dans la fiche en mémoire"))
def named(card: FeedCard, name: str) -> None:
	card.ui.name.setText(name)


@when(parsers.parse("je tape l'adresse « {url} » dans la fiche en mémoire"))
def addressed(card: FeedCard, url: str) -> None:
	card.ui.url.setText(url)


@when(parsers.parse("je choisis l'authentification « {kind} » dans la fiche en mémoire"))
def authenticated(card: FeedCard, kind: str) -> None:
	card.ui.authentication.setCurrentText(kind)


@when(parsers.parse("je tape le secret « {secret} » dans la fiche en mémoire"))
def typed(card: FeedCard, secret: str) -> None:
	card.ui.secret.setText(secret)


@when("je clique sur l'œil de la fiche en mémoire")
def revealing(card: FeedCard) -> None:
	card.ui.reveal.click()


@when(parsers.parse("la base en mémoire des feeds ne répond plus, « {error} »"))
def lost(feeds: Counted, error: str) -> None:
	feeds.error = error


@when("j'enregistre la fiche en mémoire du feed")
def saved(card: FeedCard) -> None:
	card.save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.re(r"le secret de la fiche en mémoire est vide, marqué « ?(?P<mark>[^»]*?) ?»$"))
def empty_secret(card: FeedCard, mark: str) -> None:
	assert (card.ui.secret.text(), card.ui.secret.placeholderText()) == ("", mark)


@then("aucun secret n'a été demandé à la base")
def nothing_asked(feeds: Counted) -> None:
	assert feeds.asked == 0


@then(parsers.parse("le feed « {name} » garde en mémoire le secret « {secret} »"))
def kept(feeds: Counted, name: str, secret: str) -> None:
	assert feeds.secrets[_identifier(feeds, name)] == (KEY, secret)


@then(parsers.parse("la fiche en mémoire révèle « {secret} »"))
def revealed(card: FeedCard, secret: str) -> None:
	assert (card.ui.secret.text(), card.ui.secret.echoMode()) == (secret, QLineEdit.EchoMode.Normal)


@then(
	parsers.re(
		r"la pré-écoute de la fiche en mémoire s'authentifie par « (?P<user>[^»]+) » et « ?(?P<secret>[^»]*?) ?»$"
	)
)
def previewed(card: FeedCard, user: str, secret: str) -> None:
	source = card.source()
	assert source is not None
	assert source.authentication is not None
	assert (source.authentication.user, source.authentication.secret) == (user, secret)


@then(parsers.parse("la fiche en mémoire cache le secret, et avertit de « {text} »"))
def hidden(card: FeedCard, text: str) -> None:
	assert (card.ui.secret.text(), card.ui.secret.echoMode()) == ("", QLineEdit.EchoMode.Password)
	assert not card.ui.reveal.isChecked()
	assert text in card.warning.text()


@then(parsers.re(r"la fiche en mémoire du feed dit en erreur « (?P<text>.+) »$"))
def error(card: FeedCard, text: str) -> None:
	assert not card.error.isHidden()
	assert card.error.text() == text


@then(parsers.re(r"les feeds en mémoire sont (?P<names>«.+)"))
def all_feeds(feeds: Counted, names: str) -> None:
	assert [feed.name for feed in feeds.feeds.values()] == NAME.findall(names)


@then("aucun feed n'a été écrit en mémoire")
def nothing_written(feeds: Counted) -> None:
	assert feeds.written == 0

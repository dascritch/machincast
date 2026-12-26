"""Scénarios du contrat des échanges avec Machin player (https://github.com/dascritch/machincast/issues/1088)."""

from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.player.state import INSERTION_BLANKS, INTERRUPTIONS
from machincast.shared.grid import Priority
from machincast.shared.protocol import player_pb2 as contract

scenarios("player_contract.feature")

START = datetime(2026, 10, 14, 18, 0, 0, 250000, tzinfo=UTC)
SENT: dict[str, dict[str, Any]] = {
	"avec un champ que le contrat ignore": {"advance": {"event_id": 12, "event": 12}},
	"avec un texte à la place d'un identifiant": {"advance": {"event_id": "douze"}},
}


@dataclass
class Exchange:
	state: contract.State = field(default_factory=contract.State)
	read: contract.State = field(default_factory=contract.State)
	request: contract.Request = field(default_factory=contract.Request)
	refused: bool = False


@pytest.fixture
def exchange() -> Exchange:
	return Exchange()


def named(prefix: str, values: Iterable[str]) -> set[str]:
	"""Les noms que le contrat donne à ces valeurs, et celui de la valeur non précisée."""
	return {f"{prefix}_UNSPECIFIED"} | {f"{prefix}_{value.upper()}" for value in values}


@then("le contrat a une valeur pour chaque priorité d'un événement, et aucune autre")
def priorities() -> None:
	assert set(contract.Priority.keys()) == named("PRIORITY", Priority)


@then("le contrat a une valeur pour chaque élément à interrompre, et aucune autre")
def interruptions() -> None:
	assert set(contract.Interruption.keys()) == named("INTERRUPTION", INTERRUPTIONS.values())


@then("le contrat a une valeur pour chaque place d'un blanc inséré, et aucune autre")
def blanks() -> None:
	assert set(contract.InsertionBlank.keys()) == named("INSERTION_BLANK", filter(None, INSERTION_BLANKS.values()))


@given("un état publié, avec un sonore à l'antenne, le suivant, et un artiste inconnu")
def published(exchange: Exchange) -> None:
	event = contract.Occurrence(
		id=3, name="Matinale", priority=contract.PRIORITY_SHOW, wall_start="2026-10-14T20:00:00"
	)
	jingle = contract.Sound(id=31, type=contract.SOUND_TYPE_FILE, title="Jingle", duration_seconds=8.0, event=event)
	song = contract.Sound(
		id=12,
		type=contract.SOUND_TYPE_FILE,
		artist="Les Gaufres",
		title="Café à minuit",
		duration_seconds=214.5,
		event=event,
	)
	exchange.state = contract.State(
		published_at=START,
		status=contract.STATUS_PLAYING,
		current=contract.PlayingSound(sound=song, start=START, position_seconds=30.0, progress=0.14),
		next=contract.PlannedSound(sound=jingle, healthy=True),
	)


@when("je l'écris puis le relis")
def written_then_read(exchange: Exchange) -> None:
	exchange.read = contract.State.FromString(exchange.state.SerializeToString())


@then("le message relu est le même")
def same(exchange: Exchange) -> None:
	assert exchange.read == exchange.state
	assert exchange.read.current.start.ToDatetime(UTC) == START


@then("l'artiste inconnu est absent, et non vide")
def absent_artist(exchange: Exchange) -> None:
	assert not exchange.read.next.sound.HasField("artist")
	assert exchange.read.current.sound.HasField("artist")


@when(parsers.parse("je construis une demande {fault}"))
def built(exchange: Exchange, fault: str) -> None:
	try:
		contract.Request(**SENT[fault])
	except (TypeError, ValueError):
		exchange.refused = True


@then("elle est refusée")
def refused(exchange: Exchange) -> None:
	assert exchange.refused


@given("une demande d'interruption")
def interruption(exchange: Exchange) -> None:
	exchange.request.interrupt.item = contract.INTERRUPTION_SOUND


@when("j'y ajoute une insertion")
def insertion_added(exchange: Exchange) -> None:
	exchange.request.insert.bank_id = 4


@then("elle ne demande plus que l'insertion")
def only_insertion(exchange: Exchange) -> None:
	assert exchange.request.WhichOneof("command") == "insert"
	assert not exchange.request.HasField("interrupt")

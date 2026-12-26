"""Chaque bouton du cartouchier envoie une demande que Machin player sait lire
(https://github.com/dascritch/machincast/issues/1089)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "src"))

from machincast_cartwall.buttons import ACTIONS, BLANKS, Button, request

from machincast.player.state import read_request
from machincast.shared.protocol import player_pb2 as contract

STATE = contract.State(next_event=contract.Occurrence(id=12))


@pytest.mark.parametrize("action", ACTIONS)
def test_chaque_action_se_lit(action: str) -> None:
	sent = request(Button(id=1, label="Bouton", colour="#000000", action=action, target=7), STATE)

	assert sent is not None
	read = read_request(sent)
	aimed = {read.event, read.feed, read.sequence, read.bank} - {None}
	assert aimed in ({7}, {12}, set())
	assert (aimed == {7}) == (ACTIONS[action][1] is not None)


@pytest.mark.parametrize("blank", BLANKS)
def test_chaque_blanc_se_lit(blank: str | None) -> None:
	sent = request(Button(id=1, label="Bouton", colour="#000000", action="insert_bank", target=7, blank=blank), STATE)

	assert sent is not None
	assert read_request(sent).blank == blank

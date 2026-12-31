"""Une commande qui arrondit ne change pas ce qu'elle ne fait que montrer (https://github.com/dascritch/machincast/issues/1283)."""

from collections.abc import Iterator
from datetime import timedelta

import pytest
from pytestqt.qtbot import QtBot

from machincast.interface.fine_settings import Side

MEASURED = timedelta(seconds=2.347)
FADE = timedelta(seconds=3.217)


@pytest.fixture
def side(qtbot: QtBot) -> Iterator[Side]:
	"""La fin d'un sonore, dont le point du fade-out est à 1,264 s de la fin, sur des commandes au dixième."""
	found = Side(entry=False)
	for control in (found.silence, found.point, found.duration):
		qtbot.addWidget(control)
	found.fill(MEASURED, {"fade_out_point": 1.264}, FADE.total_seconds(), auto=False)
	yield found


def test_what_is_only_shown_stays_exact(side: Side) -> None:
	assert (side.silence.value(), side.point.value(), side.duration.value()) == (2.3, 1.3, 32)
	assert (side.played(), side.crossfade()) == (MEASURED, FADE)
	assert side.own() == {"fade_out_point": 1.264, "fade_out_position": None}


def test_what_is_changed_is_what_the_control_shows(side: Side) -> None:
	side.silence.setValue(1.5)
	side.point.setValue(0.5)
	side.duration.setValue(20)
	assert (side.played(), side.crossfade()) == (timedelta(seconds=1.5), timedelta(seconds=2))
	assert side.own()["fade_out_point"] == 0.5


def test_a_point_without_its_own_setting_has_none(side: Side) -> None:
	"""Le point suit alors la borne mesurée, au millième près."""
	side.fill(MEASURED, {}, 0, auto=True)
	assert side.own()["fade_out_point"] is None


def test_a_listener_already_reads_the_exact_value(side: Side) -> None:
	"""La commande prévient de son changement pendant qu'elle reçoit la valeur."""
	read = []
	side.silence.valueChanged.connect(lambda _value: read.append(side.played()))
	side.fill(timedelta(seconds=4.768), {}, 0, auto=True)
	assert read == [timedelta(seconds=4.768)]

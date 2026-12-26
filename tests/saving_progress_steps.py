"""Étapes partagées : la barre de progression d'un enregistrement (https://github.com/dascritch/machincast/issues/780).
Chargé comme greffon pytest par tests/conftest.py.

L'horloge de l'interface n'avance que des durées que le scénario donne aux écritures. L'enregistrement prévient la barre
entre deux d'entre elles : ce qu'elle montre alors est relevé, avec sa place dans la fenêtre.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

import psycopg
import pytest
from psycopg.rows import TupleRow
from pytest_bdd import given, parsers, then

from machincast.interface import progress
from machincast.interface.progress import ProgressFrame, SavingProgress
from machincast.interface.queries import banks, events, groups
from tests.interface_steps import Connection, Context, opened_card, window


@dataclass
class ShownProgress:
	steps: list[tuple[str, str]] = field(default_factory=list)
	"""Le traitement et la part faite, à chaque fois que la barre se montrait."""
	centred: list[bool] = field(default_factory=list)
	"""Si elle était au milieu de la fiche, et non grisée avec elle."""


def visible_frames(interface: Context) -> list[ProgressFrame]:
	return [frame for frame in window(interface).findChildren(ProgressFrame) if frame.isVisible()]


@pytest.fixture
def shown_progress(interface: Context, monkeypatch: pytest.MonkeyPatch) -> ShownProgress:
	shown = ShownProgress()
	follow = SavingProgress.follow

	def followed(saving: SavingProgress, *step: Any) -> None:
		follow(saving, *step)
		for frame in visible_frames(interface):
			card = opened_card(interface)
			middle = card.mapTo(window(interface), card.rect().center())
			shown.steps.append((frame.caption.text(), frame.bar.text()))
			shown.centred.append((frame.isEnabled()) and ((frame.geometry().center() - middle).manhattanLength() <= 2))

	monkeypatch.setattr(SavingProgress, "follow", followed)
	return shown


def _slowed(interface: Context, duration: str, original: Callable[..., Any]) -> Callable[..., Any]:
	"""La même écriture, qui prend cette durée à l'horloge de l'interface."""

	def write(*arguments: Any, **options: Any) -> Any:
		result = original(*arguments, **options)
		assert interface.clock is not None
		interface.clock.advance(timedelta(seconds=float(duration.replace(",", "."))))
		return result

	return write


@given(parsers.parse("la liste d'une banque s'écrit par {count:d} sonore à la fois, en {duration} seconde"))
def slow_bank(
	interface: Context, shown_progress: ShownProgress, monkeypatch: pytest.MonkeyPatch, count: int, duration: str
) -> None:
	monkeypatch.setattr(progress, "SLICE", count)
	monkeypatch.setattr(banks, "place_sounds", _slowed(interface, duration, banks.place_sounds))


@given(parsers.parse("l'état des sonores s'écrit par {count:d} sonore à la fois, en {duration} seconde"))
def slow_states(
	interface: Context, shown_progress: ShownProgress, monkeypatch: pytest.MonkeyPatch, count: int, duration: str
) -> None:
	"""Le changement d'état d'une tranche vide ne prend pas de temps."""
	monkeypatch.setattr(progress, "SLICE", count)
	monkeypatch.setattr(groups, "enable", _slowed(interface, duration, groups.enable))
	monkeypatch.setattr(groups, "disable", _slowed(interface, duration, groups.disable))


@given(parsers.parse("un événement s'écrit en {duration} seconde"))
def slow_event(
	interface: Context, shown_progress: ShownProgress, monkeypatch: pytest.MonkeyPatch, duration: str
) -> None:
	monkeypatch.setattr(events, "update", _slowed(interface, duration, events.update))


@given(parsers.parse("la base refuse le sonore à la position {position:d} d'une banque"))
def refused_sound(monkeypatch: pytest.MonkeyPatch, position: int) -> None:
	place_sounds = banks.place_sounds

	def refuse(connection: psycopg.Connection[TupleRow], bank: int, sounds: list[int], after: int) -> None:
		if after + 1 == position:
			raise psycopg.OperationalError("disque plein")
		place_sounds(connection, bank, sounds, after)

	monkeypatch.setattr(banks, "place_sounds", refuse)


@given("la fenêtre demande à se fermer pendant que la liste d'une banque s'écrit")
def closing_meanwhile(interface: Context, monkeypatch: pytest.MonkeyPatch) -> None:
	place_sounds = banks.place_sounds

	def close(connection: Connection, bank: int, sounds: list[int], after: int) -> None:
		place_sounds(connection, bank, sounds, after)
		window(interface).close()

	monkeypatch.setattr(banks, "place_sounds", close)


@then("la barre de progression a montré, au milieu de la fiche :")
def showed(shown_progress: ShownProgress, datatable: list[list[str]]) -> None:
	_headers, *expected = datatable
	assert shown_progress.steps == [(step, part) for step, part in expected]
	assert all(shown_progress.centred), shown_progress.centred


@then("aucune barre de progression ne s'est montrée")
def showed_nothing(shown_progress: ShownProgress) -> None:
	assert shown_progress.steps == []


@then("la barre de progression n'est plus là")
def gone(interface: Context) -> None:
	assert visible_frames(interface) == []

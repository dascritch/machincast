"""Étapes partagées des points d'extension des plugins (https://github.com/dascritch/machincast/issues/348).

Chargé comme greffon pytest par tests/conftest.py. Recorder imite un plugin qui garde ce qu'il reçoit ; le journal du
binaire dit l'échec d'un plugin (machincast.plugins.points.FAILED), et une réponse qui n'est pas ce que le point attend.
"""

import dataclasses
import logging
import threading
from collections.abc import Callable, Iterable, Mapping
from datetime import datetime, timedelta
from types import MappingProxyType
from typing import Any

import pytest
from pytest_bdd import given, parsers, then

from machincast import plugins
from machincast.i18n import _
from machincast.plugins.points import CORE, FAILED, Points

FAILURE = "panne du plugin"
LEAVES = (str, int, float, bool, datetime, timedelta, type(None))
"""Ce que personne ne peut changer."""


def core_points(prefix: str) -> list[str]:
	"""Les points du cœur qui commencent ainsi : « player. », « indexer. »…"""
	found = []
	for point in CORE:
		if point.startswith(prefix):
			found.append(point)
	return found


def mutable(value: object, where: str) -> list[str]:
	"""Où se trouvent, dans ce qu'un plugin a reçu, les valeurs qu'il pourrait changer ; aucune dans une photographie."""
	if isinstance(value, LEAVES):
		return []
	inside: Mapping[Any, object] = {}
	if isinstance(value, MappingProxyType):
		inside = value
	if isinstance(value, tuple):
		inside = dict(enumerate(value))
	if (dataclasses.is_dataclass(value)) and (type(value).__dataclass_params__.frozen):
		inside = vars(value)
	found = []
	if (inside == {}) and (value != ()) and (not isinstance(value, MappingProxyType)):
		found.append(f"{where} : {type(value).__name__}")
	for name, item in inside.items():
		found.extend(mutable(item, f"{where}.{name}"))
	return found


class Recorder:
	"""Ce qu'un plugin a reçu, dans l'ordre : le point et ses données."""

	def __init__(self) -> None:
		self.received: list[tuple[str, Mapping[str, Any]]] = []
		self._lock = threading.Lock()

	def subscribe(self, points: Points, plugin: str, names: Iterable[str]) -> None:
		for point in names:
			points.subscribe(plugin, point, self.receiver(point))

	def receiver(self, point: str) -> Callable[[Mapping[str, Any]], None]:
		def receive(data: Mapping[str, Any]) -> None:
			with self._lock:
				self.received.append((point, data))

		return receive

	def of(self, point: str) -> list[Mapping[str, Any]]:
		found = []
		for received_point, data in self.received:
			if received_point == point:
				found.append(data)
		return found


def subscribe_failing(points: Points, plugin: str, names: Iterable[str]) -> None:
	"""Un plugin qui échoue à chacun de ces points."""

	def fail(data: Mapping[str, Any]) -> None:
		raise RuntimeError(FAILURE)

	for point in names:
		points.subscribe(plugin, point, fail)


@pytest.fixture
def recorder() -> Recorder:
	return Recorder()


@given(parsers.parse("le plugin « {name} » qui répond « {value} » au point « {point} »"))
def chatty(name: str, value: str, point: str) -> None:
	plugins.active().points.subscribe(name, point, lambda _data: value)


@then(parsers.parse("le journal dit « {message} »"))
def journal_says(caplog: pytest.LogCaptureFixture, message: str) -> None:
	messages = [record.getMessage() for record in caplog.records]
	assert message in messages, messages


@then(parsers.parse("le journal du binaire dit que le plugin « {name} » a échoué au point « {point} »"))
def failure_logged(caplog: pytest.LogCaptureFixture, name: str, point: str) -> None:
	expected = _(FAILED).format(plugin=name, point=point, error=FAILURE)
	messages = []
	for record in caplog.records:
		if record.levelno == logging.ERROR:
			messages.append(record.getMessage())
	assert expected in messages, messages

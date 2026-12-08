"""Étapes du premier jour de la semaine (https://github.com/dascritch/machincast/issues/762)."""

import argparse
import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.cli import launch
from machincast.configuration import Configuration
from machincast.shared import week
from tests.database_fixtures import sample_configuration_path

scenarios("week.feature")

DAYS = ("lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche")
"""Les jours, dans la numérotation de datetime.weekday()."""


@dataclass
class Context:
	first: int | None = None
	day_start: int | None = None
	configuration_file: Path | None = None


@pytest.fixture
def context() -> Iterator[Context]:
	"""Le premier jour de la semaine est un réglage du binaire : chaque scénario le rend au lundi des autres."""
	yield Context()
	week.configure(week.MONDAY)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("une configuration où la clé « grid.{key} » vaut « {value} »"))
def configured(context: Context, tmp_path: Path, key: str, value: str) -> None:
	"""grid.first_day, un texte, ou grid.day_start, un nombre (https://github.com/dascritch/machincast/issues/787)."""
	written = f'"{value}"'
	if value.isdigit():
		written = value
	path = tmp_path / "machincast.toml"
	path.write_text(
		sample_configuration_path().read_text(encoding="utf-8") + f"\n[grid]\n{key} = {written}\n",
		encoding="utf-8",
	)
	context.configuration_file = path


# ─── Quand ─────────────────────────────────────────────────


@when(
	parsers.parse("la locale LC_TIME est « {locale} », et « locale -k first_weekday week-1stday » répond « {answer} »")
)
def from_locale(context: Context, locale: str, answer: str) -> None:
	context.first = week.first_from_locale(locale, answer.replace(", ", "\n"))


@when(parsers.parse("le premier jour de la semaine est réglé sur « {setting} »"))
def configures(setting: str) -> None:
	week.configure(setting)


@when("un binaire démarre avec cette configuration")
def binary_starts(context: Context) -> None:
	assert context.configuration_file is not None

	def action(_configuration: Configuration, _options: argparse.Namespace) -> int:
		context.first = week.first()
		context.day_start = week.day_start()
		return 0

	assert launch("Machin_essai", "essai", ["--config", str(context.configuration_file)], action) == 0


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("la semaine commence le {day}"))
def starts(context: Context, day: str) -> None:
	assert context.first is not None
	assert DAYS[context.first] == day


@then(parsers.parse("la semaine de ce binaire commence le {day}"))
def binary_week(context: Context, day: str) -> None:
	assert context.first is not None
	assert DAYS[context.first] == day


@then(parsers.parse("un jour du calendrier de ce binaire commence à {hour:d} h"))
def binary_day_start(context: Context, hour: int) -> None:
	assert context.day_start == hour


@then(parsers.re(r"la semaine du jeudi (?P<day>[\d-]+) va du (?P<first>\w+ [\d-]+) au (?P<last>\w+ [\d-]+)$"))
def bounds(day: str, first: str, last: str) -> None:
	found = []
	for value in (week.start(date.fromisoformat(day)), week.last(date.fromisoformat(day))):
		found.append(f"{DAYS[value.weekday()]} {value.isoformat()}")
	assert found == [first, last]


@then(parsers.parse("ses jours se lisent dans l'ordre « {order} »"))
def order(order: str) -> None:
	names = []
	for day in week.ordered_days():
		names.append(DAYS[day][:3])
	assert " ".join(names) == re.sub(r"\s+", " ", order.strip())

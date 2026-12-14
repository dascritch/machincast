"""Scénarios de la semaine type exportée en grille horaire (https://github.com/dascritch/machincast/issues/856).

Sans base de données : des sessions exportées, que hour_grid.typical_week dessine.
"""

import re
from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.webserver import hour_grid
from machincast.webserver.hour_grid import Exported

scenarios("hour_grid_alternation.feature")

PARIS = ZoneInfo("Europe/Paris")
TUESDAY = 1
CYCLES = {
	"une fois toutes les 4 semaines": 4,
	"une fois toutes les 3 semaines": 3,
	"une fois toutes les 2 semaines": 2,
	"aucun cycle": None,
}


class Export:
	def __init__(self) -> None:
		self.first = date(2026, 11, 30)
		self.sessions: list[Exported] = []

	def page(self) -> str:
		found = hour_grid.typical_week(self.sessions, self.first, "Semaine type", day_start=0)
		return found[0][1]


@pytest.fixture
def export() -> Export:
	return Export()


@given(parsers.parse("la semaine type exportée, du lundi « {first} »"))
def typical_week_from(export: Export, first: str) -> None:
	export.first = date.fromisoformat(first)


@when(
	parsers.parse("« {name} » est exportée le mardi de {start} à {end}, avec {cycle}"),
)
def exported(export: Export, name: str, start: str, end: str, cycle: str) -> None:
	day = date.fromordinal(export.first.toordinal() + TUESDAY)
	begin = datetime.fromisoformat(f"{day.isoformat()}T{start}:00").replace(tzinfo=PARIS)
	finish = datetime.fromisoformat(f"{day.isoformat()}T{end}:00").replace(tzinfo=PARIS)
	export.sessions.append(
		Exported(
			event=len(export.sessions) + 1,
			name=name,
			priority="show",
			start=begin,
			end=finish,
			every_weeks=CYCLES[cycle],
		)
	)


@then(parsers.parse("le bloc de « {name} » commence à {left} de la grille et occupe {width}"))
def block_place(export: Export, name: str, left: str, width: str) -> None:
	for block in re.finditer(
		r'<svg class="bloc [^"]*" x="([\d.]+)%" y="[^"]*" width="([\d.]+)%"[^>]*>.*?</svg>', export.page(), re.DOTALL
	):
		if f'<span class="summary p-name">{name}</span>' in block.group(0):
			assert (block.group(1), block.group(2)) == (left.replace(",", "."), width), block.group(0)[:200]
			return
	raise AssertionError(name)


@then(parsers.parse("la police des blocs est de « {screen} » à l'écran et de « {printed} » à l'impression"))
def fonts(screen: str, printed: str) -> None:
	css = hour_grid.stylesheet()
	assert f"font-size: {screen};" in css.split("@media print")[0]
	assert re.search(r"@media print \{.*\.bloc \.vevent \{ font-size: " + re.escape(printed) + ";", css, re.DOTALL), (
		css[-900:]
	)

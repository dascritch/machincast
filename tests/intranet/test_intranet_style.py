"""Scénarios du style des pages de l'intranet (https://github.com/dascritch/machincast/issues/727)."""

import re

from pytest_bdd import parsers, scenarios, then

from machincast.webserver import hour_grid

scenarios("intranet_style.feature")


@then(parsers.parse("la feuille de style d'un document autonome contient « {text} »"))
def document_has(text: str) -> None:
	assert text in hour_grid.stylesheet()


@then(parsers.parse("la feuille de style d'un document autonome ne contient pas « {text} »"))
def document_lacks(text: str) -> None:
	assert text not in hour_grid.stylesheet()


@then("la feuille de style d'un document autonome ne charge aucun fichier")
def document_alone() -> None:
	assert re.findall(r"@import|url\(", hour_grid.stylesheet()) == []

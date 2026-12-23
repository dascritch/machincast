"""Scénarios du style des pages de l'intranet, celui de Pure aux couleurs de Breeze
(https://github.com/dascritch/machincast/issues/727)."""

import hashlib
import re
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.interface.broadcast_status import contrast
from machincast.webserver import hour_grid
from tests.intranet.test_intranet_api import (
	STATIC,
	Api,
	_page,
	application,
	ask_with,
	ask_without,
	pending_session,
	status,
	valid_session,
)

scenarios("intranet_style.feature")

given(parsers.parse("l'API de l'intranet sur la base de test, à « {moment} »"), target_fixture="api")(application)
given(parsers.parse("une session valide de « {name} », de jeton « {value} »"), target_fixture="token")(valid_session)
given(parsers.parse("une session à valider de « {name} », de jeton « {value} »"))(pending_session)
when(parsers.parse("je demande à l'API « {request} », sans jeton"))(ask_without)
when(parsers.parse("je demande à l'API « {request} », avec le jeton « {value} »"))(ask_with)
then(parsers.re(r"l'API répond (?P<status>\d+)$"))(status)

TEMPLATES = STATIC.parent / "templates"
PUBLISHED = {
	"pure-min.css": "09e55dd770f449aabdb59ac23f60d0c04f3f5bc755a2117bcedfac5625e53a91",
	"PURE-LICENSE.txt": "66fe80191874ef13229c0f0f87d28ac25f0942b32c002a1fe49d9cd331e6b3dc",
}
"""L'empreinte SHA-256 des fichiers du paquet npm « purecss », version 3.1.0 : build/pure-min.css et LICENSE."""
READABLE = 4.5
"""Le contraste minimal d'un texte courant, au niveau AA du WCAG 2."""
VARIABLE = re.compile(r"--(?P<name>[a-z-]+): (?P<colour>#[0-9a-f]{6});")
DARK = "@media (prefers-color-scheme: dark)"


@pytest.fixture
def socket_path(tmp_path: Path) -> Path:
	directory = tmp_path / "lecture"
	directory.mkdir(mode=0o700)
	return directory / "lecture.sock"


def _sheet() -> str:
	return (STATIC / "intranet.css").read_text(encoding="utf-8")


def _colours(text: str) -> dict[str, str]:
	"""Les couleurs du premier bloc « :root » du texte."""
	return dict(VARIABLE.findall(text.split(":root {", 1)[1].split("}", 1)[0]))


def _palette(theme: str) -> dict[str, str]:
	"""Les couleurs du thème : le sombre reprend au clair celles qu'il ne change pas."""
	light, dark = _sheet().split(DARK, 1)
	palette = _colours(light)
	if theme == "sombre":
		palette |= _colours(dark)
	return palette


@then("la page charge la feuille de style de l'intranet")
def loads_sheet(api: Api) -> None:
	assert '<link rel="stylesheet" href="/static/intranet.css">' in _page(api)


@then(parsers.re(r"« (?P<name>[^»]+) » est (?:celui de Pure 3\.1\.0|la licence de Pure), sans aucune modification"))
def as_published(name: str) -> None:
	assert hashlib.sha256((STATIC / name).read_bytes()).hexdigest() == PUBLISHED[name]


@then(
	parsers.parse(
		"la feuille de style de l'intranet charge « {name} » dans une couche à part, avant ses propres règles"
	)
)
def layered(name: str) -> None:
	rules = re.sub(r"/\*.*?\*/", "", _sheet(), flags=re.DOTALL).strip()
	assert rules.startswith(f'@import url("{name}") layer(pure);'), rules[:80]


@then(parsers.parse("en thème {theme}, l'intranet écrit lisiblement :"))
def readable(theme: str, datatable: list[list[str]]) -> None:
	palette = _palette(theme)
	faint = []
	for text, backgrounds in datatable[1:]:
		for background in backgrounds.split(", "):
			ratio = contrast(palette[text], palette[background])
			if ratio < READABLE:
				faint.append(f"{text} sur {background} : {ratio:.2f}")
	assert faint == []


def _tags(name: str, marker: str) -> list[str]:
	"""Les balises ouvrantes de ce nom dans les gabarits de l'intranet, celles dont l'élément contient marker."""
	found = []
	for path in sorted(TEMPLATES.glob("*.jinja")):
		for element in re.findall(rf"<{name}\b.*?</{name}>", path.read_text(encoding="utf-8"), re.DOTALL):
			if marker in element:
				found.append(f"{path.name} : {element.split('>', 1)[0]}>")
	return found


def _without(tags: list[str], css_class: str) -> list[str]:
	return [tag for tag in tags if re.search(rf'class="(?:[^"]* )?{css_class}[" ]', tag) is None]


@then(parsers.parse("dans les gabarits de l'intranet, chaque bouton a la classe « {css_class} »"))
def styled_buttons(css_class: str) -> None:
	buttons = _tags("button", "")
	assert buttons != []
	assert _without(buttons, css_class) == []


@then(parsers.parse("dans les gabarits de l'intranet, chaque formulaire à remplir a la classe « {css_class} »"))
def styled_forms(css_class: str) -> None:
	forms = _tags("form", "<input")
	assert forms != []
	assert _without(forms, css_class) == []


@then(parsers.parse("la feuille de style d'un document autonome contient « {text} »"))
def document_has(text: str) -> None:
	assert text in hour_grid.stylesheet()


@then(parsers.parse("la feuille de style d'un document autonome ne contient pas « {text} »"))
def document_lacks(text: str) -> None:
	assert text not in hour_grid.stylesheet()


@then("la feuille de style d'un document autonome ne charge aucun fichier")
def document_alone() -> None:
	assert re.findall(r"@import|url\(", hour_grid.stylesheet()) == []

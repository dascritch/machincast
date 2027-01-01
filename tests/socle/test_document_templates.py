"""Scénarios des gabarits Jinja2 des documents HTML de MachinCast (https://github.com/dascritch/machincast/issues/736)."""

import ast
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pytest_bdd import parsers, scenarios, then, when

from machincast import catalog, templating
from machincast.configuration import Metadata
from machincast.player.outputs import Line, public_page
from machincast.webserver import rendering

scenarios("document_templates.feature")

ROOT = Path(__file__).resolve().parents[2]
ELEMENTS = (
	"!DOCTYPE|a|b|body|br|button|defs|div|footer|foreignObject|g|h[1-6]|head|html|i|img|li|line|link|meta|ol|p|path"
	"|pattern|rect|script|section|span|style|svg|table|tbody|td|text|th|thead|time|title|tr|ul"
)
TAG = re.compile(rf"</?(?:{ELEMENTS})(?:[\s/>]|$)")
"""Une balise HTML, ouvrante, fermante ou de déclaration, d'un élément que MachinCast écrit ; pas un champ d'un message,
« {"button": <identifier>} »."""


def _names(text: str) -> list[str]:
	names = []
	for name in text.split(", "):
		names.append(name.strip("« »"))
	return names


@then(parsers.re(r"les gabarits des documents sont (?P<names>« .+)$"))
def document_templates(names: str) -> None:
	found = []
	for template in sorted(templating.DOCUMENTS.environment().list_templates()):
		if template.endswith(".html.jinja"):
			found.append(template.removesuffix(".html.jinja"))
	assert found == _names(names)


@then(parsers.re(r"chaque gabarit de document, sauf (?P<excluded>« .+ »), étend « (?P<base>[^»]+) »$"))
def extends(excluded: str, base: str) -> None:
	directory = ROOT / "src" / "machincast" / templating.DIRECTORY
	skipped = _names(excluded.replace(" et ", ", "))
	for path in sorted(directory.glob("*.html.jinja")):
		if path.name.removesuffix(".html.jinja") not in skipped:
			assert f'{{% extends "{base}" %}}' in path.read_text(encoding="utf-8"), path.name


def _docstrings(tree: ast.AST) -> set[int]:
	"""Les identifiants des constantes qui sont des docstrings : celle du module, d'une classe ou d'une fonction, et
	celles qui suivent une affectation."""
	found = set()
	for node in ast.walk(tree):
		body = getattr(node, "body", None)
		if isinstance(body, list):
			for statement in body:
				if (isinstance(statement, ast.Expr)) and (isinstance(statement.value, ast.Constant)):
					found.add(id(statement.value))
	return found


def _tags(node: ast.Constant) -> list[str]:
	"""La chaîne constante, si elle a une balise HTML."""
	if (not isinstance(node.value, str)) or (TAG.search(node.value) is None):
		return []
	return [f"ligne {node.lineno} : {node.value[:80]}"]


@then(parsers.parse("le module « {module} » n'a aucune balise HTML dans ses chaînes, hors de ses docstrings"))
def without_html(module: str) -> None:
	tree = ast.parse((ROOT / module).read_text(encoding="utf-8"))
	docstrings = _docstrings(tree)
	found = []
	for node in ast.walk(tree):
		if (isinstance(node, ast.Constant)) and (id(node) not in docstrings):
			found += _tags(node)
	assert found == [], "\n".join(found)


@pytest.fixture
def document() -> dict[str, str]:
	return {}


@when(parsers.parse("le gabarit de document « {template} » est rendu avec un sonore « {artist} »"))
def rendered(document: dict[str, str], template: str, artist: str) -> None:
	instant = datetime(2026, 12, 7, 10, 0, tzinfo=UTC)
	line = Line(
		start=instant,
		end=None,
		duration=None,
		without_incident=None,
		artist=artist,
		title="Titre",
		location=None,
		event=None,
		public_names=(None, None, None, None),
		sequence=None,
		bank=None,
		hidings=(None, None, None, None),
	)
	assert template == "public_page.html.jinja"
	document["text"] = public_page([line], Metadata(hide=False, public_text="Radio"), instant)


@then(parsers.parse("le document contient « {text} »"))
def contains(document: dict[str, str], text: str) -> None:
	assert text in document["text"], document["text"]


@then(parsers.parse("le document commence par « {text} »"))
def starts(document: dict[str, str], text: str) -> None:
	assert document["text"].startswith(text), document["text"][:200]


@then(parsers.parse("le catalogue relève « {message} » dans « {path} »"))
def extracted(message: str, path: str) -> None:
	found = catalog.extract()
	assert path in found[message].references, found[message].references


@then(parsers.re(r"les gabarits de l'intranet comprennent (?P<names>« .+)$"))
def intranet_templates(names: str) -> None:
	found = rendering.environment().list_templates()
	for name in _names(names.replace(" et ", ", ")):
		assert name in found, name

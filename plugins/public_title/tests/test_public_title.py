"""Scénarios du plugin virtuel « public_title » (https://github.com/dascritch/machincast/issues/374).

Les étapes de la fenêtre, de ses fiches et des éléments en base sont dans tests/interface_steps.py.
"""

from pathlib import Path
from typing import Any

import pytest
from PySide6.QtCore import QCoreApplication, QEvent
from PySide6.QtWidgets import QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from tests.interface_steps import Connection, Context, open_bank_card, opened_card, window

from machincast.interface.plugins_page import Offered, PluginWindow
from machincast.interface.public_title import Help, Preview, SoundsFormat
from machincast.plugins.manifest import read
from machincast.shared import parameters, queries

PLUGIN = Path(__file__).resolve().parents[1]

scenarios(str(PLUGIN / "tests" / "features" / "public_title.feature"))


@given(parsers.parse("le plugin « {name} » n'est pas activé"))
def not_enabled(interface: Context, name: str) -> None:
	assert name == "public_title"
	interface.public_title_plugin = False


def _row_shown(interface: Context, field: str) -> bool:
	"""La ligne du formulaire du champ est affichée, que son encart soit déplié ou non."""
	ui = opened_card(interface).ui
	form = ui.broadcast_form if hasattr(ui, "broadcast_form") else ui.form  # type: ignore[attr-defined]
	return form.isRowVisible(getattr(ui, field))  # type: ignore[no-any-return]


def _offered(interface: Context) -> tuple[bool, bool]:
	return (_row_shown(interface, "hiding"), _row_shown(interface, "public_name"))


@then("la fiche n'offre ni le masquage ni le nom public")
def hides_both(interface: Context) -> None:
	assert _offered(interface) == (False, False)


@then("la fiche offre le masquage et le nom public")
def offers_both(interface: Context) -> None:
	assert _offered(interface) == (True, True)


@then("la fiche n'offre pas le masquage")
def hides_hiding(interface: Context) -> None:
	assert not _row_shown(interface, "hiding")


@then(parsers.parse("le manifest du plugin « {name} » est virtuel"))
def virtual(name: str) -> None:
	manifest = read(PLUGIN)
	assert (manifest.name, manifest.virtual) == (name, True)


@then("la fiche offre le masquage")
def offers_hiding(interface: Context) -> None:
	assert _row_shown(interface, "hiding")


# ─── Le format (https://github.com/dascritch/machincast/issues/170) ───

HIDING_RANKS = {"hérité": 0, "masqué": 1, "affiché": 2}
"""Le rang de chaque choix du masquage, le même sur les trois fiches."""


def _ui(interface: Context) -> Any:
	return opened_card(interface).ui  # type: ignore[attr-defined]


def _preview(interface: Context) -> str:
	preview = opened_card(interface).findChild(Preview)
	assert preview is not None
	return preview.text()


def _help(interface: Context) -> Help:
	(opened,) = window(interface).findChildren(Help)
	return opened


def _examples(help_window: Help) -> list[list[str]]:
	"""Les lignes de l'aide : le format, et ce que lisent les auditeurs."""
	grid = help_window.examples
	return [
		[grid.itemAtPosition(row, column).widget().text() for column in (0, 1)]  # type: ignore[union-attr]
		for row in range(grid.rowCount())
	]


when(parsers.parse("j'ouvre, pour le nom public, la fiche de la banque « {name} »"))(open_bank_card)


@when(parsers.parse("j'ouvre, pour le nom public, la fiche d'{kind}"))
def open_new(interface: Context, kind: str) -> None:
	window(interface)._open_card({"une nouvelle séquence": "sequence", "un nouvel événement": "event"}[kind], None)


@when(parsers.re(r"je saisis le nom public « (?P<name>[^»]+) », avec « (?P<hiding>hérité|masqué|affiché) »"))
def enter(interface: Context, name: str, hiding: str) -> None:
	_ui(interface).public_name.setText(name)
	_ui(interface).hiding.setCurrentIndex(HIDING_RANKS[hiding])


@then(parsers.re(r"l'aperçu du nom public est « (?P<text>.+) »$"))
def previewed(interface: Context, text: str) -> None:
	assert _preview(interface) == text


@then(parsers.parse("le nom public de la banque « {name} » en base est « {text} »"))
def stored(empty_database: Connection, name: str, text: str) -> None:
	found = empty_database.execute("SELECT public_name FROM banks WHERE internal_name = %s", (name,)).fetchone()
	assert found == (text,)


@when("je clique sur l'icône d'aide du nom public")
def click_help(interface: Context) -> None:
	(action,) = _ui(interface).public_name.actions()
	assert not action.icon().isNull()
	action.trigger()


@then(parsers.parse("l'aide du nom public cite « {artist} » et « {title} »"))
def explained(interface: Context, artist: str, title: str) -> None:
	explanation = _help(interface).explanation.text()
	assert (artist in explanation) and (title in explanation)


@then("l'aide du nom public donne les exemples :")
def examples_given(interface: Context, datatable: list[list[str]]) -> None:
	assert _examples(_help(interface)) == datatable[1:]


@when(parsers.parse("je clique sur « Utiliser » pour « {example} »"))
def use(interface: Context, example: str) -> None:
	opened = _help(interface)
	row = [line[0] for line in _examples(opened)].index(example)
	button = opened.examples.itemAtPosition(row, 2).widget()  # type: ignore[union-attr]
	assert isinstance(button, QPushButton)
	button.click()


@then(parsers.parse("le nom public de la fiche est « {text} »"))
def entered(interface: Context, text: str) -> None:
	assert _ui(interface).public_name.text() == text


@when("je ferme l'onglet de la fiche")
def close_card(interface: Context) -> None:
	tabs = window(interface).ui.tabs
	tabs.tabCloseRequested.emit(tabs.currentIndex())
	QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)


@when("je ferme la fenêtre du plugin")
def close_plugin_window(interface: Context) -> None:
	_plugin_window(interface).close()


@then("l'aide du nom public est fermée")
def help_closed(interface: Context) -> None:
	assert not any(opened.isVisible() for opened in window(interface).findChildren(Help))


@then("la fiche n'a pas d'aperçu du nom public")
def without_preview(interface: Context) -> None:
	assert not _ui(interface).form.isRowVisible(opened_card(interface).findChild(Preview))


# ─── Le format général (https://github.com/dascritch/machincast/issues/170) ───


def _plugin_window(interface: Context) -> PluginWindow:
	"""La dernière fenêtre de plugin ouverte."""
	return window(interface).findChildren(PluginWindow)[-1]


def _format(interface: Context) -> SoundsFormat:
	found = _plugin_window(interface).findChild(SoundsFormat)
	assert found is not None
	return found


@given(parsers.re(r"le format des sonores « (?P<text>[^»]*?) ?» en base"))
def stored_format(empty_database: Connection, text: str) -> None:
	parameters.write(empty_database, queries.SOUNDS_FORMAT_PARAMETER, {"format": text}, {}, None)
	empty_database.commit()


@when(parsers.parse("j'ouvre la fenêtre du plugin « {name} »"))
def open_plugin_window(interface: Context, monkeypatch: pytest.MonkeyPatch, name: str) -> None:
	"""Comme le menu « Plugins », sans bloquer le scénario."""
	monkeypatch.setattr(PluginWindow, "exec", PluginWindow.show)
	window(interface).open_plugin(Offered(name, name, "1.0", "", ()))


@when(parsers.re(r"je saisis le format des sonores « (?P<text>[^»]*?) ?»$"))
def enter_format(interface: Context, text: str) -> None:
	_format(interface).field.setText(text)


@when("je clique sur « Enregistrer » dans la fenêtre du plugin")
def save_format(interface: Context) -> None:
	_format(interface).save_button.click()


@when("je clique sur l'icône d'aide du format des sonores")
def click_format_help(interface: Context) -> None:
	(action,) = _format(interface).field.actions()
	action.trigger()


@then(parsers.re(r"le format des sonores est « (?P<text>[^»]*?) ?», d'aperçu « (?P<preview>.+) »$"))
def format_shown(interface: Context, text: str, preview: str) -> None:
	shown = _format(interface)
	assert (shown.field.text(), shown.preview.text()) == (text, preview)


@then("« Enregistrer » est grisé dans la fenêtre du plugin")
def nothing_to_save(interface: Context) -> None:
	assert not _format(interface).save_button.isEnabled()


@then("la fenêtre du plugin est fermée")
def plugin_window_closed(interface: Context) -> None:
	assert not _plugin_window(interface).isVisible()


@then(parsers.re(r"la fenêtre du plugin est ouverte, et dit « (?P<text>.+) »$"))
def refused(interface: Context, text: str) -> None:
	assert (_plugin_window(interface).isVisible(), _format(interface).message.text()) == (True, text)


@then(parsers.re(r"le format des sonores en base est « (?P<text>[^»]*?) ?»$"))
def format_in_database(empty_database: Connection, text: str) -> None:
	assert queries.sounds_format(empty_database) == text


@then("la fenêtre du plugin n'a pas de format des sonores")
def without_format(interface: Context) -> None:
	assert _plugin_window(interface).findChild(SoundsFormat) is None

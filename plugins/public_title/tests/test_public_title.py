"""Scénarios du plugin virtuel « public_title » (https://github.com/dascritch/machincast/issues/374).

Les étapes de la fenêtre, de ses fiches et des éléments en base sont dans tests/interface_steps.py.
"""

from pathlib import Path

from pytest_bdd import given, parsers, scenarios, then
from tests.interface_steps import Context, opened_card

from machincast.plugins.manifest import read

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

"""Étapes des captures d'écran du guide utilisateur (https://github.com/dascritch/machincast/issues/128), dans chaque
langue du guide (https://github.com/dascritch/machincast/issues/766)."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import psycopg
import pytest
from PySide6.QtCore import QRect
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QCheckBox, QGroupBox, QLineEdit, QWidget
from pytest_bdd import parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import sections
from machincast.interface.plugin_presentation import HEIGHT
from tests import plugin_screenshots, screenshots

scenarios("screenshots.feature")

ROOT = Path(__file__).resolve().parents[2]
IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)\)")
MINIMAL_COLOURS = 20
"""Couleurs distinctes, au moins, d'une capture qui montre un écran, sur un échantillon de ses pixels."""

MINIMAL_PLUGIN_COLOURS = 8
"""De même pour la capture d'un plugin, bien plus petite."""

Connection = psycopg.Connection[tuple[object, ...]]


def produced_list() -> set[str]:
	produced_list = set()
	for name in screenshots.SCREENSHOTS:
		produced_list.add(f"{name}.png")
	return produced_list


def cited_list(language: str) -> dict[Path, Path]:
	"""Chaque image citée par le guide utilisateur de cette langue, et la page qui la cite."""
	cited_list = {}
	for page in sorted((ROOT / "doc" / language / "utilisateur").rglob("*.md")):
		for path in IMAGE.findall(page.read_text(encoding="utf-8")):
			cited_list[(page.parent / path).resolve()] = page
	return cited_list


def images(directory: Path) -> set[str]:
	"""Les fichiers du répertoire, et de ses sous-répertoires, par leur chemin relatif : « aide/antenne.png »."""
	image_set = set()
	for image in directory.rglob("*"):
		if image.is_file():
			image_set.add(image.relative_to(directory).as_posix())
	return image_set


@pytest.fixture
def products() -> dict[str, Path]:
	return {}


# ─── Quand ─────────────────────────────────────────────────


@when("je produis les captures dans un répertoire temporaire")
def produce(empty_database: Connection, tmp_path: Path, products: dict[str, Path]) -> None:
	"""Comme Machin dev-screenshots : un processus par langue, sur la base de test, que empty_database a migrée ; la
	démonstration la remplit à sa place."""
	environment = dict(os.environ)
	environment.pop(screenshots.LANGUAGE_VARIABLE, None)
	completed = subprocess.run(
		[sys.executable, "-m", "tests.screenshots", str(tmp_path / "captures")],
		cwd=ROOT,
		env=environment,
		capture_output=True,
		text=True,
		check=False,
	)
	assert completed.returncode == 0, completed.stderr[-3000:]
	for language in screenshots.GUIDE_LANGUAGES:
		for name in screenshots.SCREENSHOTS:
			products[f"{language}/{name}"] = tmp_path / "captures" / language / f"{name}.png"


@when(
	parsers.parse("une image annote un bloc « {title} », contre le bord gauche de sa fenêtre"),
	target_fixture="annotated",
)
def annotate_section(qtbot: QtBot, title: str) -> tuple[QWidget, QGroupBox, QRect]:
	"""La fenêtre, le bloc, et la place de son numéro."""
	window = QWidget()
	qtbot.addWidget(window)
	window.resize(400, 200)
	group = QGroupBox(title, window)
	group.resize(400, 100)
	sections.make_section(group)
	window.show()
	return window, group, screenshots._mark(group, window)


@when("une image annote un champ et une case à cocher", target_fixture="fields")
def annotate_fields(qtbot: QtBot) -> dict[str, tuple[QRect, QRect]]:
	"""La place de chacun dans la fenêtre, et celle de son numéro."""
	window = QWidget()
	qtbot.addWidget(window)
	places = {}
	for widget in (QLineEdit(window), QCheckBox("Ne pas répéter", window)):
		widget.move(120, 60)
		widget.adjustSize()
		places[type(widget).__name__] = (widget.geometry(), screenshots._mark(widget, window))
	return places


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("chaque capture de Machin dev-screenshots est une image de doc/{language}/captures"))
def presented_screenshot(language: str) -> None:
	missing_list = sorted(produced_list() - images(screenshots.guide_screenshots(language)))
	assert not missing_list, f"lancer bin/Machin dev-screenshots : {missing_list}"


@then(parsers.parse("chaque image de doc/{language}/captures est une capture de Machin dev-screenshots"))
def produced_image(language: str) -> None:
	orphaned = sorted(images(screenshots.guide_screenshots(language)) - produced_list())
	assert not orphaned, orphaned


@then(parsers.parse("chaque capture de Machin dev-screenshots est citée par le guide utilisateur de doc/{language}"))
def cited_screenshot(language: str) -> None:
	cited = cited_list(language)
	name_list = []
	for name in produced_list():
		if (screenshots.guide_screenshots(language) / name).resolve() not in cited:
			name_list.append(name)
	absent_list = sorted(name_list)
	assert not absent_list, absent_list


@then(parsers.parse("chaque image citée par le guide utilisateur de doc/{language} est dans doc/{language2}/captures"))
def cited_in_screenshots(language: str, language2: str) -> None:
	assert language == language2
	image_list = []
	for image, page in cited_list(language).items():
		if not image.is_relative_to(screenshots.guide_screenshots(language)):
			image_list.append(f"{page.name} : {image}")
	elsewhere = sorted(image_list)
	assert not elsewhere, elsewhere


@then("chaque sous-répertoire de langue contient une image PNG par capture, et rien d'autre")
def a_by_screenshot(tmp_path: Path) -> None:
	for language in screenshots.GUIDE_LANGUAGES:
		assert images(tmp_path / "captures" / language) == produced_list()


@then(parsers.parse("la capture « {name} » fait {width:d} × {height:d} pixels dans chaque langue"))
def size(products: dict[str, Path], name: str, width: int, height: int) -> None:
	for language in screenshots.GUIDE_LANGUAGES:
		image = QImage(str(products[f"{language}/{name}"]))
		assert (image.width(), image.height()) == (width, height), language


@then(parsers.parse("la capture « {name} » en anglais n'est pas celle en français"))
def translated(products: dict[str, Path], name: str) -> None:
	assert products[f"en/{name}"].read_bytes() != products[f"fr/{name}"].read_bytes()


@when("une capture attend un écran qui ne se remplit jamais", target_fixture="expired")
def never_filled(qapp: QApplication) -> pytest.ExceptionInfo[TimeoutError]:
	with pytest.raises(TimeoutError) as expired:
		screenshots.wait(lambda: False, 0.05)
	return expired


@then(parsers.parse("l'attente échoue en disant « {message} »"))
def expired_wait(expired: pytest.ExceptionInfo[TimeoutError], message: str) -> None:
	assert message in str(expired.value)


@then("chaque texte de la démonstration a sa traduction anglaise")
def every_text() -> None:
	assert sorted(screenshots.LOCALISED - set(screenshots.ENGLISH)) == []
	assert sorted(set(screenshots.ENGLISH) - screenshots.LOCALISED) == []


@then(
	parsers.parse(
		"la démonstration en anglais n'a aucun nom de sonore, de banque ni d'événement de la démonstration en "
		"français, sauf « {kept} »"
	)
)
def english_names(kept: str) -> None:
	french = set(screenshots.EVENTS.values())
	for sound in screenshots.SOUNDS.values():
		french.add(sound.title)
		if sound.artist is not None:
			french.add(sound.artist)
	for bank in screenshots.BANKS.values():
		french.add(bank[0])
	shared = set()
	for name in french:
		if screenshots.local(name, "en") in french:
			shared.add(name)
	assert shared == {kept}


@then("aucune capture n'est d'une couleur unie")
def not_united(products: dict[str, Path]) -> None:
	for name, path in products.items():
		image = QImage(str(path))
		colours = set()
		for x in range(0, image.width(), 7):
			for y in range(0, image.height(), 7):
				colours.add(image.pixel(x, y))
		assert len(colours) >= MINIMAL_COLOURS, f"{name} : {len(colours)} couleurs"


@then("le numéro est juste après le titre du bloc, à sa hauteur")
def after_title(annotated: tuple[QWidget, QGroupBox, QRect]) -> None:
	_window, group, disc = annotated
	end = sections.title_left(group) + sections.title_width(group)
	assert end < disc.left() <= end + sections.LINE_GAP
	assert abs(disc.center().y() - sections.title_height(group) // 2) <= 1


@then("le numéro du champ est centré sur son coin, en haut à gauche")
def on_corner(fields: dict[str, tuple[QRect, QRect]]) -> None:
	field, disc = fields["QLineEdit"]
	assert (disc.center() - field.topLeft()).manhattanLength() <= 2


@then("le numéro de la case à cocher est à sa gauche, sans la couvrir")
def beside_box(fields: dict[str, tuple[QRect, QRect]]) -> None:
	box, disc = fields["QCheckBox"]
	assert disc.right() < box.left()
	assert abs(disc.center().y() - box.center().y()) <= 1


# ─── Les captures des plugins ──────────────────────────────


def plugin_images(root: Path) -> set[str]:
	"""Les captures des plugins sous ce répertoire : « rerun/illustrations/screen-event.png »."""
	return {path.relative_to(root).as_posix() for path in root.glob("*/illustrations/*.png")}


def plugin_captures() -> set[str]:
	"""Celles que produit Machin dev-screenshots, dans chaque langue."""
	expected = set()
	for plugin, names in plugin_screenshots.CAPTURES.items():
		for name in names:
			for language in screenshots.GUIDE_LANGUAGES:
				path = plugin_screenshots.path_of(ROOT, plugin, name, language)
				expected.add(path.relative_to(ROOT).as_posix())
	return expected


@then("chaque plugin livré qui s'accroche à l'interface graphique a une capture")
def every_plugin_captured() -> None:
	hooked = set()
	for manifest in (ROOT / "plugins").glob("*/manifest.json"):
		if "Machin_interface" in json.loads(manifest.read_text(encoding="utf-8"))["binaries"]:
			hooked.add(manifest.parent.name)
	assert hooked == set(plugin_screenshots.CAPTURES)


@then("les captures des plugins sont celles de Machin dev-screenshots, en français et en anglais")
def plugin_captures_present() -> None:
	assert plugin_images(ROOT / "plugins") == plugin_captures(), "lancer bin/Machin dev-screenshots"


@then("chaque capture d'un plugin a deux fois la hauteur de l'icône, et la première tient à côté d'elle")
def plugin_capture_sizes(qapp: QApplication) -> None:
	double = plugin_screenshots.RATIO * HEIGHT
	for plugin, names in plugin_screenshots.CAPTURES.items():
		assert list(names) == sorted(names), plugin
		for language in screenshots.GUIDE_LANGUAGES:
			widths = []
			for name in names:
				image = QImage(str(plugin_screenshots.path_of(ROOT / "plugins", plugin, name, language)))
				assert image.height() == double, (plugin, name)
				widths.append(image.width())
			assert widths[0] <= plugin_screenshots.RATIO * plugin_screenshots.WIDEST, plugin


@then(
	"le sous-répertoire « plugins » contient chaque capture de plugin, en français et en anglais, aucune d'une couleur "
	"unie"
)
def plugin_captures_produced(tmp_path: Path) -> None:
	produced = tmp_path / "captures" / "plugins"
	assert plugin_images(produced) == plugin_captures()
	for name in plugin_images(produced):
		image = QImage(str(produced / name))
		colours = set()
		for x in range(0, image.width(), 5):
			for y in range(0, image.height(), 5):
				colours.add(image.pixel(x, y))
		assert len(colours) >= MINIMAL_PLUGIN_COLOURS, name

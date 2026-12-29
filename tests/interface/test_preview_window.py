"""Scénarios de la fenêtre de pré-écoute et de ses paramètres fins sur les doublures de leurs ports
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import dataclass, field, replace
from datetime import timedelta
from pathlib import Path

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Audio
from machincast.interface.fine_settings_repository import StoredSettings
from machincast.interface.preview import PreviewWindow
from machincast.interface.preview_repository import StoredSource
from machincast.shared.feed_access import BASIC, Authentication
from tests.doubles.fine_settings import InMemoryFineSettings
from tests.doubles.preview import InMemoryPreview
from tests.doubles.sound_ports import in_memory_sound_ports

scenarios("preview_window.feature")

SOUNDS = {"Neige": 1, "Direct": 2}
SECOND = timedelta(seconds=1)
ACCESS = Authentication(BASIC, "studio", "", "tisane")
ADDRESS, FALLBACK_URL = "https://radio.example/flux", "https://secours.example/flux"


@dataclass
class Bench:
	"""Les doublures, et les audits demandés."""

	sources: InMemoryPreview = field(default_factory=InMemoryPreview)
	settings: InMemoryFineSettings = field(default_factory=InMemoryFineSettings)
	audits: list[int] = field(default_factory=list)


@pytest.fixture
def bench() -> Bench:
	return Bench()


@pytest.fixture
def preview(bench: Bench, qtbot: QtBot) -> PreviewWindow:
	window = PreviewWindow(
		bench.sources,
		bench.settings,
		Audio(output="dummy", device=None, preview="casque"),
		sound_ports=in_memory_sound_ports(),
	)
	window.requested_check.connect(bench.audits.append)
	qtbot.addWidget(window)
	return window


# ─── Étant donné ───────────────────────────────────────────


@given(
	parsers.parse(
		"un fichier « {title} » de {duration:d} secondes, aux fondus de {start:d} s et de {end:d} s, à pré-écouter"
	)
)
def stored_file(bench: Bench, tmp_path: Path, title: str, duration: int, start: int, end: int) -> None:
	path = tmp_path / f"{title}.flac"
	path.write_bytes(b"")
	bench.sources.sounds[SOUNDS[title]] = StoredSource(
		False, str(path), None, None, title, duration * SECOND, SECOND, SECOND, True, start * SECOND, end * SECOND, True
	)
	bench.settings.sounds[SOUNDS[title]] = StoredSettings(
		duration * SECOND, SECOND, SECOND, True, start * SECOND, end * SECOND, True, {}, [], False
	)


@given(parsers.parse("le stream « {title} » d'un feed, à pré-écouter"))
def stored_stream(bench: Bench, title: str) -> None:
	bench.sources.sounds[SOUNDS[title]] = StoredSource(
		True,
		None,
		ADDRESS,
		None,
		title,
		None,
		None,
		None,
		False,
		None,
		None,
		False,
		9 * SECOND,
		ACCESS,
		(FALLBACK_URL,),
	)


@given("la base ne répond plus à la pré-écoute")
def unreachable(bench: Bench) -> None:
	bench.sources.error = "connexion perdue"
	bench.settings.error = "connexion perdue"


@given(parsers.parse("le début joué de « {title} » saisi à la main"))
def edited_start(bench: Bench, title: str) -> None:
	known = bench.settings.sounds[SOUNDS[title]]
	bench.settings.sounds[SOUNDS[title]] = replace(known, edited_fields=["title", "detected_start"])


# ─── Quand ─────────────────────────────────────────────────


@when(parsers.parse("la fenêtre pré-écoute « {title} »"))
def previews(preview: PreviewWindow, title: str) -> None:
	preview.preview(SOUNDS[title])


@when("la base répond de nouveau à la pré-écoute")
def reachable(bench: Bench) -> None:
	bench.sources.error = ""
	bench.settings.error = ""


@when(parsers.parse("je règle le fondu de fin à {seconds:d} s, puis je quitte le tableau"))
def set_fade(preview: PreviewWindow, seconds: int) -> None:
	_start, end = preview.fine.sides
	end.put_duration(seconds)
	preview.fine.save_changes()


@when("je demande les valeurs automatiques de la lecture")
def automatic(preview: PreviewWindow) -> None:
	preview.fine.automatics[1].click()


# ─── Alors ─────────────────────────────────────────────────


@then(
	parsers.parse(
		"la fenêtre a pour titre « {title} », et sa frise un fondu de {start:d} s au début et de {end:d} s à la fin"
	)
)
def shown_file(preview: PreviewWindow, title: str, start: int, end: int) -> None:
	assert preview.windowTitle() == title
	plan = preview.timeline.plan
	assert plan is not None
	assert (plan.start_crossfade, plan.end_crossfade) == (start, end)


@then("les paramètres fins de lecture sont ouverts à la saisie")
def fine_enabled(preview: PreviewWindow) -> None:
	assert preview.fine.isEnabled()


@then("les paramètres fins de lecture sont grisés")
def fine_disabled(preview: PreviewWindow) -> None:
	assert not preview.fine.isEnabled()


@then("le lecteur reçoit l'adresse, l'authentification, la mémoire tampon et l'adresse de secours du feed")
def feed_source(preview: PreviewWindow) -> None:
	source = preview.player.source
	assert source is not None
	assert (source.addresses, source.authentication, source.buffer_target) == ((ADDRESS, FALLBACK_URL), ACCESS, 9.0)


@then(parsers.parse("la fenêtre dit « {text} »"))
def says(preview: PreviewWindow, text: str) -> None:
	assert preview.ui.message.text() == text


@then("la fenêtre ne dit plus rien")
def says_nothing(preview: PreviewWindow) -> None:
	assert preview.ui.message.text() == ""


@then(parsers.parse("seul le fondu de fin de « {title} » est enregistré, à {seconds:d} s, et saisi à la main"))
def saved(bench: Bench, title: str, seconds: int) -> None:
	found = bench.settings.sounds[SOUNDS[title]]
	assert (found.crossfade_end, found.edited_fields, found.properties) == (seconds * SECOND, ["crossfade_end"], {})


@then(parsers.parse("le début joué de « {title} » n'est plus saisi à la main, et son audit est demandé"))
def given_back(bench: Bench, title: str) -> None:
	assert (bench.settings.sounds[SOUNDS[title]].edited_fields, bench.audits) == (["title"], [SOUNDS[title]])

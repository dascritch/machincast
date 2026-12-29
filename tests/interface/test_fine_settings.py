"""Scénarios du tableau « Paramètres fins de lecture » de la pré-écoute (https://github.com/dascritch/machincast/issues/823).

Les étapes de la fenêtre et des fiches sont dans tests/interface_steps.py, celles de la pré-écoute dans
tests/preview_steps.py : ces scénarios n'ajoutent que celles du tableau et de ses curseurs.
"""

import json
import shutil
from datetime import timedelta

import psycopg
import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QPushButton
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Crossfades
from machincast.interface import preferences
from machincast.interface.fine_settings import FineSettings, Side
from machincast.interface.sound_card import SoundCard
from tests.interface_steps import NAME, Context
from tests.preview_steps import preview_window
from tests.sounds import SOUND_FILES

scenarios("fine_settings.feature")

Connection = psycopg.Connection[tuple[object, ...]]


def panel(interface: Context) -> FineSettings:
	return preview_window(interface).fine


def seconds(text: str) -> float:
	return float(text.replace(",", "."))


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » de (?P<duration>\d+) secondes, aux silences de (?P<start>[\d,]+) s au début et"
		r" (?P<end>[\d,]+) s à la fin, retirés à l'antenne, aux crossfades de (?P<cd>[\d,]+) s au début et"
		r" (?P<cf>[\d,]+) s à la fin"
	)
)
def sound(
	interface: Context,
	empty_database: Connection,
	title: str,
	duration: str,
	start: str,
	end: str,
	cd: str,
	cf: str,
) -> None:
	"""Un fichier audité, ses silences retirés à l'antenne, aux crossfades réglés."""
	copies = interface.directory / f"{title}.flac"
	shutil.copyfile(SOUND_FILES / "silences.flac", copies)
	empty_database.execute(
		"INSERT INTO sounds (type, location, title, state, duration, detected_start, detected_end, silence_detection,"
		" crossfade_start, crossfade_end, audited_at, audit_threshold)"
		" VALUES ('file', %s, %s, 'active', %s, %s, %s, true, %s, %s, now(), -40)",
		(
			str(copies),
			title,
			timedelta(seconds=int(duration)),
			timedelta(seconds=seconds(start)),
			timedelta(seconds=seconds(end)),
			timedelta(seconds=seconds(cd)),
			timedelta(seconds=seconds(cf)),
		),
	)


def side_of(interface: Context, name: str) -> Side:
	sides = panel(interface).sides
	if name == "fade-in":
		return sides[0]
	return sides[1]


@when("je déplie le tableau des paramètres fins")
def unfold(interface: Context) -> None:
	panel(interface).header.setChecked(True)


@when(parsers.re(r"je décoche le (?P<side>fade-in|fade-out) du tableau des paramètres fins"))
def untick(interface: Context, side: str) -> None:
	box = side_of(interface, side).fade
	assert box.isChecked()
	box.click()


@when(
	parsers.re(r"je règle la durée du (?P<side>fade-in|fade-out) du tableau des paramètres fins à (?P<value>[\d,]+) s")
)
def set_duration(interface: Context, side: str, value: str) -> None:
	box = side_of(interface, side)
	box.auto.setChecked(False)
	box.put_duration(seconds(value))


@when(
	parsers.re(r"je règle le point du (?P<side>fade-in|fade-out) du tableau des paramètres fins à (?P<value>[\d,]+) s")
)
def set_point(interface: Context, side: str, value: str) -> None:
	side_of(interface, side).point.setValue(seconds(value))


@when(parsers.parse("je clique sur « {text} » dans le tableau des paramètres fins"))
def click(interface: Context, text: str) -> None:
	for button in panel(interface).findChildren(QPushButton):
		if button.text() == text:
			button.click()
			return
	raise AssertionError(text)


def _duration(text: str) -> timedelta | None:
	"""« de 0,04 s », ou « non réglé »."""
	if text == "non réglé":
		return None
	return timedelta(seconds=seconds(text.removeprefix("de ").removesuffix(" s")))


@given(
	parsers.re(
		r"le crossfade de début de « (?P<title>[^»]+) » est (?P<fade>.+) en base, et son silence de début (?P<silence>.+)"
	)
)
def stored_start(empty_database: Connection, title: str, fade: str, silence: str) -> None:
	"""https://github.com/dascritch/machincast/issues/1222"""
	empty_database.execute(
		"UPDATE sounds SET crossfade_start = %s, detected_start = %s WHERE title = %s",
		(_duration(fade), _duration(silence), title),
	)


@when(parsers.parse("le crossfade de début par défaut des paramètres du service est {fade}"))
def default_fade(monkeypatch: pytest.MonkeyPatch, fade: str) -> None:
	"""La fenêtre, à son ouverture, prend ceux de sa configuration."""
	monkeypatch.setattr(preferences, "_current_list", Crossfades(start=_duration(fade)))


@when("je demande les durées par défaut du tableau des paramètres fins")
def default_durations(interface: Context) -> None:
	panel(interface).automatics[5].click()


@then(parsers.parse("le fade-in du tableau des paramètres fins est coché, en auto, de {value} s"))
def shows_auto(interface: Context, value: str) -> None:
	side = side_of(interface, "fade-in")
	assert (side.fade.isChecked(), side.auto.isChecked(), side.seconds()) == (True, True, seconds(value))


@then(parsers.re(r"le crossfade de début de « (?P<title>[^»]+) » est (?P<fade>.+) en base$"))
def start_in_database(empty_database: Connection, title: str, fade: str) -> None:
	line = empty_database.execute("SELECT crossfade_start FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line == (_duration(fade),)


@when("la souris quitte le tableau des paramètres fins")
def leave(interface: Context) -> None:
	QApplication.sendEvent(panel(interface), QEvent(QEvent.Type.Leave))


@when(parsers.parse("je glisse le curseur « {name} » de la frise de la pré-écoute à {value} s"))
def drag(interface: Context, name: str, value: str) -> None:
	names = {"fin du fade-in": "fade_in", "début du fade-out": "fade_out"}
	timeline = preview_window(interface).timeline
	position = seconds(value)
	timeline.sliders[names[name]] = position
	timeline.moved_slider.emit(names[name], position)


@then(parsers.re(r"la frise de la pré-écoute montre les zones (?P<names>«.+)"))
def areas(interface: Context, names: str) -> None:
	plan = preview_window(interface).timeline.plan
	assert plan is not None
	assert [area.name for area in plan.areas()] == NAME.findall(names)


@then("le tableau des paramètres fins est replié")
def folded(interface: Context) -> None:
	assert not panel(interface).table.isVisibleTo(preview_window(interface))


@then("le tableau des paramètres fins est grisé")
def disabled(interface: Context) -> None:
	assert not panel(interface).isEnabled()


@then(
	parsers.re(
		r"le tableau des paramètres fins montre le fade-in coché de (?P<entry>[\d,]+) s, et le fade-out coché de"
		r" (?P<output>[\d,]+) s"
	)
)
def shows_fades(interface: Context, entry: str, output: str) -> None:
	for side, expected in ((side_of(interface, "fade-in"), entry), (side_of(interface, "fade-out"), output)):
		assert side.fade.isChecked()
		assert side.seconds() == seconds(expected)


@then("le tableau des paramètres fins montre le fade auto décoché des deux côtés")
def shows_hand_set(interface: Context) -> None:
	for side in panel(interface).sides:
		assert not side.auto.isChecked()


@when(parsers.re(r"je coche le fade auto du (?P<side>fade-in|fade-out) du tableau des paramètres fins"))
def tick_auto(interface: Context, side: str) -> None:
	side_of(interface, side).auto.setChecked(True)


@then(parsers.re(r"les cellules du (?P<side>fade-in|fade-out) du tableau des paramètres fins sont grisées"))
def greyed(interface: Context, side: str) -> None:
	for control in side_of(interface, side).controls():
		assert not control.isEnabled()


@then(parsers.re(r"les cellules du (?P<side>fade-in|fade-out) du tableau des paramètres fins ne sont pas grisées"))
def not_greyed(interface: Context, side: str) -> None:
	for control in side_of(interface, side).controls():
		assert control.isEnabled()


@then(parsers.re(r"le fade auto du (?P<side>fade-in|fade-out) du tableau des paramètres fins est grisé"))
def auto_greyed(interface: Context, side: str) -> None:
	assert not side_of(interface, side).auto.isEnabled()


@then(parsers.re(r"le fade auto du (?P<side>fade-in|fade-out) du tableau des paramètres fins n'est pas grisé"))
def auto_not_greyed(interface: Context, side: str) -> None:
	assert side_of(interface, side).auto.isEnabled()


@then(parsers.parse("la durée la plus longue du tableau des paramètres fins est de {value:d} s"))
def longest(interface: Context, value: int) -> None:
	for side in panel(interface).sides:
		assert side.duration.maximum() == value * 10


@then(parsers.parse("la frise de la pré-écoute a un fade-out de {value} s"))
def timeline_fade_out(interface: Context, value: str) -> None:
	plan = preview_window(interface).timeline.plan
	assert plan is not None
	assert round(plan.end_crossfade, 3) == seconds(value)


@then(parsers.parse("la frise de la pré-écoute a un fade-in qui finit à {value} s"))
def timeline_fade_in_end(interface: Context, value: str) -> None:
	plan = preview_window(interface).timeline.plan
	assert plan is not None
	entry, _output = plan.fades()
	assert entry is not None
	assert round(entry[1], 3) == seconds(value)


@then(parsers.parse("le point du fade-in du tableau des paramètres fins est de {value} s"))
def point_is(interface: Context, value: str) -> None:
	assert round(side_of(interface, "fade-in").point.value(), 3) == seconds(value)


@then(parsers.parse("le sonore « {title} » a toujours un crossfade de fin de {value} s en base"))
def unchanged(empty_database: Connection, title: str, value: str) -> None:
	line = empty_database.execute("SELECT crossfade_end FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line is not None
	assert line[0] == timedelta(seconds=seconds(value))


@then(parsers.parse("le sonore « {title} » a un crossfade de fin de {value} s en base, saisi à la main"))
def saved_crossfade(empty_database: Connection, title: str, value: str) -> None:
	line = empty_database.execute(
		"SELECT crossfade_end, edited_fields FROM sounds WHERE title = %s", (title,)
	).fetchone()
	assert line is not None
	assert line[0] == timedelta(seconds=seconds(value))
	assert "crossfade_end" in line[1]


@then(parsers.parse("le sonore « {title} » a un point de fade-in à {value:d} s en base"))
def saved_point(empty_database: Connection, title: str, value: int) -> None:
	line = empty_database.execute(
		"SELECT properties -> 'fade_in_point' FROM sounds WHERE title = %s", (title,)
	).fetchone()
	assert line is not None
	assert line[0] == value


@then(parsers.parse("le sonore « {title} » n'a aucun champ saisi à la main"))
def untouched(empty_database: Connection, title: str) -> None:
	line = empty_database.execute("SELECT edited_fields, properties FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line is not None
	assert line[0] == []
	assert "fade_in_point" not in line[1]


@then("le lecteur de la pré-écoute a le plan de la frise")
def player_follows(interface: Context) -> None:
	opened = preview_window(interface)
	assert opened.player.source is not None
	assert opened.player.source.plan is opened.timeline.plan


@then("« Écouter comme à l'antenne » est cochée dans la pré-écoute")
def ticked(interface: Context) -> None:
	opened = preview_window(interface)
	assert opened.ui.as_on_air.isChecked()
	assert opened.player.as_on_air


@then("le bouton du tableau des paramètres fins est juste à gauche de « Écouter comme à l'antenne »")
def beside(interface: Context) -> None:
	opened = preview_window(interface)
	markers = opened.ui.markers
	assert markers.indexOf(opened.fine.header) + 1 == markers.indexOf(opened.ui.as_on_air)


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » a son début joué réglé à la main à (?P<start>[\d,]+) s et sa fin jouée à"
		r" (?P<end>[\d,]+) s"
	)
)
def hand_set(empty_database: Connection, title: str, start: str, end: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET detected_start = %s, detected_end = %s, edited_fields = ARRAY['detected_start', 'detected_end']"
		" WHERE title = %s",
		(timedelta(seconds=seconds(start)), timedelta(seconds=seconds(end)), title),
	)


@then(parsers.parse("la partie jouée de la pré-écoute va de {start} s à {end} s"))
def played_part(interface: Context, start: str, end: str) -> None:
	source = preview_window(interface).player.source
	assert (source is not None) and (source.plan is not None)
	begin, finish = source.plan.part()
	assert (round(begin, 2), round(finish, 2)) == (seconds(start), seconds(end))


@then(parsers.parse("la frise de la pré-écoute a les curseurs « {a} », « {b} », « {c} » et « {d} »"))
def four_sliders(interface: Context, a: str, b: str, c: str, d: str) -> None:
	assert sorted(preview_window(interface).timeline.sliders) == sorted([a, b, c, d])


@when(parsers.parse("je glisse le curseur « {name} » de la frise à {value} s"))
def drag_named(interface: Context, name: str, value: str) -> None:
	timeline = preview_window(interface).timeline
	timeline.sliders[name] = seconds(value)
	timeline.moved_slider.emit(name, seconds(value))


@then(parsers.parse("le tableau des paramètres fins montre les silences de {start} s et {end} s"))
def shows_silences(interface: Context, start: str, end: str) -> None:
	first, second = panel(interface).sides
	assert (first.silence.value(), second.silence.value()) == (seconds(start), seconds(end))


@then(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » garde son début joué à (?P<start>[\d,]+) s et sa fin jouée à (?P<end>[\d,]+) s"
	)
)
def keeps(empty_database: Connection, title: str, start: str, end: str) -> None:
	line = empty_database.execute(
		"SELECT detected_start, detected_end FROM sounds WHERE title = %s", (title,)
	).fetchone()
	assert line == (timedelta(seconds=seconds(start)), timedelta(seconds=seconds(end)))


@given(
	parsers.re(r"le sonore « (?P<title>[^»]+) » ne retire pas ses silences, mais sa banque « (?P<bank>[^»]+) » le fait")
)
def banked(empty_database: Connection, title: str, bank: str) -> None:
	empty_database.execute("UPDATE sounds SET silence_detection = false WHERE title = %s", (title,))
	created = empty_database.execute(
		"INSERT INTO banks (internal_name, mode, silence_detection) VALUES (%s, 'random', true) RETURNING id",
		(bank,),
	).fetchone()
	assert created is not None
	empty_database.execute(
		"INSERT INTO bank_sounds (bank_id, sound_id, position) SELECT %s, id, 1 FROM sounds WHERE title = %s",
		(created[0], title),
	)


@then(parsers.parse("la case « {label} » est cochée au-dessus du tableau des paramètres fins"))
def above_table(interface: Context, label: str) -> None:
	fine = panel(interface)
	assert (fine.silences.text(), fine.silences.isChecked()) == (label, True)
	layout = fine.layout()
	assert layout is not None
	assert layout.indexOf(fine.silences) + 1 == layout.indexOf(fine.table)


@when(parsers.parse("je décoche « {label} » dans la pré-écoute"))
def untick_silences(interface: Context, label: str) -> None:
	fine = panel(interface)
	assert fine.silences.text() == label
	fine.silences.setChecked(False)


@then(parsers.parse("le sonore « {title} » ne retire plus ses silences"))
def no_more_silences(empty_database: Connection, title: str) -> None:
	line = empty_database.execute("SELECT silence_detection FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line == (False,)


@when(parsers.parse("je règle le silence de début du tableau des paramètres fins à {value} s"))
def set_start_silence(interface: Context, value: str) -> None:
	panel(interface).sides[0].silence.setValue(seconds(value))


@when("le focus revient sur la fenêtre principale")
def focus_back(interface: Context) -> None:
	assert interface.window is not None
	interface.window.activateWindow()
	QApplication.processEvents()
	QApplication.sendEvent(interface.window, QEvent(QEvent.Type.ActivationChange))


def shown_start(interface: Context, title: str) -> float:
	assert interface.window is not None
	card = interface.window.ui.tabs.currentWidget()
	assert isinstance(card, SoundCard)
	assert card.ui.title.text() == title
	return seconds(card.ui.detected_start.text().removesuffix(" s"))


@then(parsers.parse("la fiche du sonore « {title} » montre encore un début détecté de {value} s"))
@then(parsers.parse("la fiche du sonore « {title} » montre un début détecté de {value} s"))
def card_start(interface: Context, title: str, value: str) -> None:
	assert shown_start(interface, title) == seconds(value)


# ─── Ré-analyse du sonore (https://github.com/dascritch/machincast/issues/939) ───

LINES = {"Lecture": 1, "Point de fade": 3}


@when(parsers.parse("j'appuie sur « Valeurs auto » de la ligne {line} du tableau des paramètres fins"))
def press_auto(interface: Context, line: str) -> None:
	panel(interface).automatics[LINES[line]].click()


@when("l'audit complet du sonore se termine")
def audit_finishes(interface: Context, qtbot: QtBot) -> None:
	qtbot.waitUntil(lambda: panel(interface).table.isEnabled(), timeout=10000)


@then("le tableau des paramètres fins n'est pas verrouillé")
def not_locked(interface: Context) -> None:
	fine = panel(interface)
	assert (fine.table.isEnabled(), fine.buttons.isEnabled(), fine.pill.isHidden()) == (True, True, True)


@then(parsers.parse("le tableau des paramètres fins est grisé, avec la pastille « {text} »"))
def locked(interface: Context, text: str) -> None:
	fine = panel(interface)
	assert (fine.table.isEnabled(), fine.buttons.isEnabled(), fine.silences.isEnabled()) == (False, False, False)
	assert (fine.pill.isHidden(), fine.pill.text()) == (False, text)


@then("les curseurs de la frise de la pré-écoute ne se prennent pas")
def sliders_locked(interface: Context) -> None:
	timeline = preview_window(interface).timeline
	assert timeline.sliders
	for position in timeline.sliders.values():
		assert timeline.slider_in(timeline.seconds_to_x(position)) is None


@then("les curseurs de la frise de la pré-écoute se prennent")
def sliders_free(interface: Context) -> None:
	timeline = preview_window(interface).timeline
	for position in timeline.sliders.values():
		assert timeline.slider_in(timeline.seconds_to_x(position)) is not None


# ─── La fiche et la pré-écoute posent les mêmes curseurs ───


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » a des crêtes de fin à (?P<peak>-?\d+) dB, et un gain appliqué de (?P<gain>\d+) dB"
	)
)
def peaks_and_gain(empty_database: Connection, title: str, peak: str, gain: str) -> None:
	"""Les crêtes des dix dernières secondes que mesure l'audit complet, et le gain que range le plugin de
	normalisation : tous deux dans les propriétés du sonore."""
	loudness = {"integrated": -20.0, "peak": -1.0, "start_peaks": [-40.0], "start_from": 0.5, "end_from": 0.2}
	loudness["end_peaks"] = [float(peak), float(peak)]
	empty_database.execute(
		"UPDATE sounds SET properties = jsonb_build_object('loudness', %s::jsonb, 'applied_gain', %s::float)"
		" WHERE title = %s",
		(json.dumps(loudness), float(gain), title),
	)


@then("la frise de la fiche du sonore et celle de la pré-écoute ont les mêmes curseurs")
def same_sliders(interface: Context) -> None:
	assert interface.window is not None
	card = interface.window.ui.tabs.currentWidget()
	assert isinstance(card, SoundCard)
	taken = {name: round(position, 2) for name, position in card.timeline.sliders.items()}
	shown = {name: round(position, 2) for name, position in preview_window(interface).timeline.sliders.items()}
	assert taken == shown


@then(parsers.parse("le curseur « {name} » de la frise de la pré-écoute est après {value} s"))
def slider_after(interface: Context, name: str, value: str) -> None:
	assert preview_window(interface).timeline.sliders[name] > seconds(value)


@given(parsers.parse("le sonore « {title} » a pour positions de fondus « {entry} » et « {output} »"))
def own_positions(empty_database: Connection, title: str, entry: str, output: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET properties = jsonb_build_object('fade_in_position', %s::text, 'fade_out_position', %s::text)"
		" WHERE title = %s",
		(entry, output, title),
	)

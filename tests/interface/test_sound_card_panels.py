"""Scénarios des encarts dépliables et de la vérification complète de la fiche d'un sonore
(https://github.com/dascritch/machincast/issues/190).

Les étapes de la fenêtre, des fiches et des sonores en base sont dans tests/interface_steps.py, celles des encarts dans
tests/panel_steps.py. Le décodage de la
vérification complète passe par machincast.interface.sound_checks_postgres.check_file, que le scénario peut
retenir jusqu'à ce qu'il le laisse finir.
"""

import json
import threading
from collections.abc import Iterator
from datetime import datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from PySide6.QtCore import QPoint, QRect, Qt
from PySide6.QtWidgets import QGroupBox, QPushButton, QSlider
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.configuration import Crossfades
from machincast.fingerprint import file_state
from machincast.indexer.decoding import Check, check_file
from machincast.indexer.indexer import LOCKS
from machincast.interface import preferences, sound_checks_postgres
from machincast.interface.sound_card import SoundCard
from tests.database_fixtures import sample_connection
from tests.interface_steps import NAME, Context, date_or_none, window
from tests.panel_steps import panel, panels
from tests.waiting import settle

scenarios("sound_card_panels.feature")

Connection = psycopg.Connection[tuple[object, ...]]
DELAY = 10000
"""Millisecondes laissées à la vérification complète d'un fichier de test."""


def card(interface: Context) -> SoundCard:
	opened = window(interface).ui.tabs.currentWidget()
	assert isinstance(opened, SoundCard), opened
	return opened


# ─── Étant donné ───────────────────────────────────────────


@pytest.fixture
def retained() -> Iterator[threading.Event]:
	"""Posé par le scénario, ou à sa fin, pour laisser finir la vérification complète retenue."""
	event = threading.Event()
	yield event
	event.set()


@pytest.fixture
def started() -> threading.Event:
	"""La vérification complète retenue a commencé son décodage."""
	return threading.Event()


@given("la vérification complète retenue par le scénario")
def retain(monkeypatch: pytest.MonkeyPatch, retained: threading.Event, started: threading.Event) -> None:

	def wait(path: Path, *, silence_threshold: float | None = None) -> Check:
		started.set()
		assert retained.wait(timeout=DELAY / 1000), "vérification jamais laissée finir"
		return check_file(path, silence_threshold=silence_threshold)

	monkeypatch.setattr(sound_checks_postgres, "check_file", wait)


@given(
	parsers.re(
		r"le sonore « (?P<title>[^»]+) » déjà audité au seuil de (?P<threshold>-?\d+) dB, son fichier inchangé depuis"
	)
)
def already_audited(interface: Context, empty_database: Connection, title: str, threshold: str) -> None:
	"""Sa date et sa taille sont celles du fichier, audité après sa dernière modification, avec la mesure de son niveau :
	sans elle, l'audit complet le reprend (https://github.com/dascritch/machincast/issues/646,
	https://github.com/dascritch/machincast/issues/656), dans sa forme actuelle."""
	line = empty_database.execute("SELECT location FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line is not None
	location = line[0]
	state = file_state(Path(str(location)))
	assert state is not None
	modified_at, size = state
	empty_database.execute(
		"UPDATE sounds SET file_modified_at = %s, file_size = %s, checked_at = clock_timestamp(),"
		" audited_at = clock_timestamp(), audit_threshold = %s,"
		' properties = COALESCE(properties, \'{}\'::jsonb) || \'{"loudness": {"integrated": -20.0, "peak": -1.0, "start_from": 0.0}}\'::jsonb'
		" WHERE title = %s",
		(modified_at, size, float(threshold), title),
	)


@given(
	parsers.parse(
		"le sonore « {title} » écarté à l'état « {state} », sa diffusion commençant {start}",
	)
)
def set_aside(interface: Context, empty_database: Connection, title: str, state: str, start: str) -> None:
	"""https://github.com/dascritch/machincast/issues/1018"""
	assert interface.clock is not None
	starts: dict[str, datetime | None] = {
		"sans date": None,
		"dans une semaine": interface.clock.now() + timedelta(weeks=1),
	}
	empty_database.execute(
		"UPDATE sounds SET state = %s, broadcast_start = %s WHERE title = %s", (state, starts[start], title)
	)


@given("le refus de rafraîchir la fiche après la vérification")
def refuse(interface: Context) -> None:
	interface.refresh_after_check = False


# ─── Quand ─────────────────────────────────────────────────


@when("la vérification complète a commencé")
def full_check_started(started: threading.Event) -> None:
	assert started.wait(DELAY / 1000), "la vérification complète n'a jamais commencé"


@then(parsers.parse("le sonore « {title} » n'a jamais été vérifié en entier"))
def never_audited(empty_database: Connection, title: str) -> None:
	line = empty_database.execute("SELECT state::text, audited_at FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line == ("active", None)


@when("la vérification complète se termine")
def finish(interface: Context, qtbot: QtBot, retained: threading.Event) -> None:
	retained.set()
	qtbot.waitUntil(lambda: not window(interface).full_check.ongoing(), timeout=DELAY)


@given(parsers.parse("le sonore « {title} » est erroné, et sa diffusion commence le « {start} »"))
def corrupt_with_start(empty_database: Connection, title: str, start: str) -> None:
	"""https://github.com/dascritch/machincast/issues/962"""
	empty_database.execute(
		"UPDATE sounds SET state = 'corrupt', broadcast_start = %s WHERE title = %s", (date_or_none(start), title)
	)


@given(parsers.parse("les crossfades des préférences au dixième de seconde, jusqu'à {maximum:d} secondes"))
def preferences_to_tenth(monkeypatch: pytest.MonkeyPatch, maximum: int) -> None:
	monkeypatch.setattr(
		preferences, "_current_list", Crossfades(granularity="tenth", maximum=timedelta(seconds=maximum))
	)


@when(
	parsers.re(
		r"je coche le crossfade de (?P<side>début|fin) de la fiche, et pousse son curseur de (?P<notches>\d+) crans"
	)
)
def push(interface: Context, qtbot: QtBot, side: str, notches: str) -> None:
	ui = card(interface).ui
	if side == "début":
		box, field = (ui.has_start_crossfade, ui.start_crossfade)
	else:
		box, field = (ui.has_end_crossfade, ui.end_crossfade)
	box.setChecked(True)
	slider = field.findChild(QSlider)
	assert slider is not None
	slider.setFocus()
	for _ in range(int(notches)):
		qtbot.keyClick(slider, Qt.Key.Key_Right)


@when(parsers.parse("je coche le début détecté de la fiche, à {seconds} seconde"))
def detected_start(interface: Context, seconds: str) -> None:
	ui = card(interface).ui
	ui.has_detected_start.setChecked(True)
	ui.detected_start.setValue(float(seconds.replace(",", ".")))


@when(
	parsers.re(r"je (?P<gesture>coche|décoche) « Toujours jouer sans les silences en début et en fin » dans la fiche")
)
def play_without_silences(interface: Context, gesture: str) -> None:
	card(interface).ui.detection_silences.setChecked(gesture == "coche")


@when(parsers.parse("je choisis le fade-in « {entry} » et le fade-out « {output} » de la fiche du sonore"))
def choose_positions(interface: Context, entry: str, output: str) -> None:
	ui = card(interface).ui
	for choice, text in ((ui.fade_in_position, entry), (ui.fade_out_position, output)):
		rank = choice.findText(text)
		assert rank >= 0, text
		choice.setCurrentIndex(rank)


# ─── Alors ─────────────────────────────────────────────────


def place(interface: Context, group: QGroupBox) -> QRect:
	"""La place de l'encart dans la fiche."""
	return QRect(group.mapTo(card(interface), QPoint(0, 0)), group.size())


def side(interface: Context, group: QGroupBox) -> str:
	"""La colonne de la fiche où est l'encart ; « largeur » s'il est aussi large que les deux."""
	found, width = place(interface, group), card(interface).width()
	if found.width() > 0.75 * width:
		return "largeur"
	if found.center().x() > width / 2:
		return "droite"
	return "gauche"


@then(parsers.re(r"la colonne de (?P<column>gauche|droite) de la fiche a les encarts (?P<names>«.+)"))
def column_panels(interface: Context, column: str, names: str) -> None:
	found_list = []
	for group in panels(interface):
		if side(interface, group) == column:
			found_list.append(group.title())
	assert found_list == NAME.findall(names)


@then("l'encart « Derniers passages » est sous les deux colonnes, aussi large qu'elles")
def plays_below(interface: Context) -> None:
	plays = panel(interface, "Derniers passages")
	assert side(interface, plays) == "largeur"
	*others, last = panels(interface)
	assert last is plays
	for group in others:
		assert place(interface, group).bottom() < place(interface, plays).top(), group.title()


@then("l'encart « Derniers passages » replié est juste sous les deux colonnes")
def folded_plays(interface: Context) -> None:
	"""Il ne descend pas au bas de la fiche : la place libre reste sous lui."""
	*others, plays = panels(interface)
	bottoms = [place(interface, group).bottom() for group in others]
	assert 0 < place(interface, plays).top() - max(bottoms) < 2 * plays.fontMetrics().height()


@then(parsers.parse("la fiche montre la dernière vérification complète « {text} »"))
def last_check(interface: Context, text: str) -> None:
	assert card(interface).ui.checks_at.text() == text


@then("la fiche montre une dernière vérification complète datée")
def dated_check(interface: Context) -> None:
	assert card(interface).ui.checks_at.text() not in ("", "jamais")


@then(parsers.re(r"le bouton « (?P<text>[^»]+) » de la fiche est (?P<state>actif|inactif)"))
def button(interface: Context, text: str, state: str) -> None:
	button_list = []
	for candidate in card(interface).findChildren(QPushButton):
		if candidate.text() == text:
			button_list.append(candidate)
	(found,) = button_list
	assert found.isEnabled() is (state == "actif")


@then(parsers.parse("la question après la vérification a dit « {text} »"))
def question(interface: Context, text: str) -> None:
	assert interface.questions == [f"après vérification : {text}"]


@then(parsers.parse("le sonore du fichier « {path} » a été vérifié en entier, ses silences mesurés"))
def checks_in_integer(interface: Context, empty_database: Connection, qtbot: QtBot, path: str) -> None:
	def lu() -> tuple[object, ...] | None:
		return empty_database.execute(
			"SELECT checked_at IS NOT NULL, duration IS NOT NULL, detected_end IS NOT NULL FROM sounds"
			" WHERE location = %s",
			(interface.path(path),),
		).fetchone()

	qtbot.waitUntil(lambda: lu() == (True, True, True), timeout=DELAY)


@then(parsers.parse("le sonore du fichier « {path} » est à l'état « {state} »"))
def file_state_in_base(interface: Context, empty_database: Connection, path: str, state: str) -> None:
	found = empty_database.execute(
		"SELECT state::text FROM sounds WHERE location = %s", (interface.path(path),)
	).fetchone()
	assert found == (state,)


@when(parsers.parse("je clique dans l'encart « {name} », sous son titre"))
def click_content(interface: Context, qtbot: QtBot, name: str) -> None:
	group = panel(interface, name)
	# Déplié, l'encart grandit quand sa disposition s'applique.
	qtbot.waitUntil(lambda: group.height() > 4 * group.fontMetrics().height(), timeout=1000)
	qtbot.mouseClick(group, Qt.MouseButton.LeftButton, pos=QPoint(12, group.height() - 4))


@then(
	parsers.re(
		r"l'encart « (?P<name>[^»]+) » a pour titre « (?P<text>[^»]+) », et (?P<gesture>cache|montre)"
		r" la dernière vérification complète"
	)
)
def title_and_content(interface: Context, name: str, text: str, gesture: str) -> None:
	group = panel(interface, name)
	assert group.title() == text
	assert card(interface).ui.checks_at.isVisible() is (gesture == "montre")


@then(
	parsers.re(
		r"le crossfade de début de la fiche est un curseur horizontal de 0 à (?P<maximum>\d+) secondes,"
		r" au pas de (?P<step>[\d,]+) seconde"
	)
)
def crossfade_slider(interface: Context, maximum: str, step: str) -> None:
	field = card(interface).ui.start_crossfade
	slider = field.findChild(QSlider)
	assert slider is not None
	assert slider.orientation() == Qt.Orientation.Horizontal
	assert (slider.minimum(), field.maximum()) == (0, float(maximum))
	assert slider.maximum() * float(step.replace(",", ".")) == float(maximum)


@given(parsers.parse("le sonore « {name} » a {seconds:d} secondes de crossfade de début en base"))
def crossfade_in_database(empty_database: Connection, name: str, seconds: int) -> None:
	empty_database.execute(
		"UPDATE sounds SET crossfade_start = %s WHERE title = %s", (timedelta(seconds=seconds), name)
	)


@then(parsers.parse("la frise de la fiche montre un crossfade de fin de {end} seconde"))
def timeline_end_crossfade(interface: Context, end: str) -> None:
	plan = card(interface).timeline.plan
	assert (plan is not None) and (plan.end_crossfade == float(end.replace(",", "."))), plan


@then(parsers.parse("le crossfade de début de la fiche montre « {text} »"))
def crossfade_value(interface: Context, text: str) -> None:
	assert card(interface).ui.start_crossfade.text() == text


@then("l'état de la fiche propose :")
def offered_states(interface: Context, datatable: list[list[str]]) -> None:
	choice = card(interface).ui.state
	model = choice.model()
	found_list = []
	for rank in range(choice.count()):
		active = bool(model.flags(model.index(rank, 0)) & Qt.ItemFlag.ItemIsEnabled)
		state = "grisé"
		if active:
			state = "possible"
		if rank == choice.currentIndex():
			state = "choisi"
		found_list.append([choice.itemText(rank), state])
	_headers, *rows = datatable
	state_list = []
	for expected_state, what in rows:
		state_list.append([expected_state.strip(), what.strip()])
	assert found_list == state_list


@then("la frise de la fiche est sur toute sa largeur, au-dessus des encarts")
def full_width_timeline(interface: Context, qtbot: QtBot) -> None:
	opened = card(interface)
	window(interface).show()
	settle(qtbot)
	timeline = opened.timeline
	assert timeline.isVisibleTo(opened)
	assert timeline.width() >= opened.width() - 40, (timeline.width(), opened.width())
	bottom = timeline.mapTo(opened, QPoint(0, timeline.height())).y()
	assert bottom <= opened.ui.sound_group.mapTo(opened, QPoint(0, 0)).y()


@then("la frise de la fiche dessine bientôt la forme d'onde de son fichier")
def card_shape(interface: Context, qtbot: QtBot) -> None:
	timeline = card(interface).timeline
	qtbot.waitUntil(
		lambda: (timeline.shape is not None) and (timeline.shape.finished) and (timeline.shape.error is None),
		timeout=DELAY,
	)
	assert timeline.shape is not None
	assert len(timeline.shape.peaks) > 0


@then(
	parsers.parse(
		"la frise de la fiche montre un crossfade de fin de {end} seconde, un silence de {silence} seconde au début,"
		" retiré à l'antenne"
	)
)
def card_plan(interface: Context, end: str, silence: str) -> None:
	plan = card(interface).timeline.plan
	assert plan is not None
	assert (plan.end_crossfade, plan.start_silence, plan.removed_silences) == (
		float(end.replace(",", ".")),
		float(silence.replace(",", ".")),
		True,
	), plan


@then("la frise de la fiche montre les silences joués")
def played_silences(interface: Context) -> None:
	plan = card(interface).timeline.plan
	assert (plan is not None) and (not plan.removed_silences), plan


@then("la fiche n'a pas de frise")
def without_timeline(interface: Context) -> None:
	assert not card(interface).ui.timeline_place.isVisibleTo(card(interface))


# ─── Proposer l'analyse complète (https://github.com/dascritch/machincast/issues/388) ───

AUTOMATIC_FIELDS = ("artist", "title", "duration", "detected_start", "detected_end")
"""Les champs de la fiche que la vérification complète remplit."""


@given(parsers.parse("le titre et le début détecté du sonore « {title} » saisis à la main"))
def entered_by_hand(empty_database: Connection, title: str) -> None:
	empty_database.execute(
		"UPDATE sounds SET detected_start = interval '1 second',"
		" edited_fields = ARRAY['title', 'detected_start'] WHERE title = %s",
		(title,),
	)


@given("le refus des actions demandées")
def refused_actions(interface: Context) -> None:
	interface.action = False


@given("une indexation rapide et un audit complet en cours, qui tiennent leur verrou sur la base")
def indexings_in_progress(request: pytest.FixtureRequest) -> None:
	"""Les verrous de Machin indexer, tenus par une autre connexion le temps du scénario."""
	connection = sample_connection()
	request.addfinalizer(connection.close)
	for lock in LOCKS.values():
		line = connection.execute("SELECT pg_try_advisory_lock(%s)", (lock,)).fetchone()
		assert line == (True,), line
	connection.commit()


@when(parsers.parse("je saisis l'artiste « {text} »"))
def enter_artist(interface: Context, text: str) -> None:
	field = card(interface).ui.artist
	field.setText(text)
	field.textEdited.emit(text)


@then(parsers.parse("la fiche propose « {text} »"))
def offers(interface: Context, text: str) -> None:
	offer = card(interface).ui.analysis_offer
	assert (offer.text(), offer.isHidden()) == (text, False)


@then("la fiche ne propose rien")
def offers_nothing(interface: Context) -> None:
	assert card(interface).ui.analysis_offer.isHidden()


@then(parsers.re(r"le bouton « (?P<text>[^»]+) » de la fiche est caché"))
def hidden_button(interface: Context, text: str) -> None:
	button_list = []
	for candidate in card(interface).findChildren(QPushButton):
		if candidate.text() == text:
			button_list.append(candidate)
	(found,) = button_list
	assert found.isHidden()


@then(parsers.parse("le bouton « {text} » de la fiche est inactif, avec l'infobulle « {tooltip} »"))
def inactive_with_tooltip(interface: Context, text: str, tooltip: str) -> None:
	button_list = []
	for candidate in card(interface).findChildren(QPushButton):
		if candidate.text() == text:
			button_list.append(candidate)
	(found,) = button_list
	assert (found.isEnabled(), found.isHidden(), found.toolTip()) == (False, False, tooltip)


def _automatic_tooltips(interface: Context) -> list[str]:
	ui = card(interface).ui
	tooltips = []
	for name in AUTOMATIC_FIELDS:
		tooltips.append(getattr(ui, name).toolTip())
	return tooltips


@then(parsers.parse("l'artiste, le titre, la durée et le début et la fin détectés de la fiche disent « {text} »"))
def automatic_fields_say(interface: Context, text: str) -> None:
	assert _automatic_tooltips(interface) == [text] * len(AUTOMATIC_FIELDS)


@then("l'artiste, le titre, la durée et le début et la fin détectés de la fiche ne disent plus rien de la vérification")
def automatic_fields_quiet(interface: Context, qtbot: QtBot) -> None:
	def quiet() -> bool:
		return all("Vérification complète en cours" not in tooltip for tooltip in _automatic_tooltips(interface))

	qtbot.waitUntil(quiet, timeout=DELAY)


@then(parsers.parse("la question d'action a dit « {title} » : « {text} »"))
def action_question(interface: Context, title: str, text: str) -> None:
	assert interface.questions == [f"action : {title}\n{text}"]


@then(parsers.parse("le sonore « {name} » n'a plus de champ saisi à la main, et son fichier a été relu"))
def back_to_file(interface: Context, empty_database: Connection, qtbot: QtBot, name: str) -> None:
	"""Le fichier de test n'a pas de tags : relu, il efface le titre « Neige »."""

	def read() -> tuple[object, ...] | None:
		return empty_database.execute(
			"SELECT edited_fields, title, detected_start IS DISTINCT FROM interval '1 second' FROM sounds WHERE location LIKE %s",
			(f"%/{name}",),
		).fetchone()

	qtbot.waitUntil(lambda: read() == ([], None, True), timeout=DELAY)


@then(parsers.parse("le sonore « {title} » a toujours le titre et le début détecté saisis à la main"))
def still_by_hand(empty_database: Connection, title: str) -> None:
	line = empty_database.execute("SELECT edited_fields FROM sounds WHERE title = %s", (title,)).fetchone()
	assert line == (["title", "detected_start"],), line


@then(parsers.parse("la question suivante, après la vérification, a dit « {text} »"))
def next_question(interface: Context, text: str) -> None:
	assert interface.questions[1:] == [f"après vérification : {text}"], interface.questions


@then(parsers.parse("la fiche montre le fade-in « {entry} » et le fade-out « {output} »"))
def shown_positions(interface: Context, entry: str, output: str) -> None:
	ui = card(interface).ui
	assert (ui.fade_in_position.currentText(), ui.fade_out_position.currentText()) == (entry, output)


@then(parsers.parse("la frise de la fiche montre le fade-in de {start:d} à {end:d} s"))
def timeline_fade_in(interface: Context, start: int, end: int) -> None:
	plan = card(interface).timeline.plan
	assert plan is not None
	assert plan.fades()[0] == pytest.approx((start, end)), plan.fades()


def _sound_positions(connection: Connection, name: str) -> tuple[object, object]:
	line = connection.execute(
		"SELECT properties -> 'fade_in_position', properties -> 'fade_out_position' FROM sounds WHERE title = %s",
		(name,),
	).fetchone()
	assert line is not None, name
	return line[0], line[1]


@then(parsers.parse("le sonore « {name} » a en base les positions : fade-in « {entry} », fade-out « {output} »"))
def positions_in_database(empty_database: Connection, name: str, entry: str, output: str) -> None:
	assert _sound_positions(empty_database, name) == (entry, output)


@then(parsers.parse("le sonore « {name} » n'a pas de position de fade en base"))
def no_positions_in_database(empty_database: Connection, name: str) -> None:
	assert _sound_positions(empty_database, name) == (None, None)


@given(parsers.parse("le sonore « {name} » a une crête de {level:d} dB à sa deuxième seconde"))
def second_peak(empty_database: Connection, name: str, level: int) -> None:
	measure = {"loudness": {"start_from": 0, "start_peaks": [-60.0, level, -60.0], "end_from": 0, "end_peaks": [-60.0]}}
	empty_database.execute(
		"UPDATE sounds SET properties = properties || %s::jsonb WHERE title = %s", (json.dumps(measure), name)
	)


@when(parsers.parse("je fixe le seuil de crête propre de la fiche à {level:d}"))
def set_peak_limit(interface: Context, level: int) -> None:
	ui = card(interface).ui
	ui.has_peak_limit.setChecked(True)
	ui.peak_limit.setValue(level)


@when("je retire le seuil de crête propre de la fiche")
def remove_peak_limit(interface: Context) -> None:
	card(interface).ui.has_peak_limit.setChecked(False)


@given(
	parsers.parse("le sonore « {name} » est joué sans ses silences, dont le début détecté est de {seconds:d} secondes")
)
def detected_start_in_database(empty_database: Connection, name: str, seconds: int) -> None:
	"""Un silence mesuré par l'indexeur : il n'est pas dans edited_fields."""
	empty_database.execute(
		"UPDATE sounds SET silence_detection = true, detected_start = %s WHERE title = %s",
		(timedelta(seconds=seconds), name),
	)

"""Scénarios de la fiche d'un sonore sur les doublures de ses ports
(https://github.com/dascritch/machincast/issues/1159)."""

from dataclasses import replace
from datetime import datetime, timedelta

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.clock import FixedClock
from machincast.interface import dialogs
from machincast.interface.card_ports import CardPorts
from machincast.interface.sound_card import SoundCard
from machincast.interface.sound_card_ports import SoundCardPorts
from machincast.interface.sound_uses_repository import PlayIncident, Relation, SoundPlay
from machincast.interface.sounds_repository import FeedChoice, StoredSound
from tests.doubles.card import InMemoryCard
from tests.doubles.deletion import InMemoryDeletion
from tests.doubles.sound_ports import in_memory_sound_ports
from tests.doubles.sound_states import InMemorySoundStates
from tests.doubles.sound_uses import InMemorySoundUses
from tests.doubles.sounds import InMemorySounds
from tests.interface_steps import NAME

scenarios("sound_card_ports.feature")

NOW = datetime(2026, 12, 29, 12).astimezone()
SOUND, BANK, FEED = 1, 2, 3
MINUTE = timedelta(minutes=1)


class Written(InMemoryCard):
	"""La ligne donnée aux plugins, sans l'aller chercher dans la doublure des sonores."""

	def row(self, identifier: int) -> dict[str, object]:
		return {"id": identifier}


class Bench:
	def __init__(self) -> None:
		self.sounds = InMemorySounds()
		self.uses = InMemorySoundUses()
		self.states = InMemorySoundStates()
		self.warnings: list[str] = []
		"""Les avertissements d'un retrait, auxquels le scénario répond « Retirer quand même »."""
		self.checks: list[tuple[int, bool]] = []
		"""Les vérifications complètes demandées."""

	def ports(self) -> SoundCardPorts:
		card = CardPorts(Written(), InMemoryDeletion(), lambda *_asked: [], lambda *_told: None, lambda *_chosen: [])
		return SoundCardPorts(card, self.sounds, self.uses, self.states, in_memory_sound_ports())

	def open(self, qtbot: QtBot, identifier: int | None) -> SoundCard:
		card = SoundCard(self.ports(), identifier, FixedClock(NOW))
		qtbot.addWidget(card)
		card.requested_check.connect(lambda sound, forced: self.checks.append((sound, forced)))
		return card

	def sound(self, title: str) -> StoredSound:
		(found,) = [sound for sound in self.sounds.sounds.values() if sound.title == title]
		return found

	def change(self, **fields: object) -> None:
		self.sounds.sounds[SOUND] = replace(self.sounds.sounds[SOUND], **fields)


@pytest.fixture
def bench(monkeypatch: pytest.MonkeyPatch) -> Bench:
	made = Bench()

	def remove_anyway(_parent: object, warning: str) -> dialogs.Removal:
		made.warnings.append(warning)
		return dialogs.Removal.REMOVE

	monkeypatch.setattr(dialogs, "confirm_removal", remove_anyway)
	monkeypatch.setattr(dialogs, "confirm_action", lambda *_question: True)
	return made


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("en mémoire, le fichier « {title} », des « {artist} », de {minutes:d} minutes"))
def stored(bench: Bench, title: str, artist: str, minutes: int) -> None:
	bench.sounds.sounds[SOUND] = StoredSound(
		"file", location="/srv/neige.flac", artist=artist, title=title, duration=minutes * MINUTE, audited=True
	)
	bench.states.stored[SOUND] = "active"


@given(
	parsers.parse("en mémoire, la banque « {name} », qui indexe « {directory} » et joue « Neige » sans ses silences")
)
def bank(bench: Bench, name: str, directory: str) -> None:
	bench.uses.related = {SOUND: [Relation("bank", BANK, name, silence_detection=True)]}
	bench.uses.directories = {BANK: [directory]}


@given(parsers.parse("en mémoire, « Neige » est à l'état « {state} »"))
def in_state(bench: Bench, state: str) -> None:
	bench.change(state=state)
	bench.states.stored[SOUND] = state


@given(parsers.parse("en mémoire, le feed « {name} » à « {url} »"))
def feed(bench: Bench, name: str, url: str) -> None:
	bench.sounds.choices = [FeedChoice(FEED, name, url)]


@given("en mémoire, le titre et le maximum de lectures de « Neige » sont saisis à la main")
def by_hand(bench: Bench) -> None:
	bench.change(edited_fields=["title", "max_plays"], max_plays=3)


@given(parsers.parse("en mémoire, « Neige » a joué à 07:00 avec l'incident « {message} », et joue depuis 09:00"))
def played(bench: Bench, message: str) -> None:
	start = NOW.replace(hour=7)
	cut = PlayIncident(start + MINUTE, "cut", message)
	bench.uses.played = {
		SOUND: [
			SoundPlay(start, start + 2 * MINUTE, 2 * MINUTE, "Matinale", None, "Jingles", [cut]),
			SoundPlay(NOW.replace(hour=9), None, None, None, None, None, []),
		]
	}


# ─── Quand ─────────────────────────────────────────────────


@when("la fiche en mémoire du sonore « Neige » s'ouvre", target_fixture="card")
def opened(bench: Bench, qtbot: QtBot) -> SoundCard:
	return bench.open(qtbot, SOUND)


@when("une fiche en mémoire s'ouvre pour un nouveau stream", target_fixture="card")
def new(bench: Bench, qtbot: QtBot) -> SoundCard:
	return bench.open(qtbot, None)


@when(parsers.parse("l'indexeur donne en mémoire l'artiste « {artist} » à « Neige »"))
def indexed(bench: Bench, artist: str) -> None:
	bench.change(artist=artist)


@when("« Neige » quitte la base en mémoire")
def gone(bench: Bench) -> None:
	bench.sounds.sounds.clear()


@when(parsers.parse("je tape le titre « {title} » dans la fiche en mémoire"))
def titled(card: SoundCard, title: str) -> None:
	card.ui.title.setText(title)


@when(parsers.parse("je choisis l'état « {state} » dans la fiche en mémoire"))
def chosen_state(card: SoundCard, state: str) -> None:
	index = card.ui.state.findData(state)
	assert index >= 0, state
	card.ui.state.setCurrentIndex(index)


@when("je fais commencer « Neige » demain dans la fiche en mémoire")
def tomorrow(card: SoundCard) -> None:
	card.ui.has_start.setChecked(True)
	card.ui.broadcast_start.setDateTime(card.ui.broadcast_start.dateTime().addDays(1))


@when(parsers.parse("je fais suivre à la fiche en mémoire le feed « {name} »"))
def following(card: SoundCard, name: str) -> None:
	card.ui.by_feed.setChecked(True)
	card.ui.feed.setCurrentIndex(card.ui.feed.findText(name))


@when(parsers.parse("je saisis {start:d} secondes de silence au début et {end:d} à la fin dans la fiche en mémoire"))
def silences(card: SoundCard, start: int, end: int) -> None:
	for box, field, seconds in (
		(card.ui.has_detected_start, card.ui.detected_start, start),
		(card.ui.has_detected_end, card.ui.detected_end, end),
	):
		box.setChecked(True)
		field.setValue(seconds)


@when("je retire « Neige » de la banque « Jingles » depuis la fiche en mémoire")
def removed(card: SoundCard) -> None:
	card.remove_relation(0)


@when("je reviens aux valeurs du fichier dans la fiche en mémoire")
def back_to_file(card: SoundCard) -> None:
	assert card.ui.back_to_file.isEnabled()
	card.ui.back_to_file.click()


@when(parsers.parse("la base en mémoire des sonores ne répond plus, « {error} »"))
def lost(bench: Bench, error: str) -> None:
	bench.sounds.error = error


@when("j'enregistre la fiche en mémoire du sonore")
def saved(card: SoundCard) -> None:
	card.save()


# ─── Alors ─────────────────────────────────────────────────


@then(parsers.parse("le sonore « {title} » a en mémoire l'artiste « {artist} »"))
def artist_kept(bench: Bench, title: str, artist: str) -> None:
	assert bench.sound(title).artist == artist


@then(parsers.re(r"le sonore « (?P<title>[^»]+) » a en mémoire pour champs saisis à la main (?P<names>«.+)"))
def edited(bench: Bench, title: str, names: str) -> None:
	assert bench.sound(title).edited_fields == NAME.findall(names)


@then(parsers.parse("le sonore « {title} » n'a en mémoire aucun champ saisi à la main"))
def nothing_edited(bench: Bench, title: str) -> None:
	assert bench.sound(title).edited_fields == []


@then(parsers.parse("le sonore « {title} » a en mémoire l'état « {state} »"))
def in_memory_state(bench: Bench, title: str, state: str) -> None:
	assert bench.sound(title).state == state


@then("la fiche en mémoire demande de revérifier « Neige »")
def rechecked(bench: Bench, card: SoundCard) -> None:
	assert (card.reenabled, bench.states.asked) == ([SOUND], {SOUND})


@then("la fiche en mémoire ne demande de revérifier aucun sonore")
def not_rechecked(bench: Bench, card: SoundCard) -> None:
	assert (card.reenabled, bench.states.asked) == ([], set())


@then(parsers.parse("le stream « {title} » suit en mémoire le feed « {name} »"))
def follows(bench: Bench, title: str, name: str) -> None:
	(choice,) = bench.sounds.choices
	sound = bench.sound(title)
	assert choice.name == name
	assert (sound.type, sound.stream_url, sound.feed_id) == ("stream", None, choice.identifier)


@then(parsers.re(r"la fiche en mémoire du sonore dit en erreur « (?P<text>.+) »$"))
def error(card: SoundCard, text: str) -> None:
	assert not card.error.isHidden()
	assert card.error.text() == text


@then(parsers.re(r"la fiche en mémoire dit « (?P<text>Joué.+) »$"))
def applied(card: SoundCard, text: str) -> None:
	assert not card.applied_silences.isHidden()
	assert card.applied_silences.text() == text


@then(parsers.parse("la fiche en mémoire a prévenu du répertoire « {directory} »"))
def warned(bench: Bench, directory: str) -> None:
	(warning,) = bench.warnings
	assert directory in warning


@then("la banque « Jingles » cite en mémoire « Neige »")
def still_cited(bench: Bench) -> None:
	assert [relation.identifier for relation in bench.uses.related[SOUND]] == [BANK]


@then("plus rien ne cite en mémoire « Neige »")
def cited_no_more(bench: Bench) -> None:
	assert bench.uses.related[SOUND] == []


@then("la fiche en mémoire demande la vérification complète, forcée, de « Neige »")
def full_check(bench: Bench) -> None:
	assert bench.checks == [(SOUND, True)]


@then(parsers.re(r"les passages de la fiche en mémoire commencent à (?P<hours>«.+)"))
def plays(card: SoundCard, hours: str) -> None:
	table = card.ui.plays
	starts = [table.item(row, 0) for row in range(table.rowCount())]
	assert [start.text().split(" ")[1] for start in starts if start is not None] == NAME.findall(hours)


@then("le premier passage de la fiche en mémoire est en cours")
def ongoing(card: SoundCard) -> None:
	end = card.ui.plays.item(0, 1)
	assert end is not None
	assert end.text() == "en cours"


@then(parsers.parse("le second passage de la fiche en mémoire détaille « {message} »"))
def detailed(card: SoundCard, message: str) -> None:
	kinds = card.ui.plays.item(1, card.ui.plays.columnCount() - 1)
	assert kinds is not None
	assert kinds.toolTip().endswith(message)


@then(parsers.parse("la fiche en mémoire a toujours le titre « {title} »"))
def still_titled(card: SoundCard, title: str) -> None:
	assert card.ui.title.text() == title

"""Scénarios du texte que lisent les auditeurs (https://github.com/dascritch/machincast/issues/170), sans base."""

from dataclasses import dataclass

import pytest
from pytest_bdd import given, parsers, scenarios, then

from machincast.configuration import Metadata
from machincast.shared.public_text import shown_text

scenarios("public_text.feature")

METADATA = Metadata(hide=False, public_text="Radio Thune")


def _text(cell: str) -> str | None:
	"""Une case du scénario ; « vide », rien."""
	if cell == "vide":
		return None
	return cell


@dataclass
class Sound:
	artist: str | None = None
	title: str | None = None
	hidden: bool | None = None
	names: tuple[str | None, ...] = ()


@pytest.fixture
def sound() -> Sound:
	return Sound()


@given(parsers.re(r"le sonore « (?P<title>.+) », de « (?P<artist>.+) », (?P<shown>affiché|masqué)"))
def known_sound(sound: Sound, title: str, artist: str, shown: str) -> None:
	sound.artist, sound.title, sound.hidden = artist, title, shown == "masqué"


@given(parsers.re(r"un sonore affiché, d'artiste (?P<artist>.+) et de titre (?P<title>.+)"))
def partly_known_sound(sound: Sound, artist: str, title: str) -> None:
	sound.artist, sound.title = _text(artist), _text(title)


@given(
	parsers.re(
		r"le nom public (?P<event>.+) pour l'événement, (?P<sequence>.+) pour la séquence et (?P<bank>.+) pour la banque"
	)
)
def public_names(sound: Sound, event: str, sequence: str, bank: str) -> None:
	sound.names = (_text(event), _text(sequence), _text(bank))


@given(parsers.parse("le format général « {text} »"))
def general_format(sound: Sound, text: str) -> None:
	sound.names = (*sound.names, text)


@then(parsers.re(r"les auditeurs lisent « (?P<text>.+) »$"))
def read_text(sound: Sound, text: str) -> None:
	assert shown_text(sound.artist, sound.title, sound.names, (None, None, None, sound.hidden), METADATA) == text

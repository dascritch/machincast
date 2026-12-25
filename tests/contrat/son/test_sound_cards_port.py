"""Suite de contrat du port des cartes son (https://github.com/dascritch/machincast/issues/1015).

Le même contrat se joue sur la doublure en mémoire et sur GStreamer. Le son de test s'y joue sur la sortie factice, sans
carte son ; les listes de périphériques de GStreamer ont leurs scénarios (audio_devices.feature).
"""

import time

import pytest

from machincast.interface.sound_cards_port import PlayedSound, SoundCardsPort
from machincast.unavailable import Unavailable
from tests.doubles.sound_cards import InMemorySoundCards

DELAY = 10.0
"""Secondes laissées au son de test pour finir."""


@pytest.fixture(params=["memoire", "gstreamer"])
def port(request: pytest.FixtureRequest) -> SoundCardsPort:
	if request.param == "memoire":
		return InMemorySoundCards(instant=True)
	return _gstreamer()


def _gstreamer() -> SoundCardsPort:
	"""L'adaptateur ; sans GStreamer, comme dans le job « Contrat » de la CI, sa moitié est sautée : le job « Décodage
	GStreamer » la joue."""
	pytest.importorskip("gi")
	from machincast.interface.sound_cards_gstreamer import GStreamerSoundCards

	return GStreamerSoundCards()


def _finishes(sound: PlayedSound) -> bool:
	limit = time.monotonic() + DELAY
	while time.monotonic() < limit:
		if sound.read():
			return True
		time.sleep(0.02)
	return False


@pytest.mark.parametrize("on_air", [False, True], ids=["pre-ecoute", "antenne"])
def test_le_son_de_test_se_joue_jusqu_au_bout(port: SoundCardsPort, on_air: bool) -> None:  # paramètre de pytest
	sound = port.play_test("dummy", "carte", on_air=on_air)

	assert _finishes(sound)

	sound.close()


def test_la_sortie_factice_n_a_ni_carte_ni_entree(port: SoundCardsPort) -> None:
	assert (port.outputs("dummy"), port.on_air_outputs("dummy"), port.inputs("dummy")) == ([], [], [])


# ─── Ce que seul GStreamer peut faire ───────────────────────


def test_une_sortie_sans_son_greffon_refuse_le_son_de_test(monkeypatch: pytest.MonkeyPatch) -> None:
	port = _gstreamer()
	from machincast.audio import PLUGINS, Plugin

	monkeypatch.setitem(PLUGINS, "dummy", Plugin("introuvable", None, "un-paquet"))

	with pytest.raises(Unavailable, match="un-paquet"):
		port.play_test("dummy", "carte", on_air=False)

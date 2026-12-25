"""Suite de contrat du port des niveaux (https://github.com/dascritch/machincast/issues/1015).

Le même contrat se joue sur la doublure en mémoire et sur GStreamer. La sortie factice y donne un signal de test, en
stéréo à -20 dB : ni carte son, ni serveur audio.
"""

import time
from collections.abc import Callable, Iterator

import pytest

from machincast.configuration import Audio
from machincast.interface.level_port import LevelPort, Listening
from machincast.interface.level_reading import Reading
from machincast.unavailable import WITHOUT_ALSA, WITHOUT_ON_AIR, Unavailable
from tests.doubles.levels import InMemoryLevels

DUMMY = Audio(output="dummy", device=None, preview="casque")
DELAY = 5.0
"""Secondes laissées à une écoute pour donner ce qu'on en attend."""


@pytest.fixture(params=["memoire", "gstreamer"])
def port(request: pytest.FixtureRequest) -> LevelPort:
	if request.param == "memoire":
		return InMemoryLevels()
	return _gstreamer()


def _gstreamer() -> LevelPort:
	"""L'adaptateur ; sans GStreamer, comme dans le job « Contrat » de la CI, sa moitié est sautée : le job « Décodage
	GStreamer » la joue."""
	pytest.importorskip("gi")
	from machincast.interface.level_gstreamer import GStreamerLevels

	return GStreamerLevels()


def _on_air(port: LevelPort) -> Listening:
	return port.on_air(DUMMY)


def _input(port: LevelPort) -> Listening:
	return port.input(DUMMY, "studio")


@pytest.fixture(params=[_on_air, _input], ids=["antenne", "entree"])
def listening(request: pytest.FixtureRequest, port: LevelPort) -> Iterator[Listening]:
	open_: Callable[[LevelPort], Listening] = request.param
	opened = open_(port)
	yield opened
	opened.close()


def _first(listening: Listening) -> list[Reading]:
	"""Les premiers relevés arrivés."""
	limit = time.monotonic() + DELAY
	while time.monotonic() < limit:
		found = listening.read()
		if found != []:
			return found
		time.sleep(0.02)
	raise AssertionError("aucun relevé")


def test_une_ecoute_donne_le_niveau_et_la_crete_de_chaque_canal(listening: Listening) -> None:
	reading = _first(listening)[0]

	assert reading.levels == pytest.approx([-20.0, -20.0], abs=4)
	assert reading.peaks == pytest.approx([-17.0, -17.0], abs=4)


def test_une_ecoute_fermee_libere_son_peripherique(listening: Listening) -> None:
	_first(listening)

	listening.close()

	assert listening.released(DELAY)


def test_une_ecoute_ouverte_n_a_rien_libere(listening: Listening) -> None:
	assert not listening.released(0)


@pytest.mark.parametrize(
	("audio", "reason"),
	[
		(Audio(output="alsa", device="hw:0", preview="casque"), WITHOUT_ALSA),
		(Audio(output="pipewire", device=None, preview="casque"), WITHOUT_ON_AIR),
	],
	ids=["alsa", "sans antenne"],
)
def test_une_antenne_sans_port_de_monitoring_dit_pourquoi(port: LevelPort, audio: Audio, reason: str) -> None:
	with pytest.raises(Unavailable) as refused:
		port.on_air(audio)

	assert (str(refused.value), refused.value.action) == (reason, True)


# ─── Ce que seul GStreamer peut faire ───────────────────────


def _failure(listening: Listening) -> str:
	limit = time.monotonic() + DELAY
	while time.monotonic() < limit:
		try:
			listening.read()
		except Unavailable as error:
			return str(error)
		time.sleep(0.02)
	raise AssertionError("l'écoute ne s'est pas fermée")


@pytest.mark.parametrize(
	("signal", "start"),
	[
		("audiotestsrc num-buffers=5", "Indisponible : le port de monitoring s'est fermé."),
		("filesrc location=/nulle-part ! wavparse", "Indisponible : "),
	],
	ids=["finie", "en erreur"],
)
def test_une_ecoute_qui_se_ferme_seule_le_dit(monkeypatch: pytest.MonkeyPatch, signal: str, start: str) -> None:
	port = _gstreamer()
	monkeypatch.setattr("machincast.antenna_port.DUMMY_SIGNAL", signal)
	listening = port.on_air(DUMMY)

	assert _failure(listening).startswith(start)

	listening.close()

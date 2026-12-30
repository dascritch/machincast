"""Suite de contrat du port de la lecture en pré-écoute (https://github.com/dascritch/machincast/issues/1015).

Le même contrat se joue sur la doublure en mémoire et sur GStreamer, qui joue sur la sortie factice, au rythme du temps
réel : ni carte son, ni serveur audio. Le flux vient du serveur local (tests/stream.py).
"""

import time
from collections.abc import Callable, Iterator

import pytest

from machincast.configuration import Audio
from machincast.interface.playback_port import (
	Destination,
	End,
	Format,
	News,
	Playback,
	PlaybackFailure,
	PlaybackPort,
	Tags,
)
from machincast.interface.transition_rules import tone
from machincast.listening.level_reading import Reading
from machincast.unavailable import WITHOUT_ALSA, WITHOUT_ON_AIR, Unavailable
from tests.doubles.playback import InMemoryPlaybacks
from tests.stream import SOUND_FILES, StreamServer

DELAY = 10.0
"""Secondes laissées à une lecture pour donner ce qu'on en attend."""
HEADPHONES = Destination("dummy", "casque")
DUMMY = Audio(output="dummy", device=None, preview="casque")
SOUND_FILE = SOUND_FILES / "sain.flac"
"""Une seconde de son."""


@pytest.fixture
def server() -> Iterator[StreamServer]:
	found = StreamServer()
	found.in_line["direct"] = True
	yield found
	found.shut_down()


@pytest.fixture(params=["memoire", "gstreamer"])
def port(request: pytest.FixtureRequest) -> PlaybackPort:
	if request.param == "memoire":
		return InMemoryPlaybacks()
	return _gstreamer()


def _gstreamer() -> PlaybackPort:
	"""L'adaptateur ; sans GStreamer, comme dans le job « Contrat » de la CI, sa moitié est sautée : le job « Décodage
	GStreamer » la joue."""
	pytest.importorskip("gi")
	from machincast.interface.playback_gstreamer import GStreamerPlaybacks

	return GStreamerPlaybacks()


def _file(port: PlaybackPort, _server: StreamServer) -> Playback:
	return port.file(SOUND_FILE, HEADPHONES)


def _stream(port: PlaybackPort, server: StreamServer) -> Playback:
	return port.stream(server.address("direct"), HEADPHONES, buffer=5.0, authentication=None)


def _on_air(port: PlaybackPort, _server: StreamServer) -> Playback:
	return port.on_air(DUMMY, HEADPHONES)


def _input(port: PlaybackPort, _server: StreamServer) -> Playback:
	return port.input(DUMMY, "studio", HEADPHONES)


def _computed(port: PlaybackPort, _server: StreamServer) -> Playback:
	return port.sound(tone(400, 0, 1).samples, HEADPHONES)


@pytest.fixture(
	params=[_file, _stream, _on_air, _input, _computed], ids=["fichier", "flux", "antenne", "entree", "son calcule"]
)
def playback(request: pytest.FixtureRequest, port: PlaybackPort, server: StreamServer) -> Iterator[Playback]:
	open_: Callable[[PlaybackPort, StreamServer], Playback] = request.param
	opened = open_(port, server)
	yield opened
	opened.close()


@pytest.fixture
def file_(port: PlaybackPort) -> Iterator[Playback]:
	opened = port.file(SOUND_FILE, HEADPHONES)
	yield opened
	opened.close()


def _until[T](found: Callable[[], T | None]) -> T:
	"""Ce que la fonction finit par rendre."""
	limit = time.monotonic() + DELAY
	while time.monotonic() < limit:
		value = found()
		if value is not None:
			return value
		time.sleep(0.02)
	raise AssertionError("rien au bout du délai")


def _first[T: News](playback: Playback, kind: type[T]) -> T:
	"""La première nouvelle de cette sorte."""

	def arrived() -> T | None:
		news = playback.read()
		if isinstance(news, kind):
			return news
		return None

	return _until(arrived)


def _receiving(playback: Playback) -> None:
	"""Attend que la lecture ait reçu du son."""
	_until(lambda: (playback.started()) or (None))


def test_une_lecture_donne_ses_niveaux_et_le_format_du_son(playback: Playback) -> None:
	playback.play()

	reading = _first(playback, Reading)

	assert (len(reading.levels) > 0) and (len(reading.peaks) == len(reading.levels))
	playback.close()


def test_un_fichier_dit_le_format_de_son_son(file_: Playback) -> None:
	file_.play()

	assert _first(file_, Format) == Format(44_100, 1)


def test_une_lecture_ouverte_ne_joue_pas_encore(playback: Playback) -> None:
	assert not playback.started()
	assert playback.read() is None


def test_un_deplacement_avant_tout_son_est_refuse(file_: Playback) -> None:
	assert not file_.seek(0.5)


def test_un_fichier_en_pause_se_deplace_et_garde_sa_position(file_: Playback) -> None:
	file_.play()
	_receiving(file_)
	file_.pause()

	assert file_.seek(0.5)

	assert _until(file_.position) == pytest.approx(0.5, abs=0.02)


def test_un_fichier_a_une_duree_et_un_flux_n_en_a_pas(port: PlaybackPort, server: StreamServer) -> None:
	file, stream = _file(port, server), _stream(port, server)
	for opened in (file, stream):
		opened.play()
		_receiving(opened)

	assert _until(file.duration) == pytest.approx(1.0, abs=0.05)
	assert stream.duration() is None
	for opened in (file, stream):
		opened.close()


@pytest.mark.parametrize(
	("audio", "reason"),
	[
		(Audio(output="alsa", device="hw:0", preview="casque"), WITHOUT_ALSA),
		(Audio(output="pipewire", device=None, preview="casque"), WITHOUT_ON_AIR),
	],
	ids=["alsa", "sans antenne"],
)
def test_une_antenne_sans_port_de_monitoring_dit_pourquoi(port: PlaybackPort, audio: Audio, reason: str) -> None:
	with pytest.raises(Unavailable) as refused:
		port.on_air(audio, HEADPHONES)

	assert str(refused.value) == reason


def test_le_volume_se_regle_quel_que_soit_le_son(playback: Playback) -> None:
	"""Il est sans effet sur l'antenne et une entrée, mais ne casse rien."""
	playback.set_volume(0.5)

	playback.play()

	_first(playback, Reading)


# ─── Ce que seul GStreamer peut faire ───────────────────────


def _failure(playback: Playback) -> PlaybackFailure | None:
	try:
		playback.read()
	except PlaybackFailure as error:
		return error
	return None


def test_un_fichier_joue_jusqu_au_bout_le_dit() -> None:
	playback = _gstreamer().file(SOUND_FILE, HEADPHONES)
	playback.play()

	assert _first(playback, End) == End()

	playback.close()


def test_un_son_calcule_joue_au_rythme_du_temps_reel_jusqu_au_bout() -> None:
	"""Son niveau, mesuré au fil de la lecture, est celui du calcul : une crête à -18 dBFS."""
	playback = _gstreamer().sound(tone(400, 0, 1).samples, HEADPHONES)
	started = time.monotonic()
	playback.play()

	assert _first(playback, Reading).peaks == pytest.approx([-18.0, -18.0], abs=0.1)
	assert _until(playback.position) < 0.9
	assert _first(playback, End) == End()

	assert time.monotonic() - started == pytest.approx(1.0, abs=0.3)
	playback.close()


def test_le_volume_d_un_fichier_baisse_ce_qu_il_joue() -> None:
	playback = _gstreamer().file(SOUND_FILE, HEADPHONES)
	from machincast.interface.playback_gstreamer import GStreamerPlayback

	assert isinstance(playback, GStreamerPlayback)

	playback.set_volume(0.25)

	assert playback.pipeline.get_property("volume") == pytest.approx(0.25)
	playback.close()


def test_un_flux_dit_son_codec_et_son_debit(server: StreamServer) -> None:
	playback = _stream(_gstreamer(), server)
	playback.play()

	def complete() -> Tags | None:
		news = playback.read()
		if (isinstance(news, Tags)) and (news.codec is not None) and (news.bitrate is not None):
			return news
		return None

	assert _until(complete) == Tags("MPEG-1 Layer 3 (MP3)", 224_000)
	playback.close()


def test_un_flux_dit_le_remplissage_de_sa_memoire_tampon(server: StreamServer) -> None:
	playback = _stream(_gstreamer(), server)
	playback.play()
	_receiving(playback)

	filling = _until(playback.filling)

	assert 0.0 < filling <= 1.0
	playback.close()


def test_un_flux_hors_ligne_donne_la_reponse_du_serveur(server: StreamServer) -> None:
	playback = _gstreamer().stream(server.address("muet"), HEADPHONES, buffer=5.0, authentication=None)
	playback.play()

	failure = _until(lambda: _failure(playback))

	assert (failure.status is not None) and (failure.status.startswith("HTTP 503"))
	playback.close()


def test_un_fichier_illisible_donne_une_erreur_sans_reponse_de_serveur() -> None:
	playback = _gstreamer().file(SOUND_FILES / "nulle-part.flac", HEADPHONES)
	playback.play()

	failure = _until(lambda: _failure(playback))

	assert (str(failure) != "") and (failure.status is None)
	playback.close()


def test_une_lecture_fermee_coupe_la_connexion_du_flux(server: StreamServer) -> None:
	playback = _stream(_gstreamer(), server)
	playback.play()
	_until(lambda: (server.connections == 1) or (None))

	playback.close()

	assert _until(lambda: (server.connections == 0) or (None))

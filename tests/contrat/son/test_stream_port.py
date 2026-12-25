"""Suite de contrat du port du test d'un flux (https://github.com/dascritch/machincast/issues/1015).

Le même contrat se joue sur la doublure en mémoire et sur GStreamer, qui écoute le serveur de flux local
(tests/stream.py) : ni réseau, ni carte son.
"""

import time
from collections.abc import Callable, Iterator
from datetime import timedelta

import pytest

from machincast.interface.stream_port import Heard, StreamFailure, StreamListening, StreamPort
from tests.doubles.streams import InMemoryStreams
from tests.stream import StreamServer

DELAY = 10.0
"""Secondes laissées à un flux pour donner ce qu'on en attend."""


@pytest.fixture
def server() -> Iterator[StreamServer]:
	found = StreamServer()
	found.in_line["direct"] = True
	yield found
	found.shut_down()


@pytest.fixture(params=["memoire", "gstreamer"])
def port(request: pytest.FixtureRequest) -> StreamPort:
	if request.param == "memoire":
		return InMemoryStreams()
	return _gstreamer()


def _gstreamer() -> StreamPort:
	"""L'adaptateur ; sans GStreamer, comme dans le job « Contrat » de la CI, sa moitié est sautée : le job « Décodage
	GStreamer » la joue."""
	pytest.importorskip("gi")
	from machincast.interface.stream_gstreamer import GStreamerStreams

	return GStreamerStreams()


def _until[T](found: Callable[[], T | None]) -> T:
	"""Ce que la fonction finit par rendre."""
	limit = time.monotonic() + DELAY
	while time.monotonic() < limit:
		value = found()
		if value is not None:
			return value
		time.sleep(0.02)
	raise AssertionError("rien au bout du délai")


def _described(listening: StreamListening) -> Heard | None:
	heard = listening.read()
	if (heard.sound >= timedelta(seconds=1)) and (heard.bitrate is not None):
		return heard
	return None


def test_un_flux_donne_son_son_son_type_et_son_debit(port: StreamPort, server: StreamServer) -> None:
	listening = port.open(server.address("direct"))

	heard = _until(lambda: _described(listening))

	assert (heard.stream_type, heard.bitrate) == ("MPEG-1 Layer 3 (MP3)", 224_000)
	listening.close()


def test_une_adresse_qui_n_en_est_pas_une_est_refusee(port: StreamPort) -> None:
	with pytest.raises(StreamFailure, match="^« pas une adresse » n'est pas une adresse[.]$"):
		port.open("pas une adresse")


# ─── Ce que seul GStreamer peut faire ───────────────────────


def _failure(listening: StreamListening) -> str | None:
	try:
		listening.read()
	except StreamFailure as error:
		return str(error)
	return None


def test_un_flux_hors_ligne_dit_l_erreur_du_serveur_en_une_phrase(server: StreamServer) -> None:
	listening = _gstreamer().open(server.address("muet"))

	message = _until(lambda: _failure(listening))

	assert (len(message) > 1) and (message.endswith(".")) and (not message.endswith(".."))
	listening.close()


def test_un_flux_ferme_coupe_sa_connexion(server: StreamServer) -> None:
	listening = _gstreamer().open(server.address("direct"))
	_until(lambda: (server.connections == 1) or (None))

	listening.close()

	assert _until(lambda: (server.connections == 0) or (None))

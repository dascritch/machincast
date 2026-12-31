"""Suite de contrat du port des extraits d'un sonore (https://github.com/dascritch/machincast/issues/1006).

Le même contrat se joue sur la doublure en mémoire et sur GStreamer, qui décode « silences.flac » : deux secondes de son,
dont la première et la dernière demi-seconde sont silencieuses.
"""

import shutil
import time
from collections.abc import Sequence
from pathlib import Path

import numpy
import pytest
from numpy.typing import NDArray

from machincast.interface.excerpt_port import ExcerptPort
from machincast.interface.transition_rules import RATE, Sound, spectrum
from machincast.interface.wave_port import DecodingFailure, End, Spectrum
from tests.doubles.excerpts import InMemoryExcerpts

SOUND_FILES = Path(__file__).parents[2] / "fichiers-sonores"
SILENCES = SOUND_FILES / "silences.flac"


@pytest.fixture(params=["memoire", "gstreamer"])
def port(request: pytest.FixtureRequest) -> ExcerptPort:
	if request.param == "memoire":
		return InMemoryExcerpts()
	return _gstreamer()


def _gstreamer() -> ExcerptPort:
	"""L'adaptateur ; sans GStreamer, comme dans le job « Contrat » de la CI, sa moitié est sautée : le job « Décodage
	GStreamer » la joue."""
	pytest.importorskip("gi")
	from machincast.interface.excerpt_gstreamer import GStreamerExcerpts

	return GStreamerExcerpts()


def _onset(samples: Sound) -> float:
	"""La seconde de l'extrait où le son commence."""
	return float(numpy.argmax(numpy.abs(samples[:, 0]) > 0.01) / RATE)


@pytest.mark.parametrize(("start", "duration", "onset"), [(0.0, 2.0, 0.5), (0.25, 1.0, 0.25), (1.0, 0.4, 0.0)])
def test_un_extrait_commence_a_l_instant_demande(
	port: ExcerptPort, start: float, duration: float, onset: float
) -> None:
	excerpt = port.decode(SILENCES, start, duration)
	samples = excerpt.samples

	assert excerpt.start == start
	assert samples.shape == (round(duration * RATE), 2)
	assert samples.dtype == numpy.float32
	assert _onset(samples) == pytest.approx(onset, abs=0.01)
	assert numpy.abs(samples).max() <= 1.0


def test_au_dela_du_fichier_l_extrait_est_silencieux(port: ExcerptPort) -> None:
	"""L'écran connaît la durée de la base, que le fichier n'a pas toujours au centième près."""
	samples = port.decode(SILENCES, 1.9, 1.0).samples

	assert samples.shape == (RATE, 2)
	assert numpy.abs(samples).max() < 0.01


def test_un_nom_de_fichier_peut_porter_espaces_guillemets_et_accents(port: ExcerptPort, tmp_path: Path) -> None:
	path = tmp_path / 'L\'été "live" ! 100 %.flac'
	shutil.copy(SILENCES, path)

	assert _onset(port.decode(path, 0.0, 2.0).samples) == pytest.approx(0.5, abs=0.01)


def test_un_fichier_illisible_dit_pourquoi(port: ExcerptPort) -> None:
	with pytest.raises(DecodingFailure):
		port.decode(SOUND_FILES / "absent.flac", 0.0, 1.0)


BANDS = ((0.0, 300.0), (300.0, 2000.0), (2000.0, 20000.0))


def _shares(levels: Sequence[tuple[float, ...]]) -> NDArray[numpy.float64]:
	"""La part de chaque bande : la couleur d'une colonne ne vient que d'elle."""
	powers = numpy.square(levels).sum(axis=0)
	shares: NDArray[numpy.float64] = powers / powers.sum()
	return shares


@pytest.mark.parametrize("name", ["silences.flac", "sain.mp3"])
def test_un_extrait_a_les_couleurs_des_autres_frises(name: str) -> None:
	"""https://github.com/dascritch/machincast/issues/1280 : l'onglet Enchaînements mesure lui-même le spectre de ses
	extraits, les autres frises le demandent à GStreamer ; un même son y a la même couleur."""
	port = _gstreamer()
	from machincast.interface.wave_gstreamer import GStreamerWaves

	decoding = GStreamerWaves().open(SOUND_FILES / name, 0.1, BANDS)
	arrivals: list[object] = []
	limit = time.monotonic() + 10
	while End() not in arrivals:
		assert time.monotonic() < limit, "le décodage ne finit pas"
		arrivals.append(decoding.read())
	decoding.close()
	expected = _shares([arrival.levels for arrival in arrivals if isinstance(arrival, Spectrum)])
	excerpt = port.decode(SOUND_FILES / name, 0, 1)
	assert _shares(spectrum(excerpt, 0, 1, 200, BANDS)) == pytest.approx(expected, abs=0.05)

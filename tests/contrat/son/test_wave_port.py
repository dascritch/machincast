"""Suite de contrat du port du décodage d'une forme d'onde (https://github.com/dascritch/machincast/issues/1015).

Le même contrat se joue sur la doublure en mémoire et sur GStreamer, qui décode « silences.flac » : deux secondes de son,
dont la première et la dernière demi-seconde sont silencieuses.
"""

import time
from collections.abc import Callable
from pathlib import Path

import pytest

from machincast.interface.wave_port import (
	Arrival,
	Decoding,
	DecodingFailure,
	End,
	Level,
	Loaded,
	Spectrum,
	WavePort,
)
from tests.doubles.waves import InMemoryWaves

SOUND_FILES = Path(__file__).parents[2] / "fichiers-sonores"
SILENCES = SOUND_FILES / "silences.flac"
STEP = 0.05
BANDS = ((0.0, 200.0), (200.0, 2000.0))
DELAY = 10.0
"""Secondes laissées à un décodage pour finir."""


@pytest.fixture(params=["memoire", "gstreamer"])
def port(request: pytest.FixtureRequest) -> WavePort:
	if request.param == "memoire":
		return InMemoryWaves()
	return _gstreamer()


def _gstreamer() -> WavePort:
	"""L'adaptateur ; sans GStreamer, comme dans le job « Contrat » de la CI, sa moitié est sautée : le job « Décodage
	GStreamer » la joue."""
	pytest.importorskip("gi")
	from machincast.interface.wave_gstreamer import GStreamerWaves

	return GStreamerWaves()


def _until(decoding: Decoding, over: Callable[[Arrival], bool]) -> list[Arrival]:
	"""Tout ce qui arrive, jusqu'à ce qui finit l'attente, compris."""
	found: list[Arrival] = []
	limit = time.monotonic() + DELAY
	while time.monotonic() < limit:
		arrival = decoding.read()
		if arrival is None:
			time.sleep(0.01)
		else:
			found.append(arrival)
			if over(arrival):
				return found
	raise AssertionError(f"décodage pas fini : {len(found)} arrivées")


def _ended(arrival: Arrival) -> bool:
	return isinstance(arrival, End)


def _levels(arrivals: list[Arrival]) -> list[Level]:
	return [arrival for arrival in arrivals if isinstance(arrival, Level)]


def _spectra(arrivals: list[Arrival]) -> list[Spectrum]:
	return [arrival for arrival in arrivals if isinstance(arrival, Spectrum)]


def test_un_fichier_donne_une_mesure_par_pas_puis_sa_fin(port: WavePort) -> None:
	decoding = port.open(SILENCES, STEP, ())

	arrivals = _until(decoding, _ended)

	levels = _levels(arrivals)
	assert len(levels) == pytest.approx(2.0 / STEP, abs=1)
	assert len(arrivals) == len(levels) + 1
	middle = levels[len(levels) // 2]
	assert 0.4 <= middle.peak <= 0.6
	assert 0 < middle.mean <= middle.peak
	decoding.close()


def test_sans_pas_le_fichier_dit_d_abord_sa_duree_et_attend(port: WavePort) -> None:
	decoding = port.open(SILENCES, None, ())

	loaded = _until(decoding, lambda arrival: isinstance(arrival, Loaded))[-1]
	assert loaded == Loaded(pytest.approx(2.0, abs=0.1))
	assert decoding.read() is None

	decoding.measure(STEP)
	assert len(_levels(_until(decoding, _ended))) == pytest.approx(2.0 / STEP, abs=1)
	decoding.close()


def test_le_spectre_donne_un_niveau_par_bande_demandee(port: WavePort) -> None:
	decoding = port.open(SILENCES, STEP, BANDS)

	arrivals = _until(decoding, _ended)

	spectra = _spectra(arrivals)
	# Le rééchantillonnage garde un peu de la fin du son : une ou deux mesures de moins que le niveau.
	assert len(spectra) == pytest.approx(len(_levels(arrivals)), abs=2)
	assert {len(spectrum.levels) for spectrum in spectra} == {len(BANDS)}
	assert max(spectrum.levels[1] for spectrum in spectra) > 0
	decoding.close()


# ─── Ce que seul GStreamer peut faire ───────────────────────


def test_un_silence_mesure_zero() -> None:
	decoding = _gstreamer().open(SILENCES, STEP, ())

	levels = _levels(_until(decoding, _ended))

	assert max(level.peak for level in levels[:8] + levels[-8:]) < 0.01
	decoding.close()


def test_un_fichier_qui_n_est_pas_un_son_dit_l_erreur(tmp_path: Path) -> None:
	fake = tmp_path / "faux.flac"
	fake.write_text("pas un son", encoding="utf-8")
	decoding = _gstreamer().open(fake, STEP, ())

	with pytest.raises(DecodingFailure, match="."):
		_until(decoding, _ended)

	decoding.close()

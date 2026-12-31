"""La mesure des blocages de GStreamer, processeur occupé (https://github.com/dascritch/machincast/issues/1212)."""

import subprocess

import pytest

from tests import gstreamer_measures

ONE_TRIAL = ["-n", "1", "--pipelines", "playbin3", "--formats", "flac"]


@pytest.fixture
def launched(monkeypatch: pytest.MonkeyPatch) -> list[subprocess.Popen[bytes]]:
	"""Les calculs sans fin que la mesure lance."""
	found: list[subprocess.Popen[bytes]] = []
	launch = gstreamer_measures.launch_calculation

	def launch_calculation() -> subprocess.Popen[bytes]:
		found.append(launch())
		return found[-1]

	monkeypatch.setattr(gstreamer_measures, "launch_calculation", launch_calculation)
	# Le tube bloqué, mesuré à part et sans la charge, peut prendre quinze secondes.
	monkeypatch.setattr(gstreamer_measures, "_pipe", lambda _pipeline: "non mesuré")
	return found


@pytest.mark.gstreamer
def test_measure_under_load_says_its_load_and_stops_it(
	launched: list[subprocess.Popen[bytes]], capsys: pytest.CaptureFixture[str]
) -> None:
	"""Le bilan dit la charge ajoutée, que la mesure arrête avec elle."""
	assert gstreamer_measures.main([*ONE_TRIAL, "--load", "2"]) == 0
	assert "Charge : 2 calculs sans fin, pour " in capsys.readouterr().out
	assert [process.poll() for process in launched] == [-9, -9]


@pytest.mark.gstreamer
def test_measure_without_load_says_it(
	launched: list[subprocess.Popen[bytes]], capsys: pytest.CaptureFixture[str]
) -> None:
	"""Sans l'option, rien ne s'ajoute, et le bilan le dit aussi."""
	assert gstreamer_measures.main(ONE_TRIAL) == 0
	assert "Charge : aucune ajoutée, pour " in capsys.readouterr().out
	assert launched == []

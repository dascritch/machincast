"""Scénarios du cache disque des formes d'onde (https://github.com/dascritch/machincast/issues/945).

Le cache s'essaie seul, dans un répertoire temporaire, avec les fichiers de test décodés par GStreamer.
"""

import hashlib
import os
import shutil
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import NamedTuple

import pytest
from pytest_bdd import given, parsers, scenarios, then, when
from pytestqt.qtbot import QtBot

from machincast.interface import preferences
from machincast.interface.timeline import WaveShape
from machincast.interface.wave_gstreamer import GStreamerWaves
from machincast.interface.wave_port import WavePort
from machincast.interface.waveform_cache import NO_CACHE, WaveformCache, trim_later
from tests.sounds import SOUND_FILES

scenarios("waveform_cache.feature")

DELAY = 5000
MEGABYTE = 1024 * 1024


class Disk(NamedTuple):
	total: int
	used: int
	free: int


@dataclass
class Trial:
	directory: Path
	sound: Path
	cache: WaveformCache = NO_CACHE
	shape: WaveShape | None = None
	first: WaveShape | None = None
	started: list[Path] = field(default_factory=list)
	disk: tuple[int, int] | None = None
	"""Un disque simulé : sa taille, et l'espace libre qu'il avait avec un cache vide, en octets."""


@pytest.fixture
def trial(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Trial:
	sound = tmp_path / "silences.flac"
	shutil.copyfile(SOUND_FILES / "silences.flac", sound)
	made = Trial(tmp_path / "cache", sound)
	# Le démarrage d'un décodage GStreamer est noté : « sans décodage » se prouve par son absence.
	true_decode = WaveShape._decode

	def decode(shape: WaveShape, port: WavePort) -> None:
		made.started.append(shape.path)
		true_decode(shape, port)

	monkeypatch.setattr(WaveShape, "_decode", decode)
	return made


def _entries(trial: Trial) -> list[Path]:
	return sorted(trial.directory.rglob("*.npz"))


def _fake_disk(trial: Trial, monkeypatch: pytest.MonkeyPatch, total: int, free: int) -> None:
	"""L'espace libre d'un disque que le cache seul remplit : ce que les entrées prennent s'en retranche."""
	trial.disk = (total, free)

	def usage(_path: object) -> Disk:
		taken = 0
		for entry in trial.directory.rglob("*.npz"):
			taken += entry.stat().st_size
		return Disk(total, taken, free - taken)

	monkeypatch.setattr("machincast.interface.waveform_cache.shutil.disk_usage", usage)


# ─── Étant donné ───────────────────────────────────────────


@given(parsers.parse("un cache des formes d'onde de {megabytes:d} Mo, dans un répertoire vide"))
def empty_cache(trial: Trial, megabytes: int) -> None:
	trial.cache = WaveformCache(trial.directory, megabytes)


@given(
	parsers.parse("un cache des formes d'onde de {megabytes:d} Mo, dont le répertoire ne peut pas être créé"),
)
def impossible_cache(trial: Trial, megabytes: int) -> None:
	blocked = trial.directory.parent / "fichier"
	blocked.write_text("pas un répertoire", encoding="utf-8")
	trial.cache = WaveformCache(blocked / "waveforms", megabytes)


@given(parsers.parse("un disque de {total:d} Mo dont {free:d} Mo sont libres"))
def disk(trial: Trial, monkeypatch: pytest.MonkeyPatch, total: int, free: int) -> None:
	_fake_disk(trial, monkeypatch, total * MEGABYTE, free * MEGABYTE)


@given(parsers.parse("la forme d'onde du fichier de test « {file} », de {duration:d} secondes, décodée avec ce cache"))
def decoded(trial: Trial, qtbot: QtBot, file: str, duration: int) -> None:
	assert file == trial.sound.name
	assert trial.cache is not None
	trial.shape = _shape(trial, float(duration))
	_finish(qtbot, trial.shape)
	trial.first = trial.shape
	trial.started.clear()


@given(
	parsers.re(
		r"(?P<count>\d+) entrées de (?P<size>\d+) (?P<unit>Ko|Mo), de la plus ancienne « a » à la plus récente « .+ »"
	)
)
def old_entries(trial: Trial, count: int, size: int, unit: str) -> None:
	"""Des entrées factices, de la plus ancienne (« a ») à la plus récente."""
	count, size = int(count), int(size)
	weight = size * {"Mo": MEGABYTE, "Ko": 1024}[unit]
	now = time.time()
	for rank, letter in enumerate("abcdefgh"[:count]):
		entry = trial.directory / "00" / "00" / f"{letter}.npz"
		entry.parent.mkdir(parents=True, exist_ok=True)
		entry.write_bytes(b"\0" * weight)
		moment = now - (count - rank) * 100
		os.utime(entry, (moment, moment))


@given(parsers.parse("les préférences avec un cache des formes d'onde de {megabytes:d} Mo"))
def preferences_without_cache(megabytes: int, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(preferences, "_waveform_cache", megabytes)


@given(
	parsers.parse(
		"les préférences avec un cache des formes d'onde de {megabytes:d} Mo, et XDG_CACHE_HOME dans un répertoire vide"
	)
)
def preferences_with_cache(trial: Trial, megabytes: int, monkeypatch: pytest.MonkeyPatch) -> None:
	monkeypatch.setattr(preferences, "_waveform_cache", megabytes)
	monkeypatch.setenv("XDG_CACHE_HOME", str(trial.directory))


# ─── Quand ─────────────────────────────────────────────────


def _shape(trial: Trial, duration: float) -> WaveShape:
	shape = WaveShape(trial.sound, duration, cache=trial.cache)
	shape.start(GStreamerWaves())
	return shape


def _finish(qtbot: QtBot, shape: WaveShape) -> None:
	def reached() -> bool:
		shape.read_off()
		return shape.finished

	qtbot.waitUntil(reached, timeout=DELAY)


@when("la forme d'onde du même fichier est redemandée avec ce cache")
def asked_again(trial: Trial) -> None:
	trial.shape = _shape(trial, 2.0)


@when("la forme d'onde du même fichier est redemandée avec ce cache, sans durée")
def asked_again_without_duration(trial: Trial, qtbot: QtBot) -> None:
	trial.shape = WaveShape(trial.sound, None, cache=trial.cache)
	trial.shape.start(GStreamerWaves())
	_finish(qtbot, trial.shape)


@when(
	parsers.parse(
		"la forme d'onde du même fichier est redemandée avec ce cache, pour une durée de {duration:d} secondes"
	)
)
def asked_again_longer(trial: Trial, duration: int) -> None:
	trial.shape = _shape(trial, float(duration))


@when("le fichier change de date de modification")
def touched(trial: Trial) -> None:
	later = trial.sound.stat().st_mtime + 60
	os.utime(trial.sound, (later, later))


@when("l'entrée du cache est abîmée")
def damaged(trial: Trial) -> None:
	(entry,) = _entries(trial)
	entry.write_bytes(b"pas un npz")


@when(parsers.parse("l'entrée du cache date d'il y a {days:d} jours"))
def aged(trial: Trial, days: int) -> None:
	(entry,) = _entries(trial)
	old = time.time() - days * 86400
	os.utime(entry, (old, old))


@when("le cache est élagué en tâche de fond")
def trimmed_later(trial: Trial) -> None:
	trim_later(trial.cache)


@when("le cache est élagué")
def trimmed(trial: Trial) -> None:
	assert trial.cache is not None
	trial.cache.trim()


# ─── Alors ─────────────────────────────────────────────────


@then(
	"le cache contient une seule entrée, nommée d'après le sha256 du chemin du fichier, sous ses deux premiers niveaux"
	" de quatre caractères"
)
def named_entry(trial: Trial) -> None:
	(entry,) = _entries(trial)
	digest = hashlib.sha256(str(trial.sound).encode("utf-8")).hexdigest()
	assert entry == trial.directory / digest[:2] / digest[2:4] / f"{digest}.npz"


@then("cette entrée pèse moins de 8 Ko")
def small_entry(trial: Trial) -> None:
	(entry,) = _entries(trial)
	assert entry.stat().st_size < 8 * 1024


@then("elle est complète sans avoir lancé de décodage")
def without_decoding(trial: Trial, qtbot: QtBot) -> None:
	assert trial.shape is not None
	assert trial.shape.finished
	assert trial.started == []
	# La première relève annonce les mesures arrivées, pour qu'une frise se repeigne.
	assert trial.shape.read_off()
	assert not trial.shape.read_off()


@then("elle est lancée et finie, pour que la forme d'onde suivante de l'Antenne ne l'attende pas")
def started_and_finished(trial: Trial) -> None:
	"""https://github.com/dascritch/machincast/issues/943 : les décodages de l'Antenne se font l'un après l'autre,
	d'après started et finished."""
	assert trial.shape is not None
	assert trial.shape.started
	assert trial.shape.finished


@then("ses mesures sont celles du décodage, à 1/255 près")
def same_measures(trial: Trial) -> None:
	assert (trial.shape is not None) and (trial.first is not None)
	assert len(trial.shape.peaks) == len(trial.first.peaks) > 0
	for before, after in zip(trial.first.peaks + trial.first.means, trial.shape.peaks + trial.shape.means, strict=True):
		assert abs(before - after) <= 1 / 255, (before, after)


@then("elle se décode de nouveau, et le cache ne contient toujours qu'une entrée, à la nouvelle date")
def decoded_again(trial: Trial, qtbot: QtBot) -> None:
	assert trial.shape is not None
	assert trial.started == [trial.sound]
	_finish(qtbot, trial.shape)
	(entry,) = _entries(trial)
	assert entry.stat().st_mtime > time.time() - 60


@then("l'entrée du cache date d'à l'instant")
def fresh_entry(trial: Trial) -> None:
	(entry,) = _entries(trial)
	assert entry.stat().st_mtime > time.time() - 60


@then(parsers.parse("il ne reste que les entrées « {first} » et « {second} »"))
def remaining(trial: Trial, first: str, second: str) -> None:
	names = []
	for entry in _entries(trial):
		names.append(entry.stem)
	assert names == [first, second]


@then(parsers.parse("il ne reste bientôt que les entrées « {first} » et « {second} »"))
def soon_remaining(trial: Trial, qtbot: QtBot, first: str, second: str) -> None:
	qtbot.waitUntil(lambda: [entry.stem for entry in _entries(trial)] == [first, second], timeout=DELAY)


@then("le cache ne contient aucune entrée")
def no_entry(trial: Trial) -> None:
	assert _entries(trial) == []


@then("la forme d'onde est complète")
def complete(trial: Trial) -> None:
	assert trial.shape is not None
	assert trial.shape.finished
	assert trial.shape.error is None
	assert len(trial.shape.peaks) > 0


@then("il n'y a pas de cache des formes d'onde")
def no_cache() -> None:
	assert preferences.waveform_cache() is NO_CACHE


@then("le cache des formes d'onde est dans « machincast/waveforms » sous ce répertoire")
def cache_place(trial: Trial) -> None:
	cache = preferences.waveform_cache()
	assert cache.directory == trial.directory / "machincast" / "waveforms"


@then("elle a lu la durée dans le fichier, et repris les mesures du décodage sans les mesurer")
def read_duration_and_restored(trial: Trial) -> None:
	assert (trial.shape is not None) and (trial.first is not None)
	assert trial.shape.duration is not None
	assert abs(trial.shape.duration - 2.0) < 0.1, trial.shape.duration
	assert trial.shape.step == trial.first.step
	assert len(trial.shape.peaks) == len(trial.first.peaks)
	assert trial.shape._decoding is None

"""Étapes de l'export d'une simulation en son (https://github.com/dascritch/machincast/issues/107).

Le décodage et l'encodage sont ceux de GStreamer, sur des sons purs écrits dans le répertoire du scénario : l'amplitude de
chaque fréquence, mesurée autour d'un instant, dit ce qui s'entend.
"""

import wave
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path

import gi
import numpy
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

from machincast.clock import FixedClock
from machincast.player import simulation_audio
from machincast.player.audio import SimulatedTrack
from machincast.player.engine import Track, TrackOptions
from machincast.player.mixdown import RATE, Mixdown, Sound, refusal
from machincast.player.mixdown_gstreamer import GStreamerSounds
from machincast.shared import montage, sound_formats
from machincast.shared.montage import Montage, Segment
from machincast.sound_writer import EncodingFailed, SoundWriter
from tests.database_fixtures import configuration_test
from tests.sounds import SOUND_FILES

gi.require_version("Gst", "1.0")
from gi.repository import Gst  # noqa: E402

scenarios("simulation_sound.feature")

START = datetime(2026, 10, 20, 20, 0, tzinfo=UTC)
FREQUENCIES = {"la": 440, "si": 1000}
LEVEL = 0.5
WINDOW = 0.1
"""Secondes autour desquelles s'entend un instant : un nombre entier de périodes des deux fréquences."""
SETTINGS = {
	"2 secondes de fade-in et 4 de fade-out": TrackOptions(timedelta(seconds=2), timedelta(seconds=4)),
	"un fade-in et un fade-out qui débordent du fichier": TrackOptions(
		timedelta(seconds=1), timedelta(seconds=6), departure=0.75, arrival=0.25
	),
	"aucun fondu": TrackOptions(),
	"aucun son, comme la sonde d'un stream": TrackOptions(silent=True),
}
TEN = timedelta(seconds=10)


class InMemoryFile:
	"""Double d'AudioFile : le son reçu, tel quel."""

	def __init__(self) -> None:
		self.blocks: list[Sound] = []
		self.finished = False

	def write(self, sound: Sound) -> None:
		self.blocks.append(sound)

	def finish(self) -> None:
		self.finished = True

	def close(self) -> None: ...


def unfollowed(_instant: datetime) -> None: ...


@dataclass
class Context:
	sounds: Path
	exports: Path
	tracks: tuple[Track, SimulatedTrack] | None = None
	simulated: SimulatedTrack | None = None
	played: Montage | None = None
	sound: Sound = field(default_factory=lambda: numpy.zeros((0, 2), dtype=numpy.float32))
	unreadable: int = 0
	error: Exception | None = None


@pytest.fixture
def context(tmp_path: Path) -> Context:
	sounds, exports = tmp_path / "sonores", tmp_path / "exports"
	for directory in (sounds, exports):
		directory.mkdir()
	write_tone(sounds / "la.wav", ["la", "la"])
	write_tone(sounds / "si.wav", ["si", "si"])
	write_tone(sounds / "la puis si.wav", ["la", "si"])
	return Context(sounds, exports)


def write_tone(path: Path, tones: list[str]) -> None:
	"""Deux secondes de chaque son pur."""
	instants = numpy.arange(2 * RATE) / RATE
	waves = [LEVEL * numpy.sin(2 * numpy.pi * FREQUENCIES[tone] * instants) for tone in tones]
	samples = numpy.repeat(numpy.concatenate(waves), 2)
	with wave.open(str(path), "wb") as file:
		file.setnchannels(2)
		file.setsampwidth(2)
		file.setframerate(RATE)
		file.writeframes((samples * 32767).astype("<i2").tobytes())


def number(text: str) -> float:
	return float(text.replace(",", "."))


def amplitude(sound: Sound, instant: float, frequency: float) -> float:
	first = round((instant - WINDOW / 2) * RATE)
	part = sound[first : first + round(WINDOW * RATE), 0]
	turns = numpy.exp(-2j * numpy.pi * frequency * numpy.arange(len(part)) / RATE)
	return float(2 * abs(numpy.mean(part * turns)))


def heard(sound: Sound, rows: list[list[str]], tolerance: float) -> None:
	header, *lines = rows
	for line in lines:
		instant, *levels = [number(cell) for cell in line]
		found = [amplitude(sound, instant, FREQUENCIES[name]) for name in header[1:]]
		assert found == pytest.approx(levels, abs=tolerance), line


# ─── Le volume d'une voie simulée ──────────────────────────


@given(parsers.re(r"une voie de 10 secondes, vraie et simulée, avec (?P<setting>.+)"))
def both_tracks(context: Context, setting: str) -> None:
	options, path = SETTINGS[setting], SOUND_FILES / "sain.flac"
	real = Track(path, configuration_test().audio, TEN, options, real_time=False)
	context.tracks = real, SimulatedTrack(FixedClock(START), TEN, path, options)


def each(context: Context, gesture: Callable[[Track | SimulatedTrack], None]) -> None:
	assert context.tracks is not None
	for track in context.tracks:
		gesture(track)


@when("rien ne se passe")
def nothing() -> None: ...


@when("le sonore suivant ne se superpose pas")
def no_overlay(context: Context) -> None:
	each(context, lambda track: track.delete_output_fade())


@when("elle s'éteint en 3 secondes")
def switched_off(context: Context) -> None:
	each(context, lambda track: track.switch_off(timedelta(seconds=3)))


@when("elle monte à plein volume en 2 secondes")
def raised(context: Context) -> None:
	each(context, lambda track: track.fade(1.0, timedelta(seconds=2)))


@then("la voie simulée a le volume de la vraie, du début à la fin")
def same_volume(context: Context) -> None:
	assert context.tracks is not None
	real, simulated = context.tracks
	instants = [timedelta(seconds=quarter / 4) for quarter in range(41)]
	expected = [real.volume_to(instant) for instant in instants]
	assert [simulated.volume_to(instant) for instant in instants] == pytest.approx(expected)
	assert simulated.planned_stop == real.planned_stop


@given("une voie simulée de 10 secondes, avec 2 secondes de fade-in")
def simulated_track(context: Context) -> None:
	context.simulated = SimulatedTrack(FixedClock(START), TEN, options=TrackOptions(timedelta(seconds=2)))


@when("elle s'éteint en 2 secondes, à 4 secondes de son début")
def switched_off_later(context: Context) -> None:
	assert context.simulated is not None
	context.simulated.clock.advance(timedelta(seconds=4))
	context.simulated.switch_off(timedelta(seconds=2))


@then(parsers.re(r"son volume passe par (?P<steps>.+)"))
def volumes(context: Context, steps: str) -> None:
	assert context.simulated is not None
	for step in steps.replace(" et ", ", ").split(" s, "):
		volume, instant = step.removesuffix(" s").split(" à ")
		assert context.simulated.volume_to(timedelta(seconds=float(instant))) == pytest.approx(number(volume)), step


# ─── Le mixage ─────────────────────────────────────────────


@given(parsers.parse("un montage de {seconds:d} secondes :"))
def written_montage(context: Context, seconds: int, datatable: list[list[str]]) -> None:
	header, *rows = datatable
	segments = []
	for row in rows:
		cells = dict(zip(header, row, strict=True))
		points = [point.split(":") for point in cells["volumes"].split()]
		path, offset = None, None
		if cells["sonore"] != "stream":
			path = str(context.sounds / f"{cells['sonore']}.wav")
		if "dans le fichier" in cells:
			offset = number(cells["dans le fichier"])
		segments.append(
			Segment(
				start=number(cells["début"]),
				duration=number(cells["durée"]),
				path=path,
				offset=offset,
				volumes=tuple((number(instant), number(volume)) for instant, volume in points),
				gain=number(cells.get("gain", "0")),
				effects=(cells.get("effets")) or (None),
			)
		)
	# Relu comme l'export le relit : rien ne s'est perdu dans le fichier.
	context.played = montage.read(Montage(START, START + timedelta(seconds=seconds), tuple(segments)).written())


@when("le montage est mixé")
def mixed(context: Context) -> None:
	assert context.played is not None
	mixdown, file = Mixdown(context.played, GStreamerSounds()), InMemoryFile()
	mixdown.into(file, unfollowed)
	context.sound, context.unreadable = numpy.concatenate(file.blocks), mixdown.unreadable
	assert file.finished
	assert len(context.sound) == round(context.played.duration.total_seconds() * RATE)


@then("on entend :")
def heard_in_mix(context: Context, datatable: list[list[str]]) -> None:
	heard(context.sound, datatable, 0.01)


@then("aucun échantillon ne dépasse 1")
def within_scale(context: Context) -> None:
	assert numpy.abs(context.sound).max() == 1


@then(parsers.parse("{count:d} sonore est signalé illisible"))
def unreadable(context: Context, count: int, caplog: pytest.LogCaptureFixture) -> None:
	assert context.unreadable == count
	assert [record for record in caplog.messages if "absent.wav" in record] != []


@then(parsers.parse("le montage annonce {seconds:d} secondes de streams silencieux"))
def missing(context: Context, seconds: int) -> None:
	assert context.played is not None
	assert context.played.missing() == timedelta(seconds=seconds)


# ─── Le fichier ────────────────────────────────────────────


def export(context: Context, name: str, progress: Callable[[datetime], None] = unfollowed) -> None:
	assert context.played is not None
	simulation_audio.export(context.played, context.exports / name, 192, progress)


@when(parsers.parse("le montage est exporté sous « {name} »"))
def exported(context: Context, name: str) -> None:
	export(context, name)


@then(parsers.parse("« {name} » dure {seconds:d} secondes, en {format_}"))
def format_of(context: Context, name: str, seconds: int, format_: str) -> None:
	path = context.exports / name
	finding = Gst.parse_launch("filesrc name=file ! typefind name=type ! fakesink")
	finding.get_by_name("file").set_property("location", str(path))
	finding.set_state(Gst.State.PAUSED)
	finding.get_state(10 * Gst.SECOND)
	assert finding.get_by_name("type").get_property("caps").get_structure(0).get_name() == format_
	finding.set_state(Gst.State.NULL)
	decoded = GStreamerSounds().open(Segment(0, seconds, str(path), None, ((0, 1),)))
	_known, duration = decoded.pipeline.query_duration(Gst.Format.TIME)
	assert duration / Gst.SECOND == pytest.approx(seconds, abs=0.15)
	context.sound = decoded.read(seconds * RATE)
	decoded.close()


@then("on y entend :")
def heard_in_file(context: Context, datatable: list[list[str]]) -> None:
	heard(context.sound, datatable, 0.05)


@then("l'export est le seul nouveau fichier du répertoire")
def only_file(context: Context) -> None:
	(found,) = context.exports.iterdir()
	expected = context.exports / "témoin"
	expected.touch()
	assert found.stat().st_mode == expected.stat().st_mode


@then(parsers.parse("un export d'une heure à {rate:d} kb/s est estimé à {size:d} octets"))
def estimate(rate: int, size: int) -> None:
	assert sound_formats.estimated_size(timedelta(hours=1), rate) == size


@given(
	parsers.parse(
		"un fichier « {name} » dans le répertoire d'export, et la banque « Musique » dans son sous-répertoire « {bank} »"
	)
)
def occupied(context: Context, name: str, bank: str) -> None:
	(context.exports / name).write_bytes(b"un sonore")
	(context.exports / bank / "2026").mkdir(parents=True)


@then(parsers.parse("l'export vers « {destination} » est refusé : {reason}"))
def refused(context: Context, destination: str, reason: str) -> None:
	found = refusal(context.exports / destination, [context.exports / "musique"])
	assert (found is not None) and (reason in found), found
	assert refusal(context.exports / "secours.ogg", [context.exports / "musique"]) is None


@when("un fichier « secours.ogg » apparaît pendant l'export sous ce nom")
def appears(context: Context) -> None:
	def appear(_instant: datetime) -> None:
		(context.exports / "secours.ogg").write_bytes(b"un sonore")

	with pytest.raises(FileExistsError) as raised:
		export(context, "secours.ogg", appear)
	context.error = raised.value


@then("l'export échoue, et « secours.ogg » est intact")
def untouched(context: Context) -> None:
	assert context.error is not None
	assert (context.exports / "secours.ogg").read_bytes() == b"un sonore"


@then("le répertoire d'export n'a rien d'autre")
def nothing_else(context: Context) -> None:
	assert [path.name for path in context.exports.iterdir()] == ["secours.ogg"]


@when("l'export sous « secours.ogg » est arrêté après une seconde")
def stopped(context: Context) -> None:
	def stop(_instant: datetime) -> None:
		raise SystemExit(simulation_audio.STOPPED_CODE)

	with pytest.raises(SystemExit):
		export(context, "secours.ogg", stop)


@then("le répertoire d'export est vide")
def empty(context: Context) -> None:
	assert list(context.exports.iterdir()) == []


@then("écrire l'export sur un disque plein échoue")
def full_disk() -> None:
	file = SoundWriter(Path("/dev/full"), sound_formats.encoder(".ogg", 192), RATE)
	noise = numpy.random.default_rng(1).uniform(-1, 1, (RATE, 2)).astype(numpy.float32)
	try:
		with pytest.raises(EncodingFailed):
			for _second in range(60):
				file.write(noise)
			file.finish()
	finally:
		file.close()

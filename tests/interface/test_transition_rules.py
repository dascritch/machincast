"""L'enchaînement de deux sonores, tel que l'antenne le joue (https://github.com/dascritch/machincast/issues/1006).

La règle est en Python pur : aucun de ces tests ne demande Qt, GStreamer ni la base.
"""

from datetime import timedelta

import numpy
import pytest

from machincast.interface.transition_rules import (
	EMPTY,
	RATE,
	Excerpt,
	Transition,
	loudness,
	measured,
	mixed,
	spectrum,
	tone,
	transition,
)
from machincast.shared.fades import Placement


def placed(duration: float, rise: float = 0.0, fall: float = 0.0, start: float = 0.0) -> Placement:
	"""Un sonore joué de start à start + duration de son fichier, ses fondus entiers."""
	return Placement(
		timedelta(seconds=duration),
		timedelta(seconds=start),
		timedelta(seconds=rise),
		0.0,
		timedelta(seconds=fall),
		0.0,
	)


def constant(level: float, start: float, seconds: float) -> Excerpt:
	return Excerpt(numpy.full((round(seconds * RATE), 2), level, dtype=numpy.float32), start)


@pytest.mark.parametrize(
	("fall", "rise", "begins", "ends", "overlaps"),
	[
		pytest.param(4.0, 4.0, 0.0, 4.0, True, id="deux fondus égaux : l'entrant démarre au fondu du sortant"),
		pytest.param(4.0, 1.0, -3.0, 1.0, True, id="une montée courte attend : elle finit avec le sortant"),
		pytest.param(1.0, 4.0, 0.0, 4.0, True, id="une montée longue démarre au fondu, et dure après lui"),
		pytest.param(4.0, 0.0, 0.0, 0.0, False, id="sans montée : bout à bout"),
		pytest.param(0.0, 4.0, 0.0, 0.0, False, id="sans fondu de sortie : bout à bout"),
	],
)
def test_where_a_transition_begins_and_ends(
	fall: float, rise: float, begins: float, ends: float, overlaps: bool
) -> None:
	"""L'instant 0 est celui où l'entrant démarre."""
	found = transition(placed(60, fall=fall, start=5), placed(30, rise=rise, start=2))
	assert (found.begins, found.ends, found.overlaps) == (begins, ends, overlaps)
	assert found.incoming.origin == 2
	assert found.outgoing.origin + found.outgoing.end == 65


@pytest.fixture
def crossfaded() -> Transition:
	"""Deux fondus de 4 secondes."""
	return transition(placed(60, fall=4), placed(30, rise=4))


@pytest.mark.parametrize(
	("instant", "outgoing", "incoming"),
	[(-1.0, 1.0, 0.0), (0.0, 1.0, 0.0), (1.0, 0.75, 0.25), (4.0, 0.0, 1.0), (5.0, 0.0, 1.0)],
)
def test_the_volumes_cross(crossfaded: Transition, instant: float, outgoing: float, incoming: float) -> None:
	at = numpy.array([instant])
	assert crossfaded.outgoing.volume(at)[0] == pytest.approx(outgoing)
	assert crossfaded.incoming.volume(at)[0] == pytest.approx(incoming)


def test_end_to_end_the_outgoing_sound_plays_at_full_volume() -> None:
	"""Sans superposition, l'antenne retire le fondu du sortant, et la montée de l'entrant."""
	found = transition(placed(60, fall=4), placed(30))
	assert found.outgoing.volume(numpy.array([-1.0, -0.01, 0.01])).tolist() == [1.0, 1.0, 0.0]
	assert found.incoming.volume(numpy.array([-0.01, 0.0, 1.0])).tolist() == [0.0, 1.0, 1.0]


def test_the_mix_adds_both_sounds_at_their_volume(crossfaded: Transition) -> None:
	sound = mixed(crossfaded, 2.0, 3.0, constant(0.4, 50, 10), constant(0.2, 0, 10)).total
	assert sound.shape == (round(9 * RATE), 2)
	at = {instant: sound[round((instant + 2) * RATE)].tolist() for instant in (-1, 1, 2, 5)}
	assert at[-1] == pytest.approx([0.4, 0.4])
	assert at[1] == pytest.approx([0.3 + 0.05] * 2)
	assert at[2] == pytest.approx([0.3, 0.3])
	assert at[5] == pytest.approx([0.2, 0.2])


def test_the_mix_applies_the_gain_of_each_sound() -> None:
	found = transition(placed(60), placed(30), gains=(-20.0, 0.0))
	sound = mixed(found, 2.0, 2.0, constant(0.5, 50, 10), constant(0.5, 0, 10)).total
	assert sound[RATE].tolist() == pytest.approx([0.05, 0.05])
	assert sound[3 * RATE].tolist() == pytest.approx([0.5, 0.5])


@pytest.mark.parametrize(
	("instant", "outgoing", "incoming", "cross"),
	[
		(-61.0, 0.0, 0.0, 0.5),
		(-1.0, 1.0, 0.0, 0.0),
		(1.0, 0.75, 0.25, 0.25),
		(3.0, 0.25, 0.75, 0.75),
		(5.0, 0.0, 1.0, 1.0),
		(31.0, 0.0, 0.0, 0.5),
	],
)
def test_the_faders_follow_the_volumes(
	crossfaded: Transition, instant: float, outgoing: float, incoming: float, cross: float
) -> None:
	"""Le cross-fader va du sortant à l'entrant ; au milieu, leurs volumes sont égaux."""
	assert crossfaded.faders(instant) == pytest.approx((outgoing, incoming, cross))


def test_the_meters_measure_what_was_just_heard() -> None:
	"""À la moitié de la pleine échelle, -6 dB ; une mesure ne remonte que de quelques centièmes de seconde."""
	sound = numpy.zeros((2 * RATE, 2), dtype=numpy.float32)
	sound[RATE:, 0] = 0.5
	assert loudness(sound, 0.0).levels == []
	assert loudness(sound, 1.0).peaks == pytest.approx([-120, -120])
	assert loudness(sound, 1.5).levels == pytest.approx([-6.02, -120], abs=0.01)
	assert loudness(sound, 1.5).peaks == pytest.approx([-6.02, -120], abs=0.01)
	assert loudness(sound, 9.0).levels == []


def test_an_excerpt_is_silent_outside_what_was_decoded() -> None:
	excerpt = constant(1.0, 10, 1)
	read = excerpt.read(9.5, 2 * RATE)
	assert read[0, 0] == 0
	assert read[RATE, 0] == 1
	assert read[-1, 0] == 0
	assert not excerpt.read(20, RATE).any()
	assert not EMPTY.read(0, RATE).any()


def test_a_drawing_measures_each_of_its_columns() -> None:
	"""Le son occupe la deuxième moitié du dessin."""
	peaks, means = measured(constant(0.5, 10, 1), 9, 11, 4)
	assert (peaks, means) == ([0, 0, 0.5, 0.5], [0, 0, 0.5, 0.5])


@pytest.mark.parametrize(("frequency", "strongest"), [(60, 0), (400, 1), (5000, 2)])
def test_the_spectrum_of_each_column_follows_its_frequency(frequency: int, strongest: int) -> None:
	"""Le son occupe la deuxième moitié du dessin ; la première n'a aucun niveau."""
	sounding = Excerpt(tone(frequency, 0, 1).samples, 10)
	columns = spectrum(sounding, 9, 11, 40, ((0, 100), (100, 1000), (1000, 20000)))
	assert len(columns) == 40
	assert columns[:19] == [(0, 0, 0)] * 19
	for levels in columns[21:]:
		assert max(range(3), key=levels.__getitem__) == strongest


def test_a_tone_keeps_its_phase_from_one_excerpt_to_the_next() -> None:
	whole, end = tone(1000, 0, 2).samples, tone(1000, 1, 1).samples
	assert numpy.abs(whole[RATE:] - end).max() < 0.001
	assert numpy.abs(whole).max() == pytest.approx(10 ** (-18 / 20), abs=0.001)
